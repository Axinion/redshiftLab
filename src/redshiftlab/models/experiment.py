"""Phase04 bounded development-only baseline training and offline replay."""

import contextlib
import importlib.metadata
import json
import os
import re
import signal
import time
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from threadpoolctl import threadpool_limits

from redshiftlab.errors import PhaseBoundaryError, RedshiftLabError
from redshiftlab.evaluation.baselines import (
    histogram_risk,
    paired_block_summary,
    point_metrics,
    quantile_metrics,
)
from redshiftlab.features.preprocess import PhotometryPreprocessor
from redshiftlab.models.baselines import Baseline
from redshiftlab.provenance import json_bytes, read_bounded, runtime_context, utc_now
from redshiftlab.splits.bundle import file_hash, load_covariates, load_labels


def write_json(path, value):
    with Path(path).open("xb") as f:
        f.write(json_bytes(value))


def load_plan(path):
    c = json.loads(read_bounded(path, 65536))
    if (c.get("version"), c.get("phase")) != (1, "04"):
        raise RedshiftLabError("Expected Phase04 plan v1")
    expected = {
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
        "knn_candidates",
        "leaf_candidates",
        "max_iter",
        "learning_rate",
        "min_samples_leaf",
        "l2_regularization",
        "quantiles",
        "prediction_batch_rows",
        "bootstrap_seed",
        "bootstrap_replicates",
        "resources",
    }
    if set(c) != expected:
        raise RedshiftLabError("Unexpected/missing Phase04 plan fields")
    if (
        not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", c["run_id"])
        or Path(c["benchmark"]).is_absolute()
        or ".." in Path(c["benchmark"]).parts
        or not re.fullmatch(r"[a-f0-9]{64}", c["benchmark_manifest_sha256"])
    ):
        raise RedshiftLabError("Invalid run identity/benchmark pin")
    if (
        c["feature_sets"] != ["F1", "F0"]
        or c["seeds"] != [17, 43, 101]
        or c["source_condition"] != "moderate"
        or c["source_membership"] != "matched_control"
        or c["support"] != [0.001, 1.5]
        or c["bins"] != 150
        or c["quantiles"] != [0.025, 0.05, 0.16, 0.5, 0.84, 0.95, 0.975]
    ):
        raise RedshiftLabError("Plan changes frozen scientific baseline design")
    for key, lo, hi in (
        ("max_iter", 1, 100),
        ("min_samples_leaf", 2, 100),
        ("prediction_batch_rows", 1, 256),
        ("bootstrap_replicates", 1, 1000),
    ):
        if type(c[key]) is not int or not lo <= c[key] <= hi:
            raise RedshiftLabError(f"Invalid bounded {key}")
    if (
        not 0 < c["learning_rate"] <= 1
        or not 0 <= c["l2_regularization"] <= 100
        or any(type(v) is not int for v in (c["bootstrap_seed"], *c["seeds"]))
    ):
        raise RedshiftLabError("Invalid numerical settings")
    for name, maximum in (("knn_candidates", 256), ("leaf_candidates", 31)):
        values = c[name]
        if (
            not isinstance(values, list)
            or not 1 <= len(values) <= 2
            or len(set(values)) != len(values)
            or any(type(v) is not int or not 2 <= v <= maximum for v in values)
        ):
            raise RedshiftLabError("Candidate grid exceeds bounded plan")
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
        raise RedshiftLabError("Resource plan exceeds authorized limits")
    return c


def storage(root):
    logical = allocated = 0
    for folder in ("data", "artifacts"):
        for p in (root / folder).rglob("*"):
            if p.is_file():
                st = p.stat()
                logical += st.st_size
                allocated += st.st_blocks * 512
    return {"logical_bytes": logical, "allocated_file_bytes": allocated}


