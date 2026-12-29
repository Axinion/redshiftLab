"""One registered no-fit final campaign; predictions are sealed before test outcomes."""

import contextlib
import io
import json
import signal
import tarfile
import time
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from redshiftlab.calibration.intervals import QUANTILES, IntervalCalibrator
from redshiftlab.calibration.ratios import DomainRatio
from redshiftlab.calibration.workflow import seal
from redshiftlab.cosmology.inputs import estimator_id, point_masses, read
from redshiftlab.cosmology.population import refined_uniform
from redshiftlab.cosmology.workflow import compute_case, family_summaries, numerical_setup
from redshiftlab.errors import RedshiftLabError
from redshiftlab.evaluation.density import grid_quantiles
from redshiftlab.evaluation.final_access import FinalAccess
from redshiftlab.evaluation.final_inputs import (
    data_input,
    load_model,
    load_plan,
    registry,
    verify_locks,
)
from redshiftlab.evaluation.final_metrics import score_case
from redshiftlab.evaluation.final_summary import summarize
from redshiftlab.features.preprocess import PhotometryPreprocessor
from redshiftlab.models.baselines import Baseline
from redshiftlab.models.density import MixtureDensity
from redshiftlab.models.experiment import Budget, write_json
from redshiftlab.models.probabilistic import verify_artifacts
from redshiftlab.provenance import (
    create_bundle,
    digest,
    json_bytes,
    runtime_context,
    utc_now,
    verify_bundle,
)
from redshiftlab.splits.bundle import file_hash


@contextlib.contextmanager
def no_scientific_fit():
    """Inference can rebuild a frozen kNN index; scientific fitting is forbidden."""
    classes = [Baseline, MixtureDensity, DomainRatio, IntervalCalibrator, PhotometryPreprocessor]
    originals = {cls: cls.fit for cls in classes}

    def forbidden(*args, **kwargs):
        raise RedshiftLabError("Scientific fitting is forbidden in the final campaign")

    try:
        for cls in classes:
            cls.fit = forbidden
        yield
    finally:
        for cls, original in originals.items():
            cls.fit = original


def final_metadata(value):
    if isinstance(value, list):
        return [final_metadata(v) for v in value]
    if isinstance(value, dict):
        return {k: final_metadata(v) for k, v in value.items()}
    if value == "validation_development":
        return "locked_final_test"
    if value == "development_conditional":
        return "locked_final_conditional"
    if value == "paired block resampling; fixed models/ratios/calibrators, validation reused":
        return "paired final sky blocks; fixed models/ratios/calibrators; seeds are not new skies"
    return value


def save_npz(path, arrays):
    with path.open("xb") as f:
        np.savez_compressed(f, **arrays)
    path.chmod(0o600)


def predict(root, d, data, edges):
    pre, model = load_model(root, d)
    x = pre.transform(data["measurements"], role=data["role"])
    p = {"target_id": data["ids"]}
    if d["kind"] in {"P1", "B1"}:
        p["masses"] = (
            model.predict_distribution(x, edges)
            if d["kind"] == "P1"
            else model.predict_distribution(x)
        )
        if d["kind"] == "B1":
            np.testing.assert_array_equal(model.edges, edges)
        p["prediction"] = grid_quantiles(p["masses"], edges, [0.5])[:, 0]
        if d["kind"] == "P1":
            p["native_quantiles"] = model.predict_quantiles(x, QUANTILES)
    elif d["kind"] == "B3":
        p["raw_quantiles"] = model.predict_quantiles(x, repair=False)
        p["prediction"] = np.sort(p["raw_quantiles"], axis=1)[:, 3]
    else:
        p["prediction"] = model.predict_point(x)
    return p


