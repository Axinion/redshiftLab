"""Offline numerical replay of sealed Phase06 artifacts, without model refitting."""

import json
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from threadpoolctl import threadpool_limits

from redshiftlab.calibration.access import Phase06Access, calibration_labels
from redshiftlab.calibration.fit import group_assessment, predictor, selection
from redshiftlab.calibration.intervals import (
    ENDPOINTS,
    IntervalCalibrator,
    interval_metrics,
    repaired_quantiles,
)
from redshiftlab.calibration.ratios import DomainRatio, domain_metrics, weight_summary
from redshiftlab.calibration.workflow import inputs, load_plan, score_config, support_diagnostics
from redshiftlab.errors import RedshiftLabError
from redshiftlab.evaluation.baselines import quantile_metrics
from redshiftlab.evaluation.density import block_mean_interval, density_diagnostics
from redshiftlab.features.preprocess import PhotometryPreprocessor
from redshiftlab.models.baselines import Baseline
from redshiftlab.models.density import MixtureDensity
from redshiftlab.models.experiment import validation_index
from redshiftlab.models.probabilistic import evaluate_density, validation_groups, verify_artifacts
from redshiftlab.provenance import digest, json_bytes, runtime_context, verify_bundle
from redshiftlab.splits.bundle import file_hash, load_covariates, load_labels


def read(path):
    return json.loads(path.read_text())


def same(actual, expected):
    if actual != expected:
        raise RedshiftLabError("Phase06 replay metadata/metric mismatch")


def arrays(path, expected):
    with np.load(path, allow_pickle=False) as saved:
        same(set(saved.files), set(expected))
        for key, value in expected.items():
            np.testing.assert_array_equal(saved[key], value, err_msg=f"{path}:{key}")


def context_check(m, root):
    context = runtime_context(root)
    for key in ("master_sha256", "dependency_lock_sha256"):
        same(m["runtime"][key], context[key])
    return {
        "recorded_source_tree_sha256": m["runtime"]["source_tree_sha256"],
        "current_source_tree_sha256": context["source_tree_sha256"],
        "exact_source_snapshot": m["runtime"]["source_tree_sha256"]
        == context["source_tree_sha256"],
    }


