"""Phase06 Stage B: purpose-scoped threshold fitting after immutable predictor freeze."""

import json
import signal
import time
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from threadpoolctl import threadpool_limits

from redshiftlab.calibration.access import Phase06Access, calibration_labels
from redshiftlab.calibration.intervals import (
    ENDPOINTS,
    LEVELS,
    IntervalCalibrator,
    interval_metrics,
    repaired_quantiles,
)
from redshiftlab.calibration.workflow import load_plan, seal
from redshiftlab.errors import RedshiftLabError
from redshiftlab.evaluation.density import block_mean_interval
from redshiftlab.features.preprocess import PhotometryPreprocessor
from redshiftlab.models.baselines import Baseline
from redshiftlab.models.experiment import Budget, write_json
from redshiftlab.models.probabilistic import validation_groups, verify_artifacts
from redshiftlab.provenance import create_bundle, json_bytes, utc_now, verify_bundle
from redshiftlab.splits.bundle import file_hash, load_covariates, load_labels


def predictor(root, c, condition, seed, method):
    base = (
        (root / c["baseline"] / f"F1_{seed}")
        if condition == "random_control"
        else (root / "artifacts" / c["predictor_run_id"] / f"F1_{seed}")
    )
    pre = PhotometryPreprocessor.load(base / "preprocessor.json")
    path = base / (method if condition == "random_control" else "B3_moderate")
    return pre, Baseline.load(path)


def selection(bundle, role, seed, condition, expected_ids):
    table = pq.read_table(bundle / f"selections/{role}_moderate_{seed}.parquet").to_pydict()
    if table["target_id"] != list(expected_ids):
        raise RedshiftLabError("Calibration selection IDs misaligned")
    return np.asarray(
        table["matched_control" if condition == "random_control" else "selected"], bool
    )


def group_assessment(y, intervals, sky, groups, c):
    records = []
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
            metrics, arrays = interval_metrics(y[keep], intervals[keep])
            record["metrics"] = metrics
            record["uncertainty"] = {}
            for level in LEVELS:
                covered = arrays[f"covered_{level}"].astype(float)
                width = arrays[f"width_{level}"]
                record["uncertainty"][str(level)] = {
                    "coverage": block_mean_interval(
                        covered,
                        sky[keep],
                        seed=c["bootstrap_seed"],
                        replicates=c["bootstrap_replicates"],
                    ),
                    "width": block_mean_interval(
                        width,
                        sky[keep],
                        seed=c["bootstrap_seed"],
                        replicates=c["bootstrap_replicates"],
                    )
                    if np.all(np.isfinite(width))
                    else {"status": "unbounded_width", "interval": None, "blocks": blocks},
                }
        records.append(record)
    return records


