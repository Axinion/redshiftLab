"""Phase05 density training/validation with frozen roles and explicit numerical artifacts."""

import json
import re
import shutil
import signal
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from threadpoolctl import threadpool_limits

from redshiftlab.errors import RedshiftLabError
from redshiftlab.evaluation.baselines import point_metrics, quantile_metrics
from redshiftlab.evaluation.density import (
    block_mean_interval,
    density_diagnostics,
    nll_summary,
)
from redshiftlab.features.preprocess import PhotometryPreprocessor
from redshiftlab.models.baselines import Baseline
from redshiftlab.models.density import MixtureDensity
from redshiftlab.models.experiment import (
    Budget,
    closed_role_guard,
    development_inputs,
    validation_index,
    write_json,
)
from redshiftlab.provenance import read_bounded, runtime_context, utc_now
from redshiftlab.splits.bundle import file_hash


def load_density_plan(path):
    c = json.loads(read_bounded(path, 65536))
    required = {
        "version",
        "phase",
        "run_id",
        "benchmark",
        "benchmark_manifest_sha256",
        "feature_sets",
        "seeds",
        "source_condition",
        "source_membership",
        "support",
        "bins",
        "quantiles",
        "prediction_batch_rows",
        "bootstrap_seed",
        "bootstrap_replicates",
        "resources",
        "baseline",
        "baseline_manifest_sha256",
        "component_candidates",
        "hidden",
        "max_epochs",
        "patience",
        "min_delta",
        "batch_rows",
        "learning_rate",
        "l2",
        "gradient_norm",
        "scale_bounds",
        "refinement_bins",
        "pit_seed",
    }
    if set(c) != required or (c["version"], c["phase"]) != (1, "05"):
        raise RedshiftLabError("Expected exact Phase05 plan schema")
    if (
        not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", c["run_id"])
        or c["feature_sets"] != ["F1", "F0"]
        or c["seeds"] != [17, 43, 101]
        or c["source_condition"] != "moderate"
        or c["source_membership"] != "matched_control"
        or c["support"] != [0.001, 1.5]
        or c["bins"] != 150
        or c["component_candidates"] != [3, 5]
        or c["scale_bounds"] != [0.005, 0.5]
        or c["quantiles"] != [0.025, 0.05, 0.16, 0.5, 0.84, 0.95, 0.975]
        or c["refinement_bins"] != [300, 600]
    ):
        raise RedshiftLabError("Plan changes frozen Phase05 scientific scope")
    for name in ("benchmark", "baseline"):
        if Path(c[name]).is_absolute() or ".." in Path(c[name]).parts:
            raise RedshiftLabError("Unsafe pinned input path")
        if not re.fullmatch(r"[a-f0-9]{64}", c[name + "_manifest_sha256"]):
            raise RedshiftLabError("Invalid pinned input hash")
    for name, maximum in (
        ("max_epochs", 80),
        ("patience", 10),
        ("batch_rows", 256),
        ("prediction_batch_rows", 256),
        ("bootstrap_replicates", 1000),
    ):
        if type(c[name]) is not int or not 1 <= c[name] <= maximum:
            raise RedshiftLabError("Unbounded training/diagnostic setting")
    if (
        c["patience"] > c["max_epochs"]
        or len(c["hidden"]) != 2
        or any(type(n) is not int or not 2 <= n <= 64 for n in c["hidden"])
        or not 0 < c["learning_rate"] <= 0.01
        or not 0 <= c["l2"] <= 0.01
        or not 0 < c["gradient_norm"] <= 10
        or not 0 <= c["min_delta"] <= 0.01
        or any(type(c[k]) is not int for k in ("bootstrap_seed", "pit_seed"))
    ):
        raise RedshiftLabError("Invalid bounded density settings")
    limits = {
        "threads": 1,
        "max_process_rss_bytes": 4_000_000_000,
        "max_working_bytes": 5_000_000_000,
        "max_run_seconds": 7200,
        "max_cell_seconds": 1800,
        "max_artifact_bytes": 250_000_000,
    }
    if set(c["resources"]) != set(limits) or any(
        type(c["resources"][k]) is not int or not 0 < c["resources"][k] <= v
        for k, v in limits.items()
    ):
        raise RedshiftLabError("Expanded density resource limit")
    return c