def reproduce_predictors(bundle, root):
    bundle, root = Path(bundle), Path(root)
    m = verify_artifacts(bundle)
    same(m["kind"], "phase06_predictor_run")
    context = context_check(m, root)
    c = load_plan(bundle / "config.json")
    for key in ("baseline", "density_reference"):
        verify_artifacts(root / c[key], c[key + "_manifest_sha256"])
    freeze = root / "data/raw" / (c["predictor_run_id"] + "-freeze")
    fm = verify_bundle(freeze)
    same(fm["predictor_manifest_sha256"], file_hash(bundle / "manifest.json"))
    access = Phase06Access("predictors")
    with access, threadpool_limits(limits=1):
        data = inputs(root, c)
        train, val, adapt = (data[k] for k in ("train", "validation", "adaptation"))
        records = read(bundle / "candidates.json")
        chosen = read(bundle / "selected_weights.json")
        profile = m["profile_only"]
        count = 0
        for chosen_record in chosen:
            feature, seed = chosen_record["feature_set"], chosen_record["seed"]
            cell = bundle / f"{feature}_{seed}"
            ix = np.flatnonzero(data["selections"][seed])
            vi = validation_index(len(val["ids"]), profile)
            ai = np.arange(len(adapt["ids"]))
            if profile:
                ix = ix[np.linspace(0, len(ix) - 1, min(1000, len(ix)), dtype=int)]
                ai = np.concatenate(
                    [np.flatnonzero(adapt["groups"] == g)[:100] for g in np.unique(adapt["groups"])]
                )
            ids = train["ids"][ix].tolist()
            measure = {k: v[ix] for k, v in train["measurements"].items()}
            pre = PhotometryPreprocessor(feature).fit(measure, fit_ids=ids, role="train")
            same(pre.state, PhotometryPreprocessor.load(cell / "preprocessor.json").state)
            x = pre.transform(measure, role="train")
            xv = pre.transform(
                {k: v[vi] for k, v in val["measurements"].items()}, role="validation"
            )
            ratio = DomainRatio.load(cell / "ratio")
            xa = pre.transform(
                {k: v[ai] for k, v in adapt["measurements"].items()}, role="adaptation"
            )
            with np.load(cell / "ratio_outputs.npz", allow_pickle=False) as saved:
                weights = saved["source_ratio"]
                np.testing.assert_array_equal(saved["source_ids"], ids)
                np.testing.assert_array_equal(saved["target_ids"], adapt["ids"][ai])
                np.testing.assert_array_equal(ratio.replay_source(x, saved["source_fold"]), weights)
                np.testing.assert_array_equal(ratio.predict(xv), saved["validation_ratio"])
                for key, groups, folds in (
                    ("source", train["groups"][ix], saved["source_fold"]),
                    ("target", adapt["groups"][ai], saved["target_fold"]),
                ):
                    np.testing.assert_array_equal(
                        [ratio.state[key + "_group_map"][str(g)] for g in groups], folds
                    )
                all_x = np.concatenate([x, xa])
                all_ids = np.r_[train["ids"][ix], adapt["ids"][ai]]
                all_folds = np.r_[saved["source_fold"], saved["target_fold"]]
                labels = np.r_[np.zeros(len(x), int), np.ones(len(xa), int)]
                np.testing.assert_array_equal(labels, saved["domain_labels"])
                for fold in ratio.state["folds"]:
                    h = fold["holdout_fold"]
                    held = all_folds == h
                    for key, f in (
                        ("held", h),
                        ("fit", (h + 2) % 3),
                        ("domain_calibration", (h + 1) % 3),
                    ):
                        same(
                            fold[key + "_ids_sha256"],
                            digest(json_bytes(sorted(all_ids[all_folds == f].tolist()))),
                        )
                    raw = ratio._raw(all_x[held], h)
                    coef = ratio.arrays[f"platt_{h}"]
                    calibrated = coef[0] * raw + coef[1]
                    np.testing.assert_array_equal(raw, saved["raw_oof_logit"][held])
                    np.testing.assert_array_equal(calibrated, saved["calibrated_oof_logit"][held])
                    same(domain_metrics(labels[held], raw), fold["raw_holdout"])
                    same(domain_metrics(labels[held], calibrated), fold["calibrated_holdout"])
            candidates = [r for r in records if r["feature_set"] == feature and r["seed"] == seed]
            best = min(
                (r for r in candidates if r["variant"] != "none"),
                key=lambda r: r["metrics"]["mean_crps"],
            )
            same(best, chosen_record)
            evaluated = {}
            for record in candidates:
                variant = record["variant"]
                model = MixtureDensity.load(bundle / record["model_path"])
                same(model.metadata["fit_ids_sha256"], pre.state["fit_ids_sha256"])
                arrays(cell / variant / "checkpoint_best.npz", model.arrays)
                if variant != "none":
                    normalized, diagnostics = weight_summary(
                        weights, None if variant == "raw" else int(variant[3:])
                    )
                    same(diagnostics, record["weight_diagnostics"])
                    arrays(
                        cell / variant / "training_weights.npz",
                        {"target_id": np.asarray(ids, np.int64), "normalized": normalized},
                    )
                metrics, evaluated[variant] = evaluate_density(
                    model, xv, val["y"][vi], score_config(c)
                )
                same(metrics, record["metrics"])
                count += 1
            for name, variant in (("unweighted", "none"), ("selected_weighted", best["variant"])):
                arrays(
                    cell / (name + "_validation.npz"),
                    {"target_id": val["ids"][vi], **evaluated[variant]},
                )
            delta = evaluated[best["variant"]]["crps"] - evaluated["none"]["crps"]
            same(
                read(cell / "paired_mitigation.json"),
                {
                    "mean_crps_weighted_minus_unweighted": float(delta.mean()),
                    "block_interval": block_mean_interval(
                        delta,
                        val["groups"][vi],
                        seed=c["bootstrap_seed"],
                        replicates=c["bootstrap_replicates"],
                    ),
                },
            )
            with np.load(
                root / c["density_reference"] / f"{feature}_{seed}/P1_validation.npz",
                allow_pickle=False,
            ) as saved:
                ref, _ = density_diagnostics(
                    val["y"][vi], saved["masses"][vi], saved["edges"], c["b3"]["quantiles"]
                )
            same(ref, read(cell / "random_density_reference.json"))
            if feature == "F1":
                b3 = Baseline.load(cell / "B3_moderate")
                raw = b3.predict_quantiles(xv, repair=False)
                arrays(
                    cell / "B3_validation.npz", {"target_id": val["ids"][vi], "raw_quantiles": raw}
                )
                record = next(r for r in read(bundle / "b3_records.json") if r["seed"] == seed)
                same(quantile_metrics(val["y"][vi], raw, c["b3"]["quantiles"]), record["metrics"])
        same(support_diagnostics(root, c), read(bundle / "support_diagnostics.json"))
        same(read(freeze / "comparison_registry.json")["actual_P1_weighted_selection"], chosen)
    return {
        "status": "verified",
        "kind": m["kind"],
        "P1_states_replayed": count,
        "profile_only": m["profile_only"],
        "test_state": "closed",
        **context,
    }