@contextlib.contextmanager
def closed_role_guard(audit):
    """Enforce/read-audit actual Parquet access, including lineage verification."""
    original = pq.read_table

    def guarded(path, *args, **kwargs):
        text = str(path)
        columns = kwargs.get("columns")
        if "private/labels_" in text:
            role = Path(text).stem.removeprefix("labels_")
            if role not in {"train", "validation"} and columns != ["target_id"]:
                raise PhaseBoundaryError("Closed role labels cannot enter development fitting")
            audit.append({"file": f"private/labels_{role}.parquet", "columns": columns})
        if "/covariates/test.parquet" in text and columns != ["target_id"]:
            raise PhaseBoundaryError("Final-test covariates remain closed")
        if "/covariates/" in text or "/selections/" in text:
            audit.append({"file": "/".join(Path(text).parts[-2:]), "columns": columns})
        return original(path, *args, **kwargs)

    pq.read_table = guarded
    try:
        yield
    finally:
        pq.read_table = original


def development_inputs(root, c):
    bundle = root / c["benchmark"]
    if file_hash(bundle / "manifest.json") != c["benchmark_manifest_sha256"]:
        raise RedshiftLabError("Frozen benchmark manifest mismatch")
    tables = {}
    for role in ("train", "validation"):
        x = load_covariates(bundle, role).to_pydict()
        y = load_labels(bundle, role).to_pydict()
        if x["target_id"] != y["target_id"]:
            raise RedshiftLabError("Development input alignment mismatch")
        tables[role] = {
            "ids": np.asarray(x.pop("target_id"), dtype=np.int64),
            "measurements": {k: np.asarray(v, float) for k, v in x.items()},
            "y": np.asarray(y["z_spec"], float),
        }
    identities = pq.read_table(
        bundle / "identities.parquet", columns=["target_id", "sky_group", "role"]
    )
    ledger = identities.to_pydict()
    groups = {
        i: g
        for i, g, role in zip(ledger["target_id"], ledger["sky_group"], ledger["role"], strict=True)
        if role == "validation"
    }
    tables["validation"]["groups"] = np.asarray([groups[i] for i in tables["validation"]["ids"]])
    tables["selections"] = {}
    for seed in c["seeds"]:
        s = pq.read_table(
            bundle / f"selections/train_{c['source_condition']}_{seed}.parquet"
        ).to_pydict()
        if s["target_id"] != tables["train"]["ids"].tolist():
            raise RedshiftLabError("Selected-source alignment mismatch")
        tables["selections"][seed] = np.asarray(s[c["source_membership"]], bool)
    return tables


def settings(c, method):
    if method == "B0":
        return [{}]
    if method == "B1":
        return [{"k": k} for k in c["knn_candidates"]]
    base = {
        key: c[key]
        for key in ("max_iter", "learning_rate", "min_samples_leaf", "l2_regularization")
    }
    if method == "B3":
        base["quantiles"] = c["quantiles"]
    return [{**base, "max_leaf_nodes": leaves} for leaves in c["leaf_candidates"]]


def score_model(model, x, y):
    if model.method == "B1":
        masses = model.predict_distribution(x)
        from redshiftlab.models.baselines import histogram_median

        pred = histogram_median(masses, model.edges)
        loss = histogram_risk(y, masses, model.edges)
        extras = {
            "histogram_mass_max_error": float(np.max(np.abs(masses.sum(axis=1) - 1))),
            "mean_first_bin_mass": float(np.mean(masses[:, 0])),
            "mean_last_bin_mass": float(np.mean(masses[:, -1])),
        }
    elif model.method == "B3":
        raw = model.predict_quantiles(x, repair=False)
        extras = quantile_metrics(y, raw, model.settings["quantiles"])
        pred = np.sort(raw, axis=1)[:, model.settings["quantiles"].index(0.5)]
        loss = extras["raw_mean_pinball_loss"]
    else:
        pred = model.predict_point(x)
        extras = {}
        loss = point_metrics(y, pred)["normalized_rmse"]
    return pred, float(loss), {**point_metrics(y, pred), **extras}


def validation_index(n, profile):
    return np.linspace(0, n - 1, min(256, n), dtype=int) if profile else np.arange(n)


