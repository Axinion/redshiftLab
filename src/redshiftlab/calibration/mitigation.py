"""Phase06 Stage A: cross-fitted ratios, weighted predictors and pre-label freeze."""

import json
import re
import signal
import time
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from threadpoolctl import threadpool_limits

from redshiftlab.calibration.access import Phase06Access
from redshiftlab.calibration.ratios import DomainRatio, weight_summary
from redshiftlab.calibration.workflow import (
    atomic_checkpoint,
    inputs,
    load_plan,
    score_config,
    seal,
    support_diagnostics,
)
from redshiftlab.errors import RedshiftLabError
from redshiftlab.evaluation.baselines import quantile_metrics
from redshiftlab.evaluation.density import block_mean_interval, density_diagnostics
from redshiftlab.features.preprocess import PhotometryPreprocessor
from redshiftlab.models.baselines import Baseline
from redshiftlab.models.density import MixtureDensity
from redshiftlab.models.experiment import Budget, validation_index, write_json
from redshiftlab.models.probabilistic import evaluate_density, verify_artifacts
from redshiftlab.provenance import create_bundle, json_bytes, utc_now
from redshiftlab.splits.bundle import file_hash


def run_predictors(config, root, *, execute=False, profile=False, run_id=None):
    c = load_plan(config)
    root = Path(root).resolve()
    if run_id is not None:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", run_id):
            raise RedshiftLabError("Invalid run identity")
        c["predictor_run_id"] = run_id
    if not execute:
        return {
            "status": "dry_run",
            "phase": "06",
            "stage": "predictors",
            "plan": c,
            "profile": profile,
            "calibration_labels": "closed",
            "test_state": "closed",
        }
    out = root / "artifacts" / c["predictor_run_id"]
    out.mkdir(parents=True, exist_ok=False)
    write_json(out / "config.json", c)
    budget = Budget(root, out, c["resources"])
    previous = signal.signal(signal.SIGALRM, budget.check)
    signal.setitimer(signal.ITIMER_REAL, 1, 1)
    access = Phase06Access("predictors")
    try:
        budget.disk()
        with access, threadpool_limits(limits=1):
            verify_artifacts(root / c["baseline"], c["baseline_manifest_sha256"])
            verify_artifacts(root / c["density_reference"], c["density_reference_manifest_sha256"])
            data = inputs(root, c)
            records = []
            chosen = []
            b3records = []
            for feature in c["feature_sets"][:1] if profile else c["feature_sets"]:
                for seed in c["seeds"][:1] if profile else c["seeds"]:
                    budget.cell_start = time.monotonic()
                    cell = out / f"{feature}_{seed}"
                    cell.mkdir()
                    train, val, adapt = data["train"], data["validation"], data["adaptation"]
                    ix = np.flatnonzero(data["selections"][seed])
                    vi = validation_index(len(val["ids"]), profile)
                    ai = np.arange(len(adapt["ids"]))
                    if profile:
                        ix = ix[np.linspace(0, len(ix) - 1, min(1000, len(ix)), dtype=int)]
                        ai = np.concatenate(
                            [
                                np.flatnonzero(adapt["groups"] == g)[:100]
                                for g in np.unique(adapt["groups"])
                            ]
                        )
                    ids = train["ids"][ix].tolist()
                    measure = {k: v[ix] for k, v in train["measurements"].items()}
                    pre = PhotometryPreprocessor(feature).fit(measure, fit_ids=ids, role="train")
                    pre.save(cell / "preprocessor.json")
                    x = pre.transform(measure, role="train")
                    xv = pre.transform(
                        {k: v[vi] for k, v in val["measurements"].items()}, role="validation"
                    )
                    xa = pre.transform(
                        {k: v[ai] for k, v in adapt["measurements"].items()}, role="adaptation"
                    )
                    y, yv = train["y"][ix], val["y"][vi]
                    settings = {
                        **c["domain"],
                        "max_iter": min(10, c["domain"]["max_iter"])
                        if profile
                        else c["domain"]["max_iter"],
                    }
                    ratio = DomainRatio(settings, seed)
                    start = time.monotonic()
                    weights = ratio.fit(
                        x,
                        xa,
                        source_ids=ids,
                        target_ids=adapt["ids"][ai].tolist(),
                        source_groups=train["groups"][ix],
                        target_groups=adapt["groups"][ai],
                    )
                    ratio_seconds = time.monotonic() - start
                    ratio.save(cell / "ratio")
                    loaded = DomainRatio.load(cell / "ratio")
                    np.testing.assert_array_equal(
                        loaded.replay_source(x, weights["source_fold"]), weights["source_ratio"]
                    )
                    weights["validation_ratio"] = loaded.predict(xv)
                    np.savez_compressed(cell / "ratio_outputs.npz", **weights)
                    probabilities = pq.read_table(
                        root / c["benchmark"] / f"selections/train_moderate_{seed}.parquet",
                        columns=["target_id", "acceptance_probability"],
                    ).to_pydict()
                    if probabilities["target_id"] != train["ids"].tolist():
                        raise RedshiftLabError("Oracle selection IDs differ")
                    oracle = 1 / np.asarray(probabilities["acceptance_probability"])[ix]
                    oracle /= oracle.mean()
                    rnorm = weights["source_ratio"] / weights["source_ratio"].mean()
                    correlation = (
                        None
                        if np.std(oracle) == 0 or np.std(rnorm) == 0
                        else float(np.corrcoef(oracle, rnorm)[0, 1])
                    )
                    write_json(
                        cell / "ratio_diagnostics.json",
                        {
                            "fit_seconds": ratio_seconds,
                            "folds": ratio.state["folds"],
                            "artificial_selection_component_correlation": correlation,
                            "oracle_scope": "inverse acceptance only; not the cross-sky ratio",
                        },
                    )
                    best = None
                    candidate_arrays = {}
                    variants = ["none", "cap5"] if profile else c["weight_variants"]
                    for variant in variants:
                        folder = cell / variant
                        folder.mkdir()
                        fit_weight = None
                        summary = None
                        if variant != "none":
                            cap = None if variant == "raw" else int(variant[3:])
                            normalized, summary = weight_summary(weights["source_ratio"], cap)
                            fit_weight = (
                                weights["source_ratio"]
                                if cap is None
                                else np.minimum(weights["source_ratio"], cap)
                            )
                            np.savez_compressed(
                                folder / "training_weights.npz",
                                target_id=np.asarray(ids, np.int64),
                                normalized=normalized,
                            )
                        model = MixtureDensity(
                            components=c["p1"]["components"],
                            hidden=c["p1"]["hidden"],
                            support=c["p1"]["support"],
                            scale_bounds=c["p1"]["scale_bounds"],
                            batch_rows=c["p1"]["batch_rows"],
                            seed=seed,
                        )
                        start = time.monotonic()

                        def epoch(event, network, folder=folder, start=start):
                            budget.check()
                            with (folder / "epochs.jsonl").open("a") as f:
                                f.write(
                                    json.dumps(
                                        {**event, "elapsed_seconds": time.monotonic() - start}
                                    )
                                    + "\n"
                                )
                            if event["best_checkpoint"]:
                                atomic_checkpoint(folder / "checkpoint_best.npz", network.arrays)

                        n_epochs = (
                            min(5, c["p1"]["max_epochs"]) if profile else c["p1"]["max_epochs"]
                        )
                        args = {
                            k: c["p1"][k]
                            for k in ("min_delta", "learning_rate", "l2", "gradient_norm")
                        }
                        model.fit(
                            x,
                            y,
                            fit_ids=ids,
                            role="train",
                            validation=(xv, yv),
                            max_epochs=n_epochs,
                            patience=min(n_epochs, c["p1"]["patience"]),
                            sample_weight=fit_weight,
                            on_epoch=epoch,
                            **args,
                        )
                        fit_seconds = time.monotonic() - start
                        model.save(folder / "model")
                        metrics, arrays = evaluate_density(model, xv, yv, score_config(c))
                        record = {
                            "feature_set": feature,
                            "seed": seed,
                            "variant": variant,
                            "model_path": str((folder / "model").relative_to(out)),
                            "train_rows": len(y),
                            "validation_rows": len(yv),
                            "validation_blocks": len(np.unique(val["groups"][vi])),
                            "fit_ids_sha256": pre.state["fit_ids_sha256"],
                            "fit_seconds": fit_seconds,
                            "metrics": metrics,
                            "weight_diagnostics": summary,
                            "best_epoch": model.metadata["best_epoch"],
                            "epochs_completed": model.metadata["epochs_completed"],
                        }
                        records.append(record)
                        candidate_arrays[variant] = arrays
                        with (out / "progress.jsonl").open("a") as f:
                            f.write(json.dumps(record, allow_nan=False) + "\n")
                        if variant != "none" and (
                            best is None or metrics["mean_crps"] < best["metrics"]["mean_crps"]
                        ):
                            best = record
                    chosen.append(best)
                    for name, variant in (
                        ("unweighted", "none"),
                        ("selected_weighted", best["variant"]),
                    ):
                        np.savez_compressed(
                            cell / f"{name}_validation.npz",
                            target_id=val["ids"][vi],
                            **candidate_arrays[variant],
                        )
                    paired = (
                        candidate_arrays[best["variant"]]["crps"] - candidate_arrays["none"]["crps"]
                    )
                    write_json(
                        cell / "paired_mitigation.json",
                        {
                            "mean_crps_weighted_minus_unweighted": float(paired.mean()),
                            "block_interval": block_mean_interval(
                                paired,
                                val["groups"][vi],
                                seed=c["bootstrap_seed"],
                                replicates=c["bootstrap_replicates"],
                            ),
                        },
                    )
                    ref = root / c["density_reference"] / f"{feature}_{seed}" / "P1_validation.npz"
                    with np.load(ref, allow_pickle=False) as saved:
                        np.testing.assert_array_equal(saved["target_id"], val["ids"])
                        refmetrics, _ = density_diagnostics(
                            yv, saved["masses"][vi], saved["edges"], c["b3"]["quantiles"]
                        )
                    write_json(cell / "random_density_reference.json", refmetrics)
                    if feature == "F1":
                        params = {
                            **c["b3"],
                            "max_iter": min(5, c["b3"]["max_iter"])
                            if profile
                            else c["b3"]["max_iter"],
                        }
                        b3 = Baseline("B3", settings=params, seed=seed)
                        start = time.monotonic()
                        b3.fit(x, y, fit_ids=ids, role="train")
                        b3.save(cell / "B3_moderate")
                        raw = b3.predict_quantiles(xv, repair=False)
                        np.savez_compressed(
                            cell / "B3_validation.npz", target_id=val["ids"][vi], raw_quantiles=raw
                        )
                        b3records.append(
                            {
                                "seed": seed,
                                "feature_set": feature,
                                "fit_seconds": time.monotonic() - start,
                                "fit_ids_sha256": pre.state["fit_ids_sha256"],
                                "metrics": quantile_metrics(yv, raw, c["b3"]["quantiles"]),
                            }
                        )
                    budget.disk()
            write_json(out / "candidates.json", records)
            write_json(out / "selected_weights.json", chosen)
            write_json(out / "b3_records.json", b3records)
            write_json(out / "support_diagnostics.json", support_diagnostics(root, c))
            write_json(out / "access_audit.json", access.events)
        manifest = seal(
            out,
            root,
            "phase06_predictor_run",
            {
                "profile_only": profile,
                "elapsed_seconds": time.monotonic() - budget.start,
                "resources": budget.disk(),
                "calibration_labels": "closed",
                "benchmark_manifest_sha256": c["benchmark_manifest_sha256"],
            },
        )
        registry = {
            "version": 1,
            "status": "frozen_pre_calibration",
            "actual_P1_weighted_selection": chosen,
            "actual_B3_conditions": ["random_control", "moderate"],
            "interval_methods": [
                "raw",
                "global_nonnegative_CQR",
                "magnitude_group_CQR",
                "B2_absolute_residual",
            ],
            "coverage_percent": c["coverage_percent"],
            "group_minimum": 200,
            "impossible_rank": "unbounded",
            "primary_future_comparisons": {
                "C1": "P1/B3 source/control; severe/gap fits remain prospective",
                "C2": "P1 moderate unweighted/selected-weighted; all cap ablations retained",
                "C3": "B3 random/moderate raw/global/group CQR",
            },
            "natural_shift": "deferred: no North validation; one North adaptation block",
            "phase07": "numerical validation only after authorization",
            "test_state": "closed",
        }
        freeze = create_bundle(
            root,
            c["predictor_run_id"] + "-freeze",
            {
                "predictor_manifest.json": (out / "manifest.json").read_bytes(),
                "config.json": json_bytes(c),
                "comparison_registry.json": json_bytes(registry),
            },
            {
                "kind": "phase06_predictor_freeze",
                "status": "frozen",
                "profile_only": profile,
                "predictor_manifest_sha256": file_hash(out / "manifest.json"),
                "benchmark_manifest_sha256": c["benchmark_manifest_sha256"],
                "final_test_state": "closed",
            },
        )
        return {
            "status": "success",
            "bundle": str(out),
            "freeze": str(freeze),
            "profile_only": profile,
            "P1_fits": len(records),
            "B3_fits": len(b3records),
            "elapsed_seconds": manifest["elapsed_seconds"],
            "peak_rss_bytes": manifest["runtime"]["process_peak_rss_bytes"],
            "calibration_labels": "closed",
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