def reproduce_calibration(bundle, root):
    bundle, root = Path(bundle), Path(root)
    m = verify_artifacts(bundle)
    same(m["kind"], "phase06_calibration_run")
    context = context_check(m, root)
    c = load_plan(bundle / "config.json")
    stage = root / m["predictor_run"]
    verify_artifacts(stage, m["predictor_manifest_sha256"])
    freeze = root / m["predictor_freeze"]
    threshold = root / m["threshold_freeze"]
    for path, key in (
        (freeze, "predictor_freeze_manifest_sha256"),
        (threshold, "threshold_freeze_manifest_sha256"),
    ):
        verify_bundle(path)
        same(file_hash(path / "manifest.json"), m[key])
    final = root / "data/raw" / (c["calibration_run_id"] + "-comparison")
    same(verify_bundle(final)["calibration_manifest_sha256"], file_hash(bundle / "manifest.json"))
    states = {}
    access = Phase06Access("calibration")
    with access, threadpool_limits(limits=1):
        benchmark = root / c["benchmark"]
        cov = load_covariates(benchmark, "calibration").to_pydict()
        ids = cov.pop("target_id")
        measure = {k: np.asarray(v, float) for k, v in cov.items()}
        design = pq.read_table(benchmark / "design/calibration.parquet").to_pydict()
        same(design["target_id"], ids)
        groups = np.asarray(design["magnitude_group"])
        with access.calibration_fit(freeze, stage):
            labels = calibration_labels(benchmark).to_pydict()
        same(labels["target_id"], ids)
        y = np.asarray(labels["z_spec"], float)
        for record in read(bundle / "calibration_fit_records.json"):
            seed, condition, method = (record[k] for k in ("seed", "condition", "method"))
            keep = selection(benchmark, "calibration", seed, condition, ids)
            pre, model = predictor(root, c, condition, seed, method)
            x = pre.transform({k: v[keep] for k, v in measure.items()}, role="calibration")
            pred = (
                model.predict_point(x)
                if method == "B2"
                else model.predict_quantiles(x, repair=False)
            )
            cal = IntervalCalibrator(
                "absolute" if method == "B2" else "cqr",
                grouped=record["variant"] == "group",
                minimum_group=c["minimum_group_calibration"],
            )
            cal.fit(
                y[keep],
                pred,
                fit_ids=np.asarray(ids, np.int64)[keep].tolist(),
                role="calibration",
                groups=groups[keep],
            )
            same(cal.state, IntervalCalibrator.load(bundle / record["calibrator_path"]).state)
            states[record["calibrator_path"]] = cal.state
            path = bundle / f"F1_{seed}/{condition}_calibration_predictions.npz"
            with np.load(path, allow_pickle=False) as saved:
                np.testing.assert_array_equal(saved["target_id"], np.asarray(ids, np.int64)[keep])
                np.testing.assert_array_equal(
                    saved["B2_point" if method == "B2" else "raw_B3_quantiles"], pred
                )
        same(states, read(threshold / "calibrator_states.json"))
        same(states, read(final / "calibrator_states.json"))
        with access.assessment(threshold):
            cov = load_covariates(benchmark, "validation").to_pydict()
            vid = cov.pop("target_id")
            labels = load_labels(benchmark, "validation").to_pydict()
        same(labels["target_id"], vid)
        y = np.asarray(labels["z_spec"], float)
        phot = {k: np.asarray(v, float) for k, v in cov.items()}
        vd = pq.read_table(benchmark / "design/validation.parquet").to_pydict()
        same(vd["target_id"], vid)
        ledger = pq.read_table(
            benchmark / "identities.parquet", columns=["target_id", "sky_group"]
        ).to_pydict()
        gm = dict(zip(ledger["target_id"], ledger["sky_group"], strict=True))
        sky = np.asarray([gm[i] for i in vid])
        groups = validation_groups(
            root, c, {"validation": {"ids": np.asarray(vid, np.int64)}}, np.arange(len(vid))
        )
        observations = {}
        for record in read(bundle / "validation_records.json"):
            seed, condition, variant = (record[k] for k in ("seed", "condition", "variant"))
            pre, model = predictor(root, c, condition, seed, record["method"])
            xv = pre.transform(phot, role="validation")
            pred = (
                model.predict_point(xv)
                if record["method"] == "B2"
                else model.predict_quantiles(xv, repair=False)
            )
            if variant == "raw":
                q = repaired_quantiles(pred)
                bounds = np.stack([q[:, [a, b]] for a, b in ENDPOINTS.values()], axis=1)
                fallback = np.zeros(len(y), bool)
            else:
                suffix = "B2_absolute" if variant == "B2_absolute" else "B3_" + variant
                cal = IntervalCalibrator.load(bundle / f"F1_{seed}/{condition}_{suffix}.json")
                bounds, fallback = cal.predict(pred, groups=np.asarray(vd["magnitude_group"]))
            metrics, obs = interval_metrics(y, bounds)
            observations[seed, condition, variant] = obs
            same(metrics, record["metrics"])
            same(int(fallback.sum()), record["global_fallback_rows"])
            name = bundle / f"F1_{seed}/{condition}_{variant}_validation"
            arrays(
                name.with_suffix(".npz"),
                {
                    "target_id": np.asarray(vid, np.int64),
                    "intervals": bounds,
                    "global_fallback": fallback,
                    **obs,
                },
            )
            same(
                group_assessment(y, bounds, sky, groups, c), read(Path(str(name) + "_groups.json"))
            )
        for record in read(bundle / "paired_calibration.json"):
            seed, condition, variant = (record[k] for k in ("seed", "condition", "variant"))
            key = f"{record['endpoint']}_{record['coverage_percent']}"
            delta = observations[seed, condition, variant][key].astype(float) - observations[
                seed, condition, "raw"
            ][key].astype(float)
            finite = bool(np.all(np.isfinite(delta)))
            same(record["mean_difference_from_raw"], float(delta.mean()) if finite else None)
            same(
                record["block_interval"],
                block_mean_interval(
                    delta, sky, seed=c["bootstrap_seed"], replicates=c["bootstrap_replicates"]
                )
                if finite
                else {"status": "unbounded_difference", "interval": None},
            )
    return {
        "status": "verified",
        "kind": m["kind"],
        "calibrators_replayed": len(states),
        "validation_records_replayed": len(read(bundle / "validation_records.json")),
        "test_state": "closed",
        **context,
    }