def calibrations(root, c, d, p, data):
    if d["feature_set"] != "F1":
        return
    n = c["numerical_plan"]
    base = root / n["calibration"] / f"F1_{d['seed']}"
    variants = (
        ["absolute"]
        if d["condition"] == "random_control" and d["method"] == "B2"
        else ["global", "group"]
        if d["method"] == "B3"
        else []
    )
    for variant in variants:
        path = base / f"{d['condition']}_{d['method']}_{variant}.json"
        cal = IntervalCalibrator.load(path)
        a, fallback = cal.predict(
            p["prediction"] if variant == "absolute" else p["raw_quantiles"],
            groups=data["magnitude_group"],
        )
        cd = {
            **d,
            "id": d["id"] + "_" + variant,
            "calibration_variant": variant,
            "calibrator_path": str(path.relative_to(root)),
            "parent_id": d["id"],
        }
        yield cd, {"target_id": data["ids"], "intervals": a, "fallback": fallback}


def context_arrays(data):
    return {
        "target_id": data["ids"],
        "sky": data["sky"],
        "r_mag": data["r_mag"],
        "magnitude_group": data["magnitude_group"],
        **{"measurement_" + k: v for k, v in data["measurements"].items()},
        **{f"group_{j}": v for j, v in enumerate(data["groups"].values())},
    }


def cached_data(prediction, role):
    meta = read(prediction / "context.json")
    with np.load(prediction / "context.npz", allow_pickle=False) as f:
        data = {
            "ids": f["target_id"],
            "sky": f["sky"],
            "r_mag": f["r_mag"],
            "magnitude_group": f["magnitude_group"],
            "role": role,
            "groups": {k: f[f"group_{j}"] for j, k in enumerate(meta["cohorts"])},
            "measurements": {
                k.removeprefix("measurement_"): f[k]
                for k in f.files
                if k.startswith("measurement_")
            },
        }
    return data


def load_prediction(prediction, d):
    with np.load(prediction / (d["id"] + ".npz"), allow_pickle=False) as f:
        return {k: f[k] for k in f.files}


def native_values(root, d, data, p):
    if d["kind"] == "P1" and d["calibration_variant"] == "uncalibrated":
        pre, model = load_model(root, d)
        x = pre.transform(data["measurements"], role=data["role"])
        p["native_log_density"] = model.log_prob(x, data["y"])
        pit, repair = model.cdf(x, data["y"], return_roundoff=True)
        p["pit_native_continuous"] = pit[:, 0]
        p["native_pit_roundoff_mask"] = repair[:, 0]
    return p