def verify_artifacts(path, expected_hash=None):
    if expected_hash is not None and file_hash(path / "manifest.json") != expected_hash:
        raise RedshiftLabError("Pinned input manifest changed")
    m = json.loads(read_bounded(path / "manifest.json", 1_000_000))
    if m.get("status") != "success" or not 1 <= len(m.get("files", {})) <= 3000:
        raise RedshiftLabError("Incomplete density/baseline artifact bundle")
    for name, entry in m["files"].items():
        p = path / name
        if (
            not p.resolve().is_relative_to(path.resolve())
            or p.stat().st_size != entry["bytes"]
            or file_hash(p) != entry["sha256"]
        ):
            raise RedshiftLabError("Model artifact hash mismatch")
    return m


def evaluate_density(model, x, y, c):
    edges = np.linspace(*c["support"], c["bins"] + 1)
    masses = model.predict_distribution(x, edges)
    summary, arrays = density_diagnostics(y, masses, edges, c["quantiles"], pit_seed=c["pit_seed"])
    native_q = model.predict_quantiles(x, c["quantiles"])
    logp = model.log_prob(x, y)
    logw, mu, sigma, norm = model.parameters(x)
    native_pit, native_roundoff = model.cdf(x, y, return_roundoff=True)
    summary.update(
        native_continuous_nll=nll_summary(-logp),
        native_quantile_diagnostics=quantile_metrics(y, native_q, c["quantiles"]),
        native_median_point_metrics=point_metrics(y, native_q[:, 3]),
        component_scale_range=[float(sigma.min()), float(sigma.max())],
        component_normalizer_range=[float(norm.min()), float(norm.max())],
        maximum_mixture_weight_sum_error=float(np.max(np.abs(np.exp(logw).sum(axis=1) - 1))),
        native_pit_roundoff_repairs=int(np.sum(native_roundoff)),
    )
    arrays.update(
        masses=masses,
        edges=edges,
        native_quantiles=native_q,
        native_log_density=logp,
        pit_native_continuous=native_pit[:, 0],
        native_pit_roundoff_mask=native_roundoff[:, 0],
    )
    return summary, arrays


def validation_groups(root, c, data, ix):
    design = pq.read_table(root / c["benchmark"] / "design/validation.parquet").to_pydict()
    if design["target_id"] != data["validation"]["ids"].tolist():
        raise RedshiftLabError("Validation group registry misaligned")
    groups = {"all": np.ones(len(ix), bool)}
    for key in ("magnitude_group", "missing_wise", "photsys"):
        values = np.asarray(design[key])[ix]
        candidates = (
            ["r_bright", "r_faint", "invalid_r"]
            if key == "magnitude_group"
            else ([False, True] if key == "missing_wise" else ["N", "S", "unknown"])
        )
        # Preserve exact registry names as well as explicit empty predeclared categories.
        for value in sorted(set(candidates + values.tolist()), key=str):
            groups[f"{key}:{value}"] = values == value
    return groups


def comparison_diagnostics(y, p1, b1, sky, groups, c):
    output = []
    for name, keep in groups.items():
        n = int(keep.sum())
        blocks = len(np.unique(sky[keep]))
        record = {
            "group": name,
            "rows": n,
            "blocks": blocks,
            "status": "empty" if not n else "validation_development",
        }
        if n:
            for method, arrays in (("P1", p1), ("B1", b1)):
                q = arrays["quantiles"][keep]
                truth = y[keep]
                record[method] = {
                    "mean_crps": float(np.mean(arrays["crps"][keep])),
                    **quantile_metrics(truth, q, c["quantiles"]),
                    "common_density_nll": nll_summary(arrays["common_density_nll"][keep]),
                }
            for metric, values in {
                "paired_crps_P1_minus_B1": p1["crps"] - b1["crps"],
                "P1_coverage90": (
                    (y >= p1["quantiles"][:, 1]) & (y <= p1["quantiles"][:, 5])
                ).astype(float),
                "B1_coverage90": (
                    (y >= b1["quantiles"][:, 1]) & (y <= b1["quantiles"][:, 5])
                ).astype(float),
                "paired_width90_P1_minus_B1": (p1["quantiles"][:, 5] - p1["quantiles"][:, 1])
                - (b1["quantiles"][:, 5] - b1["quantiles"][:, 1]),
            }.items():
                record[metric] = block_mean_interval(
                    values[keep],
                    sky[keep],
                    seed=c["bootstrap_seed"],
                    replicates=c["bootstrap_replicates"],
                )
        output.append(record)
    return output