def run_calibration(config, root, *, execute=False):
    c = load_plan(config)
    root = Path(root).resolve()
    if not execute:
        return {
            "status": "dry_run",
            "phase": "06",
            "stage": "calibration",
            "plan": c,
            "requirement": "Predictor freeze before fit; threshold freeze before assessment",
            "test_state": "closed",
        }
    stage = root / "artifacts" / c["predictor_run_id"]
    sm = verify_artifacts(stage)
    if sm.get("kind") != "phase06_predictor_run" or sm.get("profile_only"):
        raise RedshiftLabError("Complete non-profile predictor stage required")
    if json.loads((stage / "config.json").read_text()) != c:
        raise RedshiftLabError("Plan changed after predictor fitting")
    freeze = root / "data/raw" / f"{c['predictor_run_id']}-freeze"
    verify_bundle(freeze)
    out = root / "artifacts" / c["calibration_run_id"]
    out.mkdir(parents=True, exist_ok=False)
    write_json(out / "config.json", c)
    budget = Budget(root, out, c["resources"])
    access = Phase06Access("calibration")
    previous = signal.signal(signal.SIGALRM, budget.check)
    signal.setitimer(signal.ITIMER_REAL, 1, 1)
    try:
        budget.disk()
        with access, threadpool_limits(limits=1):
            bundle = root / c["benchmark"]
            cov = load_covariates(bundle, "calibration").to_pydict()
            ids = cov.pop("target_id")
            measure = {k: np.asarray(v, float) for k, v in cov.items()}
            design = pq.read_table(bundle / "design/calibration.parquet").to_pydict()
            if design["target_id"] != ids:
                raise RedshiftLabError("Calibration design identity mismatch")
            group = np.asarray(design["magnitude_group"])
            with access.calibration_fit(freeze, stage):
                labels = calibration_labels(bundle).to_pydict()
            if labels["target_id"] != ids:
                raise RedshiftLabError("Calibration label identity mismatch")
            y = np.asarray(labels["z_spec"], float)
            fit_records = []
            calibrator_states = {}
            for seed in c["seeds"]:
                budget.cell_start = time.monotonic()
                folder = out / f"F1_{seed}"
                folder.mkdir()
                for condition in ("random_control", "moderate"):
                    keep = selection(bundle, "calibration", seed, condition, ids)
                    fit_ids = np.asarray(ids, dtype=np.int64)[keep].tolist()
                    pre, b3 = predictor(root, c, condition, seed, "B3")
                    x = pre.transform({k: v[keep] for k, v in measure.items()}, role="calibration")
                    raw = b3.predict_quantiles(x, repair=False)
                    for variant, grouped in (("global", False), ("group", True)):
                        cal = IntervalCalibrator(
                            "cqr", grouped=grouped, minimum_group=c["minimum_group_calibration"]
                        )
                        cal.fit(
                            y[keep], raw, fit_ids=fit_ids, role="calibration", groups=group[keep]
                        )
                        path = folder / f"{condition}_B3_{variant}.json"
                        cal.save(path)
                        calibrator_states[str(path.relative_to(out))] = cal.state
                        fit_records.append(
                            {
                                "seed": seed,
                                "condition": condition,
                                "method": "B3",
                                "variant": variant,
                                "calibrator_path": str(path.relative_to(out)),
                                "fit_rows": len(fit_ids),
                                "fit_ids_sha256": cal.state["fit_ids_sha256"],
                            }
                        )
                    predictions = {
                        "target_id": np.asarray(fit_ids, dtype=np.int64),
                        "raw_B3_quantiles": raw,
                    }
                    if condition == "random_control":
                        pp, b2 = predictor(root, c, condition, seed, "B2")
                        if pp.state != pre.state:
                            raise RedshiftLabError("Random-control predictor preprocessing differs")
                        point = b2.predict_point(x)
                        cal = IntervalCalibrator("absolute").fit(
                            y[keep], point, fit_ids=fit_ids, role="calibration"
                        )
                        path = folder / "random_control_B2_absolute.json"
                        cal.save(path)
                        calibrator_states[str(path.relative_to(out))] = cal.state
                        fit_records.append(
                            {
                                "seed": seed,
                                "condition": condition,
                                "method": "B2",
                                "variant": "absolute",
                                "calibrator_path": str(path.relative_to(out)),
                                "fit_rows": len(fit_ids),
                                "fit_ids_sha256": cal.state["fit_ids_sha256"],
                            }
                        )
                        predictions["B2_point"] = point
                    path = folder / f"{condition}_calibration_predictions.npz"
                    np.savez_compressed(path, **predictions)
                    path.chmod(0o600)
            write_json(out / "calibration_fit_records.json", fit_records)
            threshold_freeze = create_bundle(
                root,
                c["calibration_run_id"] + "-thresholds",
                {
                    "calibrator_states.json": json_bytes(calibrator_states),
                    "config.json": json_bytes(c),
                    "fit_records.json": json_bytes(fit_records),
                    "predictor_freeze_manifest.json": (freeze / "manifest.json").read_bytes(),
                },
                {
                    "kind": "phase06_threshold_freeze",
                    "status": "frozen",
                    "predictor_manifest_sha256": file_hash(stage / "manifest.json"),
                    "calibrator_count": len(calibrator_states),
                    "final_test_state": "closed",
                },
            )
            with access.assessment(threshold_freeze):
                val = load_covariates(bundle, "validation").to_pydict()
                vid = val.pop("target_id")
                vl = load_labels(bundle, "validation").to_pydict()
            if vl["target_id"] != vid:
                raise RedshiftLabError("Validation identity mismatch")
            truth = np.asarray(vl["z_spec"], float)
            phot = {k: np.asarray(v, float) for k, v in val.items()}
            vd = pq.read_table(bundle / "design/validation.parquet").to_pydict()
            if vd["target_id"] != vid:
                raise RedshiftLabError("Validation group identity mismatch")
            vg = np.asarray(vd["magnitude_group"])
            ledger = pq.read_table(
                bundle / "identities.parquet", columns=["target_id", "sky_group"]
            ).to_pydict()
            gm = dict(zip(ledger["target_id"], ledger["sky_group"], strict=True))
            sky = np.asarray([gm[i] for i in vid])
            groups = validation_groups(
                root, c, {"validation": {"ids": np.asarray(vid, np.int64)}}, np.arange(len(vid))
            )
            records = []
            pair_records = []
            for seed in c["seeds"]:
                budget.cell_start = time.monotonic()
                folder = out / f"F1_{seed}"
                for condition in ("random_control", "moderate"):
                    pre, model = predictor(root, c, condition, seed, "B3")
                    xv = pre.transform(phot, role="validation")
                    raw = model.predict_quantiles(xv, repair=False)
                    q = repaired_quantiles(raw)
                    raw_intervals = np.stack([q[:, [a, b]] for a, b in ENDPOINTS.values()], axis=1)
                    intervals = {"raw": (raw_intervals, np.zeros(len(truth), bool))}
                    for variant in ("global", "group"):
                        cal = IntervalCalibrator.load(folder / f"{condition}_B3_{variant}.json")
                        intervals[variant] = cal.predict(raw, groups=vg)
                    if condition == "random_control":
                        _, b2 = predictor(root, c, condition, seed, "B2")
                        cal = IntervalCalibrator.load(folder / "random_control_B2_absolute.json")
                        intervals["B2_absolute"] = cal.predict(b2.predict_point(xv))
                    arrays_by_variant = {}
                    for variant, (bounds, fallback) in intervals.items():
                        metrics, arrays = interval_metrics(truth, bounds)
                        arrays_by_variant[variant] = arrays
                        name = f"{condition}_{variant}_validation"
                        np.savez_compressed(
                            folder / f"{name}.npz",
                            target_id=np.asarray(vid, np.int64),
                            intervals=bounds,
                            global_fallback=fallback,
                            **arrays,
                        )
                        write_json(
                            folder / f"{name}_groups.json",
                            group_assessment(truth, bounds, sky, groups, c),
                        )
                        records.append(
                            {
                                "seed": seed,
                                "condition": condition,
                                "method": "B2" if variant == "B2_absolute" else "B3",
                                "variant": variant,
                                "validation_rows": len(truth),
                                "validation_blocks": len(np.unique(sky)),
                                "metrics": metrics,
                                "global_fallback_rows": int(fallback.sum()),
                            }
                        )
                    for variant in ("global", "group"):
                        for level in LEVELS:
                            for endpoint in ("covered", "width"):
                                values = arrays_by_variant[variant][f"{endpoint}_{level}"].astype(
                                    float
                                ) - arrays_by_variant["raw"][f"{endpoint}_{level}"].astype(float)
                                pair_records.append(
                                    {
                                        "seed": seed,
                                        "condition": condition,
                                        "variant": variant,
                                        "coverage_percent": level,
                                        "endpoint": endpoint,
                                        "mean_difference_from_raw": float(values.mean())
                                        if np.all(np.isfinite(values))
                                        else None,
                                        "block_interval": block_mean_interval(
                                            values,
                                            sky,
                                            seed=c["bootstrap_seed"],
                                            replicates=c["bootstrap_replicates"],
                                        )
                                        if np.all(np.isfinite(values))
                                        else {"status": "unbounded_difference", "interval": None},
                                    }
                                )
                budget.disk()
            write_json(out / "validation_records.json", records)
            write_json(out / "paired_calibration.json", pair_records)
            write_json(out / "access_audit.json", access.events)
        manifest = seal(
            out,
            root,
            "phase06_calibration_run",
            {
                "elapsed_seconds": time.monotonic() - budget.start,
                "resources": budget.disk(),
                "calibration_labels": "opened_for_frozen_threshold_fit",
                "predictor_run": str(stage.relative_to(root)),
                "predictor_manifest_sha256": file_hash(stage / "manifest.json"),
                "predictor_freeze": str(freeze.relative_to(root)),
                "predictor_freeze_manifest_sha256": file_hash(freeze / "manifest.json"),
                "threshold_freeze": str(threshold_freeze.relative_to(root)),
                "threshold_freeze_manifest_sha256": file_hash(threshold_freeze / "manifest.json"),
                "benchmark_manifest_sha256": c["benchmark_manifest_sha256"],
            },
        )
        final_freeze = create_bundle(
            root,
            c["calibration_run_id"] + "-comparison",
            {
                "calibration_manifest.json": (out / "manifest.json").read_bytes(),
                "predictor_manifest.json": (stage / "manifest.json").read_bytes(),
                "comparison_registry.json": (freeze / "comparison_registry.json").read_bytes(),
                "calibrator_states.json": json_bytes(calibrator_states),
                "config.json": json_bytes(c),
            },
            {
                "kind": "phase06_comparison_freeze",
                "status": "frozen",
                "phase": "06",
                "predictor_manifest_sha256": file_hash(stage / "manifest.json"),
                "calibration_manifest_sha256": file_hash(out / "manifest.json"),
                "final_test_state": "closed",
                "phase07_authorized": False,
            },
        )
        return {
            "status": "success",
            "bundle": str(out),
            "final_comparison_freeze": str(final_freeze),
            "calibrators": len(calibrator_states),
            "validation_records": len(records),
            "elapsed_seconds": manifest["elapsed_seconds"],
            "peak_rss_bytes": manifest["runtime"]["process_peak_rss_bytes"],
            "test_state": "closed",
        }
    except BaseException as exc:
        write_json(
            out / "failure.json",
            {"utc": utc_now(), "error_type": type(exc).__name__, "message": str(exc)},
        )
        write_json(out / "failure_access_audit.json", access.events)
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