def population_estimates(root, d, data, p, edges):
    descriptor = {k: d[k] for k in ["feature_set", "seed", "condition", "method"]}
    descriptor.update(source=d["model_path"], selected_for_C2=d.get("selected_for_C2", False))
    point = p["prediction"]
    yield (
        {**descriptor, "representation": "point_histogram"},
        {n: point_masses(point, e) for n, e in edges.items()},
        point,
    )
    if "masses" not in p:
        return
    densities = {150: p["masses"]}
    if d["kind"] == "B1":
        densities.update(
            {n: refined_uniform(p["masses"], edges[150], n // 150)[0] for n in [300, 600]}
        )
    else:
        pre, model = load_model(root, d)
        x = pre.transform(data["measurements"], role=data["role"])
        densities.update({n: model.predict_distribution(x, edges[n]) for n in [300, 600]})
    yield {**descriptor, "representation": "density_stack"}, densities, None


def same_json(path, value):
    if read(path) != value:
        raise RedshiftLabError("Final replay JSON differs: " + str(path))


def same_npz(path, arrays):
    with np.load(path, allow_pickle=False) as f:
        if set(f.files) != set(arrays):
            raise RedshiftLabError("Final replay array schema differs")
        for k, v in arrays.items():
            np.testing.assert_array_equal(f[k], v, err_msg=str(path) + ":" + k)


def analyze(root, out, c, data, descriptors, *, profile, replay=False):
    n = c["numerical_plan"]
    pred = out / "predictions"
    analysis = out / "analysis"
    pop = analysis / "population"
    if not replay:
        analysis.mkdir()
        pop.mkdir()

    def store_json(path, value):
        same_json(path, value) if replay else write_json(path, value)

    def store_npz(path, value):
        same_npz(path, value) if replay else save_npz(path, value)

    geometry, edges, lenses, kernels, lk, errors = numerical_setup(n)
    store_json(pop / "cosmology.json", geometry.metadata())
    store_json(pop / "quadrature.json", errors)
    estimators = []
    for d in descriptors:
        start = time.monotonic()
        p = load_prediction(pred, d)
        np.testing.assert_array_equal(p["target_id"], data["ids"])
        p = native_values(root, d, data, p)
        cell = analysis / d["id"]
        if not replay:
            cell.mkdir()
        metrics, boot = score_case(d, p, data, n)
        store_json(cell / "metrics.json", metrics)
        store_npz(cell / "bootstrap.npz", boot)
        if d["calibration_variant"] == "uncalibrated":
            for descriptor, densities, point in population_estimates(root, d, data, p, edges):
                path = pop / estimator_id(descriptor)
                if not replay:
                    path.mkdir()
                result, stats, curves, bootstrap = compute_case(
                    descriptor,
                    densities,
                    point,
                    data,
                    n,
                    geometry,
                    edges,
                    lenses,
                    kernels,
                    lk,
                    profile,
                )
                store_json(path / "metrics.json", final_metadata(result))
                for name, arrays in [
                    ("statistics", stats),
                    ("curves", curves),
                    ("bootstrap", bootstrap),
                ]:
                    store_npz(path / (name + ".npz"), arrays)
                estimators.append(descriptor)
        if not replay:
            with (out / "analysis_progress.jsonl").open("a") as f:
                f.write(
                    json.dumps(
                        {"id": d["id"], "seconds": time.monotonic() - start, "utc": utc_now()}
                    )
                    + "\n"
                )
    store_json(pop / "estimators.json", estimators)
    aggregate, paired = summarize(analysis, descriptors, data, n)
    store_json(analysis / "aggregate.json", aggregate)
    store_json(analysis / "paired.json", paired)
    if not profile:
        aggregate, paired, curves = family_summaries(pop, n, data, lenses[0.01], kernels[150])
        store_json(pop / "aggregate.json", final_metadata(aggregate))
        store_json(pop / "paired.json", final_metadata(paired))
        store_npz(pop / "aggregate_curves.npz", curves)
    return len(estimators)


def preflight(config, root, tests):
    root = Path(root)
    c = load_plan(config)
    verify_locks(root, c)
    profile = root / "artifacts" / (c["campaign_id"] + "-profile-v3")
    m = verify_artifacts(profile)
    if (
        m.get("kind") != "phase08_final_run"
        or m.get("phase") != "08"
        or not m.get("profile_only")
        or m.get("labels_used") != ["validation"]
        or read(profile / "config.json") != c
    ):
        raise RedshiftLabError("Same-plan verified validation profile required")
    ctx = runtime_context(root)
    if m["runtime"]["source_tree_sha256"] != ctx["source_tree_sha256"]:
        raise RedshiftLabError("Source changed since validation profile")
    evidence = read(Path(tests))
    if (
        evidence.get("status") != "passed"
        or evidence.get("source_tree_sha256") != ctx["source_tree_sha256"]
    ):
        raise RedshiftLabError("Passed tests on exact prospective source required")
    gate = read(profile / "resource_gate.json")
    if gate["status"] != "passed":
        raise RedshiftLabError("Profile resource gate failed")
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode="w:gz") as tar:
        for p in sorted((root / "src").rglob("*.py")):
            tar.add(p, arcname=str(p.relative_to(root)))
    return create_bundle(
        root,
        c["campaign_id"] + "-preflight",
        {
            "plan.json": json_bytes(c),
            "protocol.md": (root / "research/phase08_protocol.md").read_bytes(),
            "source.tar.gz": archive.getvalue(),
            "tests.json": json_bytes(evidence),
            "profile_manifest.json": (profile / "manifest.json").read_bytes(),
            "resource_gate.json": json_bytes(gate),
        },
        {
            "kind": "phase08_preflight",
            "status": "frozen",
            "phase": "08",
            "campaign_id": c["campaign_id"],
            "source_tree_sha256": ctx["source_tree_sha256"],
            "runtime": ctx,
            "final_test_state": "closed",
        },
    )


def verify_preflight(root, c):
    path = root / "data/raw" / (c["campaign_id"] + "-preflight")
    m = verify_bundle(path)
    if (
        m.get("kind") != "phase08_preflight"
        or m.get("phase") != "08"
        or m.get("status") != "frozen"
        or m.get("campaign_id") != c["campaign_id"]
        or (path / "plan.json").read_bytes() != json_bytes(c)
        or (path / "protocol.md").read_bytes()
        != (root / "research/phase08_protocol.md").read_bytes()
        or m["source_tree_sha256"] != runtime_context(root)["source_tree_sha256"]
    ):
        raise RedshiftLabError("Exact prospective final source/protocol/preflight required")
    return path


def run_final(config, root, *, execute=False, profile=False):
    root = Path(root).resolve()
    c = load_plan(config)
    n = c["numerical_plan"]
    if not execute:
        return {
            "status": "dry_run",
            "phase": "08",
            "profile_only": profile,
            "final_test_state": "closed",
            "training_performed": False,
            "plan": c,
        }
    verify_locks(root, c)
    checked = None if profile else verify_preflight(root, c)
    out = root / "artifacts" / (c["campaign_id"] + ("-profile-v3" if profile else ""))
    out.mkdir(exist_ok=False, parents=True)
    write_json(out / "config.json", c)
    budget = Budget(root, out, c["resources"])
    access = FinalAccess(root, c, profile=profile)
    old = signal.signal(signal.SIGALRM, budget.check)
    signal.setitimer(signal.ITIMER_REAL, 1, 1)
    try:
        budget.disk()
        opening = None
        if not profile:
            opening = create_bundle(
                root,
                c["campaign_id"] + "-opening",
                {
                    "plan.json": json_bytes(c),
                    "preflight_manifest.json": (checked / "manifest.json").read_bytes(),
                },
                {
                    "kind": "phase08_campaign_opening",
                    "status": "frozen",
                    "phase": "08",
                    "campaign_id": c["campaign_id"],
                    "plan_sha256": digest(json_bytes(c)),
                    "benchmark_manifest_sha256": n["benchmark_manifest_sha256"],
                    "source_tree_sha256": runtime_context(root)["source_tree_sha256"],
                    "authorization": (
                        "Researcher approved Phase07 and requested locked Phase08 final evaluation"
                    ),
                    "final_test_state": "registered before covariate access",
                },
            )
        with access, threadpool_limits(limits=1), no_scientific_fit():
            scope = contextlib.nullcontext() if profile else access.covariates(opening)
            with scope:
                data = data_input(root, c, access)
                descriptors = []
                pred = out / "predictions"
                pred.mkdir()
                write_json(
                    pred / "context.json", {"cohorts": list(data["groups"]), "role": data["role"]}
                )
                save_npz(pred / "context.npz", context_arrays(data))
                edges = np.linspace(*n["support"], 151)
                for d in registry(root, c, profile):
                    budget.cell_start = time.monotonic()
                    start = time.monotonic()
                    p = predict(root, d, data, edges)
                    save_npz(pred / (d["id"] + ".npz"), p)
                    descriptors.append(d)
                    for cd, cp in calibrations(root, c, d, p, data):
                        save_npz(pred / (cd["id"] + ".npz"), cp)
                        descriptors.append(cd)
                    with (pred / "progress.jsonl").open("a") as f:
                        f.write(
                            json.dumps(
                                {
                                    "id": d["id"],
                                    "seconds": time.monotonic() - start,
                                    "utc": utc_now(),
                                }
                            )
                            + "\n"
                        )
                write_json(pred / "registry.json", descriptors)
                seal(
                    pred,
                    root,
                    "phase08_predictions",
                    {
                        "phase": "08",
                        "profile_only": profile,
                        "role": data["role"],
                        "labels_state": "closed" if not profile else "validation_development",
                        "campaign_id": c["campaign_id"],
                        "plan_sha256": digest(json_bytes(c)),
                        "rows": len(data["ids"]),
                        "models": 10 if profile else 57,
                        "records": len(descriptors),
                    },
                )
                freeze = None
                if not profile:
                    freeze = create_bundle(
                        root,
                        c["campaign_id"] + "-prediction-freeze",
                        {
                            "prediction_manifest.json": (pred / "manifest.json").read_bytes(),
                            "plan.json": json_bytes(c),
                        },
                        {
                            "kind": "phase08_prediction_freeze",
                            "status": "frozen",
                            "phase": "08",
                            "campaign_id": c["campaign_id"],
                            "plan_sha256": digest(json_bytes(c)),
                            "prediction_manifest_sha256": file_hash(pred / "manifest.json"),
                            "final_test_state": "all primary predictions sealed before labels",
                        },
                    )
                with contextlib.nullcontext() if profile else access.labels(freeze, pred):
                    labels = access.load_y().to_pydict()
                    if labels["target_id"] != data["all_ids"].tolist():
                        raise RedshiftLabError("Final outcome IDs differ")
                    data["y"] = np.asarray(labels["z_spec"], float)[data["ix"]]
                save_npz(out / "observations.npz", {"target_id": data["ids"], "z_spec": data["y"]})
                write_json(
                    out / "exposure.json",
                    {
                        "utc": utc_now(),
                        "role": data["role"],
                        "test_state": "closed"
                        if profile
                        else "opened once in registered locked campaign",
                        "prediction_manifest_sha256": file_hash(pred / "manifest.json"),
                        "first_value_accesses": access.events,
                    },
                )
            start_analysis = time.monotonic()
            count = analyze(root, out, c, data, descriptors, profile=profile)
            analysis_seconds = time.monotonic() - start_analysis
        write_json(out / "access_audit.json", access.events)
        elapsed = time.monotonic() - budget.start
        if profile:
            rows = data["expected_final_rows"]
            projection = elapsed * 6.2 * (rows / len(data["ids"])) * 1.25
            # Saved object arrays grow with N; fixed 200-replicate/cohort outputs do not.
            # 36 masses, 57 point+ID vectors, 30 native q, nine raw q, 15 intervals,
            # and 512 context bytes/row (well above the actual numeric/string layout).
            row_bytes = rows * (36 * 150 * 8 + 57 * 16 + 30 * 7 * 8 + 9 * 7 * 8 + 15 * 57 + 512)
            fixed_bytes = (
                6.2
                * 1.5
                * sum(p.stat().st_size for p in (out / "analysis").rglob("*") if p.is_file())
            )
            retained_bytes = sum(
                p.stat().st_size
                for top in ["artifacts", "data/raw"]
                for folder in (root / top).glob("phase08*")
                for p in folder.rglob("*")
                if p.is_file()
            )
            # Includes old failed profiles, a 25 MB report/manifest allowance and ZIP overhead.
            predicted_bytes = row_bytes + fixed_bytes + retained_bytes + 25_000_000
            projected_rss = runtime_context(root)["process_peak_rss_bytes"] + 16 * rows * 600 * 8
            gate = {
                "status": "passed"
                if projection < c["resources"]["max_run_seconds"]
                and predicted_bytes < c["resources"]["max_artifact_bytes"]
                and projected_rss < c["resources"]["max_process_rss_bytes"]
                else "failed",
                "projected_seconds": projection,
                "projected_artifact_bytes": predicted_bytes,
                "uncompressed_row_array_bytes": row_bytes,
                "projected_fixed_analysis_bytes": fixed_bytes,
                "retained_phase08_bytes": retained_bytes,
                "projected_rss_bytes": projected_rss,
                "profile_rows": len(data["ids"]),
                "projection": (
                    "Runtime: 6.2 cells x row ratio x1.25. Storage: exact row-array counts, "
                    "6.2x1.5 fixed-cohort outputs, retained profiles and 25MB report allowance. "
                    "RSS: measured profile plus16 full 600-bin arrays. "
                    "Hard runtime/disk/RSS caps remain."
                ),
            }
            write_json(out / "resource_gate.json", gate)
        write_json(
            out / "scope.json",
            {
                "implemented": "frozen random-control and moderate comparisons only",
                "deferred": [
                    "severe fitted models",
                    "support-gap fitted models",
                    "natural South-to-North transfer",
                    "tomography",
                    "relative geometric errors",
                    "cosmological parameter inference",
                ],
                "final_test_state": "closed"
                if profile
                else "exposed in locked campaign; no tuning allowed",
                "rows": len(data["ids"]),
                "blocks": len(np.unique(data["sky"])),
                "scientific_scope": (
                    "sampled quality-selected labeled BGS/LRG population; no survey "
                    "prevalence inference"
                ),
            },
        )
        from redshiftlab.evaluation.final_report import render_report

        render_report(out)
        m = seal(
            out,
            root,
            "phase08_final_run",
            {
                "phase": "08",
                "profile_only": profile,
                "role": data["role"],
                "campaign_id": c["campaign_id"],
                "final_test_state": "closed" if profile else "opened in locked campaign",
                "labels_used": ["validation" if profile else "test"],
                "training_performed": False,
                "calibration_performed": False,
                "comparison_freeze_manifest_sha256": n["comparison_freeze_manifest_sha256"],
                "rows": len(data["ids"]),
                "records": len(descriptors),
                "population_estimators": count,
                "elapsed_seconds": time.monotonic() - budget.start,
                "analysis_seconds": analysis_seconds,
                "resources": budget.disk(),
            },
        )
        return {
            "status": "success",
            "bundle": str(out),
            "profile_only": profile,
            "records": len(descriptors),
            "population_estimators": count,
            "elapsed_seconds": m["elapsed_seconds"],
            "peak_rss_bytes": m["runtime"]["process_peak_rss_bytes"],
            "final_test_state": m["final_test_state"],
        }
    except BaseException as exc:
        write_json(
            out / "failure.json",
            {"utc": utc_now(), "type": type(exc).__name__, "message": str(exc)},
        )
        write_json(out / "failure_access_audit.json", access.events)
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def replay_final(bundle, root):
    bundle, root = Path(bundle), Path(root)
    m = verify_artifacts(bundle)
    if m.get("kind") != "phase08_final_run" or m.get("phase") != "08":
        raise RedshiftLabError("Phase08 final run required")
    c = load_plan(bundle / "config.json")
    verify_locks(root, c)
    ctx = runtime_context(root)
    for k in ["master_sha256", "dependency_lock_sha256", "source_tree_sha256"]:
        if ctx[k] != m["runtime"][k]:
            raise RedshiftLabError("Final replay context changed: " + k)
    pred = bundle / "predictions"
    verify_artifacts(pred)
    data = cached_data(pred, m["role"])
    with np.load(bundle / "observations.npz", allow_pickle=False) as f:
        np.testing.assert_array_equal(f["target_id"], data["ids"])
        data["y"] = f["z_spec"]
    descriptors = read(pred / "registry.json")
    count = 0
    with threadpool_limits(limits=1), no_scientific_fit():
        edges = np.linspace(*c["numerical_plan"]["support"], 151)
        for d in descriptors:
            if d["calibration_variant"] != "uncalibrated":
                continue
            p = predict(root, d, data, edges)
            same_npz(pred / (d["id"] + ".npz"), p)
            count += 1
            for cd, cp in calibrations(root, c, d, p, data):
                same_npz(pred / (cd["id"] + ".npz"), cp)
        estimators = analyze(
            root, bundle, c, data, descriptors, profile=m["profile_only"], replay=True
        )
    return {
        "status": "verified",
        "phase": "08",
        "models_replayed": count,
        "records_replayed": len(descriptors),
        "population_estimators_replayed": estimators,
        "exact_source_snapshot": True,
        "additional_test_value_reads": 0,
        "training_performed": False,
        "profile_only": m["profile_only"],
    }