def run_probabilistic(config, root, *, execute=False, profile=False, run_id=None):
    c = load_density_plan(config)
    root = Path(root).resolve()
    if run_id is not None:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", run_id):
            raise RedshiftLabError("Invalid run identity")
        c["run_id"] = run_id
    if not execute:
        return {
            "status": "dry_run",
            "phase": "05",
            "plan": c,
            "profile": profile,
            "label_access": ["train", "validation"],
            "final_test_state": "closed",
            "network_requests": 0,
        }
    output = root / "artifacts" / c["run_id"]
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "config.json", c)
    audit = []
    budget = Budget(root, output, c["resources"])
    old_handler = signal.signal(signal.SIGALRM, budget.check)
    signal.setitimer(signal.ITIMER_REAL, 1, 1)
    try:
        budget.disk()
        with closed_role_guard(audit), threadpool_limits(limits=1):
            base = root / c["baseline"]
            base_manifest = verify_artifacts(base, c["baseline_manifest_sha256"])
            if base_manifest["kind"] != "baseline_validation_run" or base_manifest["profile_only"]:
                raise RedshiftLabError("Need completed Phase04 core baseline")
            data = development_inputs(root, c)
            selected = []
            candidates = []
            for feature in c["feature_sets"][:1] if profile else c["feature_sets"]:
                for seed in c["seeds"][:1] if profile else c["seeds"]:
                    budget.cell_start = time.monotonic()
                    cell = output / f"{feature}_{seed}"
                    cell.mkdir()
                    ix = np.flatnonzero(data["selections"][seed])
                    if profile:
                        ix = ix[np.linspace(0, len(ix) - 1, min(1000, len(ix)), dtype=int)]
                    vi = validation_index(len(data["validation"]["ids"]), profile)
                    train, val = data["train"], data["validation"]
                    ids = train["ids"][ix].tolist()
                    measurements = {k: v[ix] for k, v in train["measurements"].items()}
                    pre = PhotometryPreprocessor(feature).fit(
                        measurements, fit_ids=ids, role="train"
                    )
                    pre.save(cell / "preprocessor.json")
                    np.savez_compressed(cell / "fit_ids.npz", target_id=train["ids"][ix])
                    x = pre.transform(measurements, role="train")
                    xv = pre.transform(
                        {k: v[vi] for k, v in val["measurements"].items()}, role="validation"
                    )
                    y, yv = train["y"][ix], val["y"][vi]
                    winner = None
                    for k in (
                        c["component_candidates"][:1] if profile else c["component_candidates"]
                    ):
                        candidate = cell / f"C{k}"
                        candidate.mkdir()
                        start = time.monotonic()

                        def epoch(event, model, candidate=candidate, start=start):
                            budget.check()
                            with (candidate / "epochs.jsonl").open("a") as f:
                                f.write(
                                    json.dumps(
                                        {**event, "elapsed_seconds": time.monotonic() - start}
                                    )
                                    + "\n"
                                )
                            if event["best_checkpoint"]:
                                np.savez_compressed(
                                    candidate / f"checkpoint-{event['epoch']:03d}.npz",
                                    **model.arrays,
                                )

                        model = MixtureDensity(
                            components=k,
                            hidden=c["hidden"],
                            support=c["support"],
                            scale_bounds=c["scale_bounds"],
                            seed=seed,
                            batch_rows=c["batch_rows"],
                        )
                        epochs = min(5, c["max_epochs"]) if profile else c["max_epochs"]
                        model.fit(
                            x,
                            y,
                            fit_ids=ids,
                            role="train",
                            validation=(xv, yv),
                            max_epochs=epochs,
                            patience=min(c["patience"], epochs),
                            min_delta=c["min_delta"],
                            learning_rate=c["learning_rate"],
                            l2=c["l2"],
                            gradient_norm=c["gradient_norm"],
                            on_epoch=epoch,
                        )
                        fit_seconds = time.monotonic() - start
                        start = time.monotonic()
                        metrics, arrays = evaluate_density(model, xv, yv, c)
                        record = {
                            "feature_set": feature,
                            "seed": seed,
                            "method": "P1",
                            "components": k,
                            "model_path": str((candidate / "model").relative_to(output)),
                            "train_rows": len(y),
                            "validation_rows": len(yv),
                            "validation_blocks": len(np.unique(val["groups"][vi])),
                            "fit_ids_sha256": pre.state["fit_ids_sha256"],
                            "fit_seconds": fit_seconds,
                            "inference_seconds": time.monotonic() - start,
                            "metrics": metrics,
                            "best_epoch": model.metadata["best_epoch"],
                            "epochs_completed": model.metadata["epochs_completed"],
                        }
                        model.save(candidate / "model")
                        candidates.append(record)
                        with (output / "progress.jsonl").open("a") as f:
                            f.write(json.dumps(record, allow_nan=False) + "\n")
                        if (
                            winner is None
                            or metrics["mean_crps"] < winner[0]["metrics"]["mean_crps"]
                        ):
                            winner = (record, arrays, model)
                    record, p1, model = winner
                    selected.append(record)
                    loaded = MixtureDensity.load(output / record["model_path"])
                    np.testing.assert_array_equal(
                        loaded.predict_distribution(xv, p1["edges"]), p1["masses"]
                    )
                    np.savez_compressed(cell / "P1_validation.npz", target_id=val["ids"][vi], **p1)
                    if not profile:
                        baseline_pre = PhotometryPreprocessor.load(
                            base / f"{feature}_{seed}/preprocessor.json"
                        )
                        if baseline_pre.state != pre.state:
                            raise RedshiftLabError("P1/B1 selected-source preprocessing differs")
                        b1_model = Baseline.load(base / f"{feature}_{seed}/B1")
                        b1_metrics, b1 = density_diagnostics(
                            yv,
                            b1_model.predict_distribution(xv),
                            p1["edges"],
                            c["quantiles"],
                            pit_seed=c["pit_seed"],
                        )
                        b1.update(edges=p1["edges"], masses=b1_model.predict_distribution(xv))
                        np.savez_compressed(
                            cell / "B1_validation.npz", target_id=val["ids"][vi], **b1
                        )
                        write_json(cell / "B1_metrics.json", b1_metrics)
                        groups = validation_groups(root, c, data, vi)
                        write_json(
                            cell / "group_diagnostics.json",
                            comparison_diagnostics(yv, p1, b1, val["groups"][vi], groups, c),
                        )
                        refinement = []
                        for bins in c["refinement_bins"]:
                            edges = np.linspace(*c["support"], bins + 1)
                            pm = loaded.predict_distribution(xv, edges)
                            b1_model.edges = edges
                            bm = b1_model.predict_distribution(xv)
                            for name, mass in (("P1", pm), ("B1", bm)):
                                metrics_r, arrays_r = density_diagnostics(
                                    yv, mass, edges, c["quantiles"], pit_seed=c["pit_seed"]
                                )
                                original = p1 if name == "P1" else b1
                                refinement.append(
                                    {
                                        "method": name,
                                        "bins": bins,
                                        "metrics": metrics_r,
                                        "mean_absolute_quantile_difference_from150": float(
                                            np.mean(
                                                np.abs(
                                                    arrays_r["quantiles"] - original["quantiles"]
                                                )
                                            )
                                        ),
                                    }
                                )
                        write_json(cell / "resolution.json", refinement)
                        # B3 stays interval-only; verify IDs before comparing its diagnostics.
                        b3 = pq.read_table(
                            base / f"{feature}_{seed}/B3_validation.parquet"
                        ).to_pydict()
                        if b3["target_id"] != val["ids"].tolist():
                            raise RedshiftLabError("B3 reference IDs differ")
                        raw = np.column_stack([b3[f"raw_q_{q}"] for q in c["quantiles"]])
                        write_json(
                            cell / "B3_interval_only.json",
                            quantile_metrics(val["y"], raw, c["quantiles"]),
                        )
                    budget.disk()
            write_json(output / "candidates.json", candidates)
            write_json(output / "selected.json", selected)
            write_json(output / "access_audit.json", audit)
        resources = budget.disk()
        manifest = {
            "kind": "probabilistic_validation_run",
            "version": 1,
            "status": "success",
            "phase": "05",
            "run_id": c["run_id"],
            "profile_only": profile,
            "created_utc": utc_now(),
            "elapsed_seconds": time.monotonic() - budget.start,
            "runtime": runtime_context(root),
            "resources": resources,
            "benchmark_manifest_sha256": c["benchmark_manifest_sha256"],
            "baseline_manifest_sha256": c["baseline_manifest_sha256"],
            "final_test_state": "closed",
            "label_roles": ["train", "validation"],
            "network_requests": 0,
            "files": {
                str(p.relative_to(output)): {"bytes": p.stat().st_size, "sha256": file_hash(p)}
                for p in sorted(output.rglob("*"))
                if p.is_file()
            },
        }
        write_json(output / "manifest.json", manifest)
        return {
            "status": "success",
            "bundle": str(output),
            "profile_only": profile,
            "candidates": len(candidates),
            "selected_models": len(selected),
            "elapsed_seconds": manifest["elapsed_seconds"],
            "peak_rss_bytes": manifest["runtime"]["process_peak_rss_bytes"],
            "final_test_state": "closed",
        }
    except BaseException as exc:
        write_json(
            output / "failure.json",
            {
                "utc": utc_now(),
                "error_type": type(exc).__name__,
                "message": str(exc),
                "final_test_state": "closed",
            },
        )
        write_json(output / "failure_access_audit.json", audit)
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old_handler)


