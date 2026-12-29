"""Rebuild Phase06 development tables/figures from sealed artifacts, without refits."""

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyarrow.parquet as pq
from scipy.special import expit

from redshiftlab.calibration.ratios import balanced_weights
from redshiftlab.evaluation.density import block_mean_interval
from redshiftlab.models.probabilistic import validation_groups, verify_artifacts
from redshiftlab.provenance import json_bytes
from redshiftlab.splits.bundle import file_hash

ROOT = Path(__file__).resolve().parents[3]


def read(p):
    return json.loads(p.read_text())


def main():
    root = ROOT
    c = read(root / "configs/phase06.json")
    a = root / "artifacts" / c["predictor_run_id"]
    b = root / "artifacts" / c["calibration_run_id"]
    verify_artifacts(a)
    verify_artifacts(b)
    out = root / "artifacts/phase06-review-v1"
    out.mkdir(exist_ok=False)
    candidates, selected = read(a / "candidates.json"), read(a / "selected_weights.json")
    intervals = read(b / "validation_records.json")
    ledger = pq.read_table(
        root / c["benchmark"] / "identities.parquet", columns=["target_id", "sky_group"]
    ).to_pydict()
    gm = dict(zip(ledger["target_id"], ledger["sky_group"], strict=True))
    flat, aggregate, pooled_pairs, ratios, reliability, thresholds = [], [], [], [], [], []
    density_groups = []
    for r in candidates:
        for name, value, units in [
            ("mean_crps", r["metrics"]["mean_crps"], "redshift"),
            ("common_density_nll", r["metrics"]["common_density_nll"]["mean"], "nats"),
            ("native_density_nll", r["metrics"]["native_continuous_nll"]["mean"], "nats"),
        ]:
            flat.append(
                dict(
                    run_id=c["predictor_run_id"],
                    split="validation",
                    cohort="moderate",
                    feature_set=r["feature_set"],
                    seed=r["seed"],
                    method="P1_" + r["variant"],
                    metric=name,
                    units=units,
                    value=value,
                    rows=r["validation_rows"],
                    blocks=r["validation_blocks"],
                    status="development_conditional" if value is not None else "infinite_zero_mass",
                )
            )
    for r in intervals:
        for level, metrics in r["metrics"].items():
            for name in ["coverage", "absolute_coverage_deviation", "mean_width"]:
                flat.append(
                    dict(
                        run_id=c["calibration_run_id"],
                        split="validation",
                        cohort=r["condition"],
                        feature_set="F1",
                        seed=r["seed"],
                        method=r["method"] + "_" + r["variant"],
                        metric=name + "_" + level,
                        units="redshift" if name == "mean_width" else "fraction",
                        value=metrics[name],
                        rows=r["validation_rows"],
                        blocks=r["validation_blocks"],
                        status=metrics["width_status"]
                        if name == "mean_width"
                        else "development_conditional",
                    )
                )
    for feature in c["feature_sets"]:
        per_seed = {name: [] for name in ["unweighted", "selected_weighted", "random_reference"]}
        ids = None
        for seed in c["seeds"]:
            cell = a / f"{feature}_{seed}"
            chosen = next(r for r in selected if r["feature_set"] == feature and r["seed"] == seed)
            for name in ["unweighted", "selected_weighted"]:
                with np.load(cell / f"{name}_validation.npz", allow_pickle=False) as f:
                    if ids is None:
                        ids = f["target_id"].copy()
                    np.testing.assert_array_equal(ids, f["target_id"])
                    per_seed[name].append(f["crps"].copy())
            with np.load(
                root / c["density_reference"] / f"{feature}_{seed}/P1_validation.npz",
                allow_pickle=False,
            ) as f:
                np.testing.assert_array_equal(ids, f["target_id"])
                per_seed["random_reference"].append(f["crps"].copy())
            with np.load(cell / "ratio_outputs.npz", allow_pickle=False) as f:
                raw = f["source_ratio"]
                vr = f["validation_ratio"]
                labels = f["domain_labels"]
                weights = balanced_weights(labels)
                for kind in ["raw", "calibrated"]:
                    prob = expit(f[kind + "_oof_logit"])
                    for j in range(10):
                        keep = (prob >= j / 10) & (prob < (j + 1) / 10 if j < 9 else prob <= 1)
                        reliability.append(
                            dict(
                                feature_set=feature,
                                seed=seed,
                                kind=kind,
                                bin=j,
                                rows=int(keep.sum()),
                                balanced_mass=float(weights[keep].sum() / weights.sum()),
                                mean_probability=float(
                                    np.average(prob[keep], weights=weights[keep])
                                )
                                if keep.any()
                                else None,
                                target_fraction=float(
                                    np.average(labels[keep], weights=weights[keep])
                                )
                                if keep.any()
                                else None,
                                status="heldout_domain_diagnostic" if keep.any() else "empty",
                            )
                        )
                ratios.append(
                    dict(
                        feature_set=feature,
                        seed=seed,
                        chosen_variant=chosen["variant"],
                        source_rows=len(raw),
                        target_rows=len(f["target_ids"]),
                        raw_ratio_quantiles=np.quantile(raw, [0, 0.5, 0.9, 0.99, 1]).tolist(),
                        validation_ratio_quantiles=np.quantile(vr, [0, 0.5, 0.9, 0.99, 1]).tolist(),
                        variants=[
                            dict(variant=r["variant"], diagnostics=r["weight_diagnostics"])
                            for r in candidates
                            if r["feature_set"] == feature and r["seed"] == seed
                        ],
                        domain_folds=read(cell / "ratio_diagnostics.json")["folds"],
                    )
                )
        sky = np.array([gm[i] for i in ids])
        means = {name: np.mean(values, axis=0) for name, values in per_seed.items()}
        for name, values in means.items():
            masks = validation_groups(root, c, {"validation": {"ids": ids}}, np.arange(len(ids)))
            for group, keep in masks.items():
                density_groups.append(
                    dict(
                        feature_set=feature,
                        method=name,
                        group=group,
                        rows=int(keep.sum()),
                        blocks=len(np.unique(sky[keep])),
                        mean_crps=float(values[keep].mean()) if keep.any() else None,
                        uncertainty=block_mean_interval(
                            values[keep],
                            sky[keep],
                            seed=c["bootstrap_seed"],
                            replicates=c["bootstrap_replicates"],
                        )
                        if keep.any()
                        else {"status": "empty", "interval": None},
                    )
                )
            aggregate.append(
                dict(
                    feature_set=feature,
                    method=name,
                    mean_crps=float(values.mean()),
                    unique_objects=len(ids),
                    blocks=len(np.unique(sky)),
                    seeds=c["seeds"],
                    uncertainty=block_mean_interval(
                        values, sky, seed=c["bootstrap_seed"], replicates=c["bootstrap_replicates"]
                    ),
                )
            )
        for first, second in [
            ("selected_weighted", "unweighted"),
            ("unweighted", "random_reference"),
            ("selected_weighted", "random_reference"),
        ]:
            delta = means[first] - means[second]
            pooled_pairs.append(
                dict(
                    feature_set=feature,
                    contrast=first + " minus " + second,
                    mean_crps_difference=float(delta.mean()),
                    unique_objects=len(ids),
                    uncertainty=block_mean_interval(
                        delta, sky, seed=c["bootstrap_seed"], replicates=c["bootstrap_replicates"]
                    ),
                )
            )
    cal_aggregate = []
    for condition in ["random_control", "moderate"]:
        for variant in (
            ["raw", "global", "group", "B2_absolute"]
            if condition == "random_control"
            else ["raw", "global", "group"]
        ):
            files = [b / f"F1_{seed}/{condition}_{variant}_validation.npz" for seed in c["seeds"]]
            for level in [68, 90, 95]:
                for endpoint in ["covered", "width"]:
                    values = []
                    for p in files:
                        with np.load(p, allow_pickle=False) as f:
                            values.append(f[f"{endpoint}_{level}"].astype(float))
                            ids = f["target_id"].copy()
                    values = np.mean(values, axis=0)
                    sky = np.array([gm[i] for i in ids])
                    finite = bool(np.all(np.isfinite(values)))
                    cal_aggregate.append(
                        dict(
                            condition=condition,
                            variant=variant,
                            level=level,
                            metric="coverage" if endpoint == "covered" else "mean_width",
                            value=float(values.mean()) if finite else None,
                            unique_objects=len(ids),
                            blocks=len(np.unique(sky)),
                            seeds=c["seeds"],
                            uncertainty=block_mean_interval(
                                values,
                                sky,
                                seed=c["bootstrap_seed"],
                                replicates=c["bootstrap_replicates"],
                            )
                            if finite
                            else {"status": "unbounded_width", "interval": None},
                        )
                    )
    calibration_pairs = []
    for condition in ["random_control", "moderate"]:
        for variant in ["global", "group"]:
            for level in [68, 90, 95]:
                for endpoint in ["covered", "width"]:
                    deltas = []
                    for seed in c["seeds"]:
                        cell = b / f"F1_{seed}"
                        with (
                            np.load(
                                cell / f"{condition}_{variant}_validation.npz", allow_pickle=False
                            ) as calibrated,
                            np.load(
                                cell / f"{condition}_raw_validation.npz", allow_pickle=False
                            ) as raw,
                        ):
                            key = f"{endpoint}_{level}"
                            np.testing.assert_array_equal(calibrated["target_id"], raw["target_id"])
                            deltas.append(calibrated[key].astype(float) - raw[key].astype(float))
                            ids = raw["target_id"].copy()
                    delta = np.mean(deltas, axis=0)
                    sky = np.array([gm[i] for i in ids])
                    finite = bool(np.all(np.isfinite(delta)))
                    calibration_pairs.append(
                        dict(
                            condition=condition,
                            variant=variant,
                            level=level,
                            endpoint=endpoint,
                            mean_difference_from_raw=float(delta.mean()) if finite else None,
                            unique_objects=len(ids),
                            blocks=len(np.unique(sky)),
                            uncertainty=block_mean_interval(
                                delta,
                                sky,
                                seed=c["bootstrap_seed"],
                                replicates=c["bootstrap_replicates"],
                            )
                            if finite
                            else {"status": "unbounded_difference", "interval": None},
                        )
                    )
    for record in read(b / "calibration_fit_records.json"):
        state = read(b / record["calibrator_path"])
        thresholds.append(dict(**record, global_thresholds=state["global"], groups=state["groups"]))
    summary = dict(
        scope="Validation development only; no final test or hypothesis confirmation",
        predictor_manifest_sha256=file_hash(a / "manifest.json"),
        calibration_manifest_sha256=file_hash(b / "manifest.json"),
        candidates=candidates,
        chosen=selected,
        intervals=intervals,
        ratios=ratios,
        thresholds=thresholds,
        seed_mean_density=aggregate,
        seed_mean_density_groups=density_groups,
        paired_seed_mean_crps=pooled_pairs,
        seed_mean_calibration=cal_aggregate,
        paired_seed_mean_calibration=calibration_pairs,
        uncertainty=(
            "Average per-object values over three fits before block bootstrap; "
            "9017 unique objects, eight blocks, not 27051 independent cases. "
            "Fixed fits/calibrators/ratios; no training/calibration uncertainty. "
            "Validation selected caps/stopping; intervals are descriptive."
        ),
        support=read(a / "support_diagnostics.json"),
        deferred=[
            "severe/support-gap fitted comparisons",
            "natural South-to-North",
            "weighted conformal",
            "CDF density recalibration",
            "final test",
            "Phase07",
        ],
    )
    (out / "summary.json").open("xb").write(json_bytes(summary))
    (out / "domain_reliability.json").open("xb").write(json_bytes(reliability))
    with (out / "metrics.csv").open("x", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(flat[0]))
        writer.writeheader()
        writer.writerows(flat)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), constrained_layout=True)
    for ax, feature in zip(axes, c["feature_sets"], strict=True):
        for variant in c["weight_variants"]:
            rs = [r for r in candidates if r["feature_set"] == feature and r["variant"] == variant]
            ax.plot(c["seeds"], [r["metrics"]["mean_crps"] for r in rs], marker="o", label=variant)
        ax.set(
            xlabel="Frozen fit seed",
            ylabel="Validation CRPS (redshift)",
            title=feature + " moderate source",
        )
        ax.legend(fontsize=8)
    fig.suptitle("Development comparison; weighted cap selected on this validation set")
    fig.savefig(out / "density_crps.png", dpi=160)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), constrained_layout=True)
    for ax, condition in zip(axes, ["random_control", "moderate"], strict=True):
        for variant in ["raw", "global", "group"]:
            rs = [
                r
                for r in cal_aggregate
                if r["condition"] == condition
                and r["variant"] == variant
                and r["metric"] == "coverage"
            ]
            ax.plot(
                [r["level"] / 100 for r in rs], [r["value"] for r in rs], marker="o", label=variant
            )
        ax.plot([0.68, 0.95], [0.68, 0.95], color="gray", linestyle="--")
        ax.set(xlabel="Nominal coverage", ylabel="Validation coverage", title=condition)
        ax.legend()
    fig.suptitle("B3 intervals; three-seed means on the same eight sky blocks")
    fig.savefig(out / "interval_coverage.png", dpi=160)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), constrained_layout=True)
    for ax, feature in zip(axes, c["feature_sets"], strict=True):
        for kind in ["raw", "calibrated"]:
            rs = [
                r
                for r in reliability
                if r["feature_set"] == feature
                and r["seed"] == 17
                and r["kind"] == kind
                and r["rows"]
            ]
            ax.plot(
                [r["mean_probability"] for r in rs],
                [r["target_fraction"] for r in rs],
                marker="o",
                label=kind,
            )
        ax.plot([0, 1], [0, 1], color="gray", linestyle="--")
        ax.set(
            xlabel="Domain probability",
            ylabel="Balanced target frequency",
            title=feature + " / seed17",
        )
        ax.legend()
    fig.suptitle("Held-out domain reliability; three adaptation blocks, descriptive only")
    fig.savefig(out / "domain_reliability.png", dpi=160)
    plt.close(fig)
    print(
        json.dumps(
            {"status": "built", "output": str(out), "density": aggregate, "paired": pooled_pairs}
        )
    )


if __name__ == "__main__":
    main()