class Budget:
    """Periodic signal checks plus operation-boundary disk checks; no swapping to scale."""

    def __init__(self, root, output, resources):
        self.root, self.output, self.resources = root, output, resources
        self.start = self.cell_start = time.monotonic()

    def check(self, *_):
        import platform
        import resource

        elapsed = time.monotonic() - self.start
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        rss *= 1 if platform.system() == "Darwin" else 1024
        if (
            rss > self.resources["max_process_rss_bytes"]
            or elapsed > self.resources["max_run_seconds"]
            or time.monotonic() - self.cell_start > self.resources["max_cell_seconds"]
        ):
            raise RedshiftLabError("Development RSS/time budget reached; preserve partial run")

    def disk(self):
        self.check()
        use = storage(self.root)
        artifact = sum(p.stat().st_size for p in self.output.rglob("*") if p.is_file())
        if (
            max(use.values()) > self.resources["max_working_bytes"]
            or artifact > self.resources["max_artifact_bytes"]
        ):
            raise RedshiftLabError("Development working/artifact storage cap reached")
        return {**use, "run_artifact_bytes": artifact}


def run_baselines(config, root, *, execute=False, profile=False, run_id=None):
    c = load_plan(config)
    root = Path(root).resolve()
    if run_id is not None:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", run_id):
            raise RedshiftLabError("Invalid explicit run ID")
        c["run_id"] = run_id
    if not execute:
        return {
            "status": "dry_run",
            "phase": "04",
            "plan": c,
            "profile": profile,
            "label_access": ["train", "validation"],
            "test_state": "closed",
            "network_requests": 0,
        }
    output = root / "artifacts" / c["run_id"]
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "config.json", c)
    start = utc_now()
    budget = Budget(root, output, c["resources"])
    prior_handler = signal.signal(signal.SIGALRM, budget.check)
    signal.setitimer(signal.ITIMER_REAL, 1, 1)
    audit = []
    try:
        budget.disk()
        with closed_role_guard(audit), threadpool_limits(limits=1):
            data = development_inputs(root, c)
            records, selected = [], []
            for feature_set in c["feature_sets"][:1] if profile else c["feature_sets"]:
                for seed in c["seeds"][:1] if profile else c["seeds"]:
                    budget.cell_start = time.monotonic()
                    keep = data["selections"][seed]
                    train = data["train"]
                    ix = np.flatnonzero(keep)
                    if profile:
                        # Spread across sorted IDs, never outcome-dependent; engineering only.
                        ix = ix[np.linspace(0, len(ix) - 1, min(1000, len(ix)), dtype=int)]
                    ids = train["ids"][ix].tolist()
                    measurements = {k: v[ix] for k, v in train["measurements"].items()}
                    val = data["validation"]
                    vs = validation_index(len(val["ids"]), profile)
                    cell = output / f"{feature_set}_{seed}"
                    cell.mkdir()
                    pre = PhotometryPreprocessor(feature_set).fit(
                        measurements, fit_ids=ids, role="train"
                    )
                    pre.save(cell / "preprocessor.json")
                    x = pre.transform(measurements, role="train")
                    xv = pre.transform(
                        {k: v[vs] for k, v in val["measurements"].items()}, role="validation"
                    )
                    y, yv = train["y"][ix], val["y"][vs]
                    np.savez_compressed(
                        cell / "fit_ids.npz", target_id=np.asarray(ids, dtype=np.int64)
                    )
                    predictions = {}
                    for method in ("B0", "B1", "B2", "B3"):
                        best = None
                        grid = settings(c, method)
                        for candidate, parameters in enumerate(grid[:1] if profile else grid):
                            t = time.monotonic()
                            model = Baseline(
                                method,
                                settings=parameters,
                                seed=seed,
                                edges=np.linspace(*c["support"], c["bins"] + 1),
                                batch_rows=c["prediction_batch_rows"],
                            )
                            model.fit(x, y, fit_ids=ids, role="train")
                            fit_seconds = time.monotonic() - t
                            t = time.monotonic()
                            pred, loss, metrics = score_model(model, xv, yv)
                            inference_seconds = time.monotonic() - t
                            budget.check()
                            record = {
                                "feature_set": feature_set,
                                "seed": seed,
                                "method": method,
                                "candidate": candidate,
                                "settings": parameters,
                                "validation_loss": loss,
                                "fit_seconds": fit_seconds,
                                "inference_seconds": inference_seconds,
                                "train_rows": len(y),
                                "validation_rows": len(yv),
                                "validation_blocks": len(np.unique(val["groups"][vs])),
                                "fit_ids_sha256": pre.state["fit_ids_sha256"],
                                "metrics": metrics,
                                "runtime_peak_rss_bytes": runtime_context(root)[
                                    "process_peak_rss_bytes"
                                ],
                            }
                            records.append(record)
                            with (output / "progress.jsonl").open("a") as f:
                                f.write(
                                    json.dumps({"utc": utc_now(), **record}, allow_nan=False) + "\n"
                                )
                                f.flush()
                                os.fsync(f.fileno())
                            if best is None or loss < best[0]:
                                best = (loss, model, pred, record)
                        _, winner, pred, record = best
                        model_dir = cell / method
                        winner.save(model_dir)
                        loaded = Baseline.load(model_dir)
                        np.testing.assert_allclose(
                            loaded.predict_point(xv), pred, rtol=0, atol=1e-12
                        )
                        predictions[method] = pred
                        columns = {"target_id": val["ids"][vs], "prediction": pred}
                        if method == "B3":
                            raw = loaded.predict_quantiles(xv, repair=False)
                            columns.update(
                                {f"raw_q_{q}": raw[:, j] for j, q in enumerate(c["quantiles"])}
                            )
                        pq.write_table(pa.table(columns), cell / f"{method}_validation.parquet")
                        selected.append(
                            {**record, "model_path": str(model_dir.relative_to(output))}
                        )
                    summary = paired_block_summary(
                        yv,
                        predictions,
                        val["groups"][vs],
                        seed=c["bootstrap_seed"],
                        replicates=c["bootstrap_replicates"],
                    )
                    write_json(cell / "paired_validation_bootstrap.json", summary)
                    budget.disk()
            write_json(output / "candidates.json", records)
            write_json(output / "selected.json", selected)
            write_json(output / "access_audit.json", audit)
        resources = budget.disk()
        manifest = {
            "kind": "baseline_validation_run",
            "version": 1,
            "status": "success",
            "run_id": c["run_id"],
            "phase": "04",
            "profile_only": profile,
            "started_utc": start,
            "completed_utc": utc_now(),
            "elapsed_seconds": time.monotonic() - budget.start,
            "runtime": runtime_context(root),
            "resources": resources,
            "package_versions": {
                name: importlib.metadata.version(name)
                for name in ("numpy", "scipy", "scikit-learn", "pyarrow", "threadpoolctl")
            },
            "benchmark_manifest_sha256": c["benchmark_manifest_sha256"],
            "label_roles": ["train", "validation"],
            "final_test_state": "closed",
            "calibration_adaptation_labels": "closed",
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
            "selected_models": len(selected),
            "candidates": len(records),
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
                "test_state": "closed",
            },
        )
        write_json(output / "failure_access_audit.json", audit)
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, prior_handler)