def reproduce_probabilistic(bundle, root):
    bundle, root = Path(bundle).resolve(), Path(root).resolve()
    m = verify_artifacts(bundle)
    if m["kind"] != "probabilistic_validation_run":
        raise RedshiftLabError("Not Phase05 density run")
    c = load_density_plan(bundle / "config.json")
    if m.get("diagnostic_repair"):
        parent = root / m["parent_density_run"]
        verify_artifacts(parent, m["parent_density_manifest_sha256"])
        for p in parent.rglob("*.npz"):
            if p.name.startswith("checkpoint-") or p.name in {"state.npz", "fit_ids.npz"}:
                if file_hash(p) != file_hash(bundle / p.relative_to(parent)):
                    raise RedshiftLabError("Diagnostic repair changed fitted state/IDs")
    context = runtime_context(root)
    for key in ("master_sha256", "dependency_lock_sha256"):
        if m["runtime"][key] != context[key]:
            raise RedshiftLabError("Density replay context/source changed")
    audit = []
    with closed_role_guard(audit), threadpool_limits(limits=1):
        base = root / c["baseline"]
        verify_artifacts(base, c["baseline_manifest_sha256"])
        data = development_inputs(root, c)
        selected = json.loads((bundle / "selected.json").read_text())
        candidates = json.loads((bundle / "candidates.json").read_text())
        for record in selected:
            feature, seed = record["feature_set"], record["seed"]
            cell = bundle / f"{feature}_{seed}"
            ix = np.flatnonzero(data["selections"][seed])
            if m["profile_only"]:
                ix = ix[np.linspace(0, len(ix) - 1, min(1000, len(ix)), dtype=int)]
            vi = validation_index(len(data["validation"]["ids"]), m["profile_only"])
            train, val = data["train"], data["validation"]
            ids = train["ids"][ix].tolist()
            pre = PhotometryPreprocessor.load(cell / "preprocessor.json")
            new = PhotometryPreprocessor(feature).fit(
                {k: v[ix] for k, v in train["measurements"].items()}, fit_ids=ids, role="train"
            )
            if new.state != pre.state:
                raise RedshiftLabError("Density preprocessing did not reproduce")
            with np.load(cell / "fit_ids.npz", allow_pickle=False) as saved:
                np.testing.assert_array_equal(saved["target_id"], ids)
            xv = pre.transform(
                {k: v[vi] for k, v in val["measurements"].items()}, role="validation"
            )
            yv = val["y"][vi]
            model = MixtureDensity.load(bundle / record["model_path"])
            if model.metadata["fit_ids_sha256"] != pre.state["fit_ids_sha256"]:
                raise RedshiftLabError("Density fit-ID mismatch")
            metrics, arrays = evaluate_density(model, xv, yv, c)
            if metrics != record["metrics"]:
                raise RedshiftLabError("Density scores changed on replay")
            with np.load(cell / "P1_validation.npz", allow_pickle=False) as saved:
                np.testing.assert_array_equal(saved["target_id"], val["ids"][vi])
                for key, value in arrays.items():
                    np.testing.assert_array_equal(saved[key], value)
            peers = [r for r in candidates if r["feature_set"] == feature and r["seed"] == seed]
            if min(peers, key=lambda r: r["metrics"]["mean_crps"]) != record:
                raise RedshiftLabError("Candidate choice changed")
            if not m["profile_only"]:
                b1 = Baseline.load(base / f"{feature}_{seed}/B1")
                bm = b1.predict_distribution(xv)
                bmetrics, barrays = density_diagnostics(
                    yv, bm, arrays["edges"], c["quantiles"], pit_seed=c["pit_seed"]
                )
                if bmetrics != json.loads((cell / "B1_metrics.json").read_text()):
                    raise RedshiftLabError("B1 density scores changed")
                with np.load(cell / "B1_validation.npz", allow_pickle=False) as saved:
                    for key, value in barrays.items():
                        np.testing.assert_array_equal(saved[key], value)
                groups = validation_groups(root, c, data, vi)
                observed = comparison_diagnostics(yv, arrays, barrays, val["groups"][vi], groups, c)
                if observed != json.loads((cell / "group_diagnostics.json").read_text()):
                    raise RedshiftLabError("Group/block summaries changed")
                refinement = []
                for bins in c["refinement_bins"]:
                    edges = np.linspace(*c["support"], bins + 1)
                    b1.edges = edges
                    for name, mass in (
                        ("P1", model.predict_distribution(xv, edges)),
                        ("B1", b1.predict_distribution(xv)),
                    ):
                        rm, ra = density_diagnostics(
                            yv, mass, edges, c["quantiles"], pit_seed=c["pit_seed"]
                        )
                        original = arrays if name == "P1" else barrays
                        refinement.append(
                            {
                                "method": name,
                                "bins": bins,
                                "metrics": rm,
                                "mean_absolute_quantile_difference_from150": float(
                                    np.mean(np.abs(ra["quantiles"] - original["quantiles"]))
                                ),
                            }
                        )
                if refinement != json.loads((cell / "resolution.json").read_text()):
                    raise RedshiftLabError("Grid sensitivity changed")
    return {
        "status": "verified",
        "kind": m["kind"],
        "selected_models": len(selected),
        "profile_only": m["profile_only"],
        "final_test_state": "closed",
        "scope": "Model/preprocessing/mass/score/quantile/group/resolution replay; no refit",
        "recorded_source_tree_sha256": m["runtime"]["source_tree_sha256"],
        "current_source_tree_sha256": context["source_tree_sha256"],
        "exact_source_snapshot": context["source_tree_sha256"]
        == m["runtime"]["source_tree_sha256"],
    }


def repair_density_diagnostics(plan_path, root, *, execute=False):
    """Reuse immutable fitted models; fix only documented CDF rounding diagnostics."""
    plan = json.loads(read_bounded(plan_path, 65536))
    expected = {
        "version",
        "phase",
        "kind",
        "run_id",
        "parent",
        "parent_manifest_sha256",
        "original_start_utc",
        "original_deadline_utc",
        "max_campaign_artifact_bytes",
    }
    if (
        set(plan) != expected
        or (plan["version"], plan["phase"], plan["kind"]) != (1, "05", "diagnostic_roundoff_replay")
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", plan["run_id"])
        or Path(plan["parent"]).is_absolute()
        or ".." in Path(plan["parent"]).parts
        or not re.fullmatch(r"[a-f0-9]{64}", plan["parent_manifest_sha256"])
        or not 0 < plan["max_campaign_artifact_bytes"] <= 250_000_000
    ):
        raise RedshiftLabError("Invalid bounded diagnostic repair plan")
    start = datetime.fromisoformat(plan["original_start_utc"])
    deadline = datetime.fromisoformat(plan["original_deadline_utc"])
    if (
        start.tzinfo is None
        or deadline.tzinfo is None
        or not 0 < (deadline - start).total_seconds() <= 7200
    ):
        raise RedshiftLabError("Diagnostic repair cannot reset original campaign deadline")
    if not execute:
        return {
            "status": "dry_run",
            "plan": plan,
            "model_refitting": False,
            "final_test_state": "closed",
        }
    root = Path(root).resolve()
    parent = root / plan["parent"]
    pm = verify_artifacts(parent, plan["parent_manifest_sha256"])
    if pm["kind"] != "probabilistic_validation_run" or pm["profile_only"]:
        raise RedshiftLabError("Repair requires completed original density campaign")
    c = load_density_plan(parent / "config.json")
    c["run_id"] = plan["run_id"]
    remaining = int((deadline - datetime.now(UTC)).total_seconds())
    if remaining <= 0:
        raise RedshiftLabError("Original density campaign deadline has elapsed")
    output = root / "artifacts" / plan["run_id"]
    exclude = {
        "manifest.json",
        "config.json",
        "candidates.json",
        "selected.json",
        "access_audit.json",
        "progress.jsonl",
    }
    shutil.copytree(
        parent, output, ignore=lambda path, names: exclude if Path(path) == parent else []
    )
    write_json(output / "config.json", c)
    write_json(output / "repair_plan.json", plan)
    budget = Budget(root, output, {**c["resources"], "max_run_seconds": remaining})
    audit = []
    previous = signal.signal(signal.SIGALRM, budget.check)
    signal.setitimer(signal.ITIMER_REAL, 1, 1)

    def replace(path, value):
        path.unlink()  # New descendant copy only; never an original archive.
        write_json(path, value)

    try:
        budget.disk()
        with closed_role_guard(audit), threadpool_limits(limits=1):
            data = development_inputs(root, c)
            original = json.loads((parent / "candidates.json").read_text())
            choices = json.loads((parent / "selected.json").read_text())
            candidates = []
            selected = []
            for feature in c["feature_sets"]:
                for seed in c["seeds"]:
                    budget.cell_start = time.monotonic()
                    cell = output / f"{feature}_{seed}"
                    pre = PhotometryPreprocessor.load(cell / "preprocessor.json")
                    val = data["validation"]
                    xv = pre.transform(val["measurements"], role="validation")
                    y = val["y"]
                    picked = next(
                        r for r in choices if r["feature_set"] == feature and r["seed"] == seed
                    )
                    for old in [
                        r for r in original if r["feature_set"] == feature and r["seed"] == seed
                    ]:
                        model = MixtureDensity.load(output / old["model_path"])
                        metrics, arrays = evaluate_density(model, xv, y, c)
                        for key, value in old["metrics"].items():
                            if not key.startswith("pit") and metrics[key] != value:
                                raise RedshiftLabError(
                                    "PIT repair changed non-PIT scientific output"
                                )
                        record = {**old, "metrics": metrics}
                        candidates.append(record)
                        if old["components"] == picked["components"]:
                            selected.append(record)
                            p1 = arrays
                            winner = model
                    np.savez_compressed(cell / "P1_validation.npz", target_id=val["ids"], **p1)
                    base = root / c["baseline"]
                    b1 = Baseline.load(base / f"{feature}_{seed}/B1")
                    bm = b1.predict_distribution(xv)
                    bmetrics, ba = density_diagnostics(
                        y, bm, p1["edges"], c["quantiles"], pit_seed=c["pit_seed"]
                    )
                    ba.update(edges=p1["edges"], masses=bm)
                    np.savez_compressed(cell / "B1_validation.npz", target_id=val["ids"], **ba)
                    replace(cell / "B1_metrics.json", bmetrics)
                    groups = validation_groups(root, c, data, np.arange(len(y)))
                    replace(
                        cell / "group_diagnostics.json",
                        comparison_diagnostics(y, p1, ba, val["groups"], groups, c),
                    )
                    refinement = []
                    for bins in c["refinement_bins"]:
                        edges = np.linspace(*c["support"], bins + 1)
                        b1.edges = edges
                        for name, mass in (
                            ("P1", winner.predict_distribution(xv, edges)),
                            ("B1", b1.predict_distribution(xv)),
                        ):
                            rm, ra = density_diagnostics(
                                y, mass, edges, c["quantiles"], pit_seed=c["pit_seed"]
                            )
                            original_arrays = p1 if name == "P1" else ba
                            refinement.append(
                                {
                                    "method": name,
                                    "bins": bins,
                                    "metrics": rm,
                                    "mean_absolute_quantile_difference_from150": float(
                                        np.mean(
                                            np.abs(ra["quantiles"] - original_arrays["quantiles"])
                                        )
                                    ),
                                }
                            )
                    replace(cell / "resolution.json", refinement)
                    budget.disk()
            write_json(output / "candidates.json", candidates)
            write_json(output / "selected.json", selected)
            write_json(output / "access_audit.json", audit)
            write_json(
                output / "inherited_training_progress.json",
                {"parent": plan["parent"], "sha256": file_hash(parent / "progress.jsonl")},
            )
        campaign_bytes = sum(
            p.stat().st_size
            for d in (root / "artifacts").glob("phase05*")
            for p in d.rglob("*")
            if p.is_file()
        )
        if campaign_bytes > plan["max_campaign_artifact_bytes"]:
            raise RedshiftLabError("Cumulative Phase05 artifact cap reached")
        cumulative = (datetime.now(UTC) - start).total_seconds()
        if cumulative > 7200:
            raise RedshiftLabError("Original Phase05 clock exceeded")
        resources = budget.disk()
        manifest = {
            **pm,
            "run_id": c["run_id"],
            "created_utc": utc_now(),
            "runtime": runtime_context(root),
            "diagnostic_repair": True,
            "training_performed": False,
            "training_runtime": pm["runtime"],
            "elapsed_seconds": time.monotonic() - budget.start,
            "original_training_seconds": pm["elapsed_seconds"],
            "cumulative_campaign_seconds": cumulative,
            "original_deadline_utc": plan["original_deadline_utc"],
            "parent_density_run": plan["parent"],
            "parent_density_manifest_sha256": plan["parent_manifest_sha256"],
            "resources": resources,
            "cumulative_phase_artifact_bytes": campaign_bytes,
            "files": {
                str(p.relative_to(output)): {"bytes": p.stat().st_size, "sha256": file_hash(p)}
                for p in sorted(output.rglob("*"))
                if p.is_file()
            },
        }
        write_json(output / "manifest.json", manifest)
        verify_artifacts(parent, plan["parent_manifest_sha256"])
        return {
            "status": "success",
            "bundle": str(output),
            "training_performed": False,
            "cumulative_campaign_seconds": cumulative,
            "final_test_state": "closed",
        }
    except BaseException as exc:
        write_json(
            output / "failure.json",
            {"utc": utc_now(), "error_type": type(exc).__name__, "message": str(exc)},
        )
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