def reproduce_baselines(bundle, root):
    bundle, root = Path(bundle).resolve(), Path(root).resolve()
    m = json.loads(read_bounded(bundle / "manifest.json", 131072))
    if (m.get("kind"), m.get("version"), m.get("status")) != (
        "baseline_validation_run",
        1,
        "success",
    ):
        raise RedshiftLabError("Not a completed baseline run")
    for name, entry in m["files"].items():
        p = bundle / name
        if (
            not p.resolve().is_relative_to(bundle)
            or p.stat().st_size != entry["bytes"]
            or file_hash(p) != entry["sha256"]
        ):
            raise RedshiftLabError("Baseline artifact integrity mismatch")
    c = load_plan(bundle / "config.json")
    if m["benchmark_manifest_sha256"] != c["benchmark_manifest_sha256"]:
        raise RedshiftLabError("Baseline/benchmark contract mismatch")
    context = runtime_context(root)
    for key in ("master_sha256", "dependency_lock_sha256"):
        if context[key] != m["runtime"][key]:
            raise RedshiftLabError(f"Replay environment/source mismatch: {key}")
    audit = []
    with closed_role_guard(audit), threadpool_limits(limits=1):
        data = development_inputs(root, c)
        selected = json.loads((bundle / "selected.json").read_text())
        grouped = {}
        for record in selected:
            feature_set, seed = record["feature_set"], record["seed"]
            cell = bundle / f"{feature_set}_{seed}"
            pre = PhotometryPreprocessor.load(cell / "preprocessor.json")
            keep = np.flatnonzero(data["selections"][seed])
            if m["profile_only"]:
                keep = keep[np.linspace(0, len(keep) - 1, min(1000, len(keep)), dtype=int)]
            ids = data["train"]["ids"][keep]
            with np.load(cell / "fit_ids.npz", allow_pickle=False) as saved:
                np.testing.assert_array_equal(saved["target_id"], ids)
            refit_pre = PhotometryPreprocessor(feature_set).fit(
                {k: v[keep] for k, v in data["train"]["measurements"].items()},
                fit_ids=ids.tolist(),
                role="train",
            )
            if refit_pre.state != pre.state:
                raise RedshiftLabError("Train-only preprocessing does not reproduce")
            val = data["validation"]
            vs = validation_index(len(val["ids"]), m["profile_only"])
            xv = pre.transform(
                {k: v[vs] for k, v in val["measurements"].items()}, role="validation"
            )
            path = bundle / record["model_path"]
            if not path.resolve().is_relative_to(bundle):
                raise RedshiftLabError("Unsafe model path")
            model = Baseline.load(path)
            if model.metadata["fit_ids_sha256"] != pre.state["fit_ids_sha256"]:
                raise RedshiftLabError("Model/preprocessor fit identity mismatch")
            pred, loss, metrics = score_model(model, xv, val["y"][vs])
            saved = pq.read_table(cell / f"{model.method}_validation.parquet").to_pydict()
            if saved["target_id"] != val["ids"][vs].tolist():
                raise RedshiftLabError("Validation prediction identities changed")
            np.testing.assert_allclose(pred, saved["prediction"], atol=1e-12, rtol=0)
            if abs(loss - record["validation_loss"]) > 1e-12 or metrics != record["metrics"]:
                raise RedshiftLabError("Validation scores do not reproduce")
            if model.method == "B3":
                raw = model.predict_quantiles(xv, repair=False)
                for j, q in enumerate(c["quantiles"]):
                    np.testing.assert_allclose(raw[:, j], saved[f"raw_q_{q}"], atol=1e-12, rtol=0)
            grouped.setdefault((feature_set, seed), {})[model.method] = pred
        for (feature_set, seed), predictions in grouped.items():
            val = data["validation"]
            vs = validation_index(len(val["ids"]), m["profile_only"])
            observed = paired_block_summary(
                val["y"][vs],
                predictions,
                val["groups"][vs],
                seed=c["bootstrap_seed"],
                replicates=c["bootstrap_replicates"],
            )
            expected = json.loads(
                (bundle / f"{feature_set}_{seed}/paired_validation_bootstrap.json").read_text()
            )
            if expected != observed:
                raise RedshiftLabError("Paired block summary does not reproduce")
    return {
        "status": "verified",
        "kind": m["kind"],
        "selected_models": len(selected),
        "profile_only": m["profile_only"],
        "final_test_state": "closed",
        "recorded_source_tree_sha256": m["runtime"]["source_tree_sha256"],
        "current_source_tree_sha256": context["source_tree_sha256"],
        "exact_source_snapshot": context["source_tree_sha256"]
        == m["runtime"]["source_tree_sha256"],
        "scope": "Model/preprocessing/prediction/metric replay; refit via train with new run-id",
    }
