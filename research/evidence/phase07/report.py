"""Build Phase07 tables/figures from sealed validation diagnostics, with no model fitting."""

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from redshiftlab.cosmology.inputs import estimator_id
from redshiftlab.models.probabilistic import verify_artifacts
from redshiftlab.provenance import json_bytes
from redshiftlab.splits.bundle import file_hash

ROOT = Path(__file__).resolve().parents[3]


def read(path):
    return json.loads(path.read_text())


def units(metric):
    if "geometric_integrated" in metric:
        return "dimensionless efficiency times redshift"
    if metric.startswith("geometric_") or metric == "reference_grid_direct_g_max_difference":
        return "dimensionless"
    if "density_difference" in metric:
        return "dimensionless probability"
    return "redshift"


def table(path, rows):
    with path.open("x", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    r = ROOT
    c = read(r / "configs/phase07_v2.json")
    run = r / "artifacts" / c["run_id"]
    m = verify_artifacts(run)
    assert not m["profile_only"]
    out = r / "artifacts/phase07-review-v2"
    out.mkdir(exist_ok=False)
    descriptors = read(run / "estimators.json")
    families = read(run / "aggregate.json")
    pairs = read(run / "paired.json")
    flat, source_resolution, lens_resolution, cases = [], [], [], []
    for d in descriptors:
        ident = (
            f"{d['feature_set']}_{d['seed']}_{d['condition']}_{d['method']}_{d['representation']}"
        )
        case = read(run / ident / "metrics.json")
        cases.append(case)
        base = {k: d[k] for k in ["feature_set", "seed", "condition", "method", "representation"]}
        for rec in case["records"]:
            if rec["status"] == "empty":
                flat.append(
                    dict(
                        run_id=c["run_id"],
                        split="validation",
                        **base,
                        cohort=rec["cohort"],
                        metric="all_endpoints",
                        units=None,
                        value=None,
                        rows=0,
                        blocks=0,
                        interval_lower=None,
                        interval_upper=None,
                        status="empty",
                    )
                )
            else:
                for name, value in rec["metrics"].items():
                    ci = rec["uncertainty"][name]["interval"]
                    flat.append(
                        dict(
                            run_id=c["run_id"],
                            split="validation",
                            **base,
                            cohort=rec["cohort"],
                            metric=name,
                            units=units(name),
                            value=value,
                            rows=rec["rows"],
                            blocks=rec["blocks"],
                            interval_lower=None if ci is None else ci[0],
                            interval_upper=None if ci is None else ci[1],
                            status="development_conditional",
                        )
                    )
        for q in case["refinement"]:
            source_resolution.append(
                dict(
                    **base,
                    bins=q["bins"],
                    max_mass_sum_error=q["max_object_mass_sum_error"],
                    coarse_mass_consistency_error=q.get("coarse_mass_consistency_error"),
                    maximum_prediction_g_change=q.get("max_prediction_g_change"),
                    redistribution_bound_max=q.get("within_bin_redistribution_bound_max"),
                    reference_grid_direct_max_g_difference=q[
                        "reference_grid_direct_max_g_difference"
                    ],
                    absolute_mean_z_bias=q["metrics"]["absolute_mean_z_bias"],
                    wasserstein_1=q["metrics"]["wasserstein_1"],
                    geometric_integrated_absolute_error=q["metrics"][
                        "geometric_integrated_absolute_error"
                    ],
                )
            )
        for q in case["lens_refinement"]:
            lens_resolution.append(dict(**base, **q))
    table(out / "metrics.csv", flat)
    table(out / "source_resolution.csv", source_resolution)
    table(out / "lens_resolution.csv", lens_resolution)
    joined = []
    selected = read(r / c["density_reference"] / "selected.json")
    moderate = read(r / c["predictors"] / "candidates.json")
    for f in ["F1", "F0"]:
        for seed in c["seeds"]:
            cell = r / c["density_reference"] / f"{f}_{seed}"
            refs = [
                ("random_control", "B1", read(cell / "B1_metrics.json")),
                (
                    "random_control",
                    "P1",
                    next(
                        q["metrics"]
                        for q in selected
                        if q["feature_set"] == f and q["seed"] == seed
                    ),
                ),
            ]
            refs += [
                ("moderate", "P1_" + q["variant"], q["metrics"])
                for q in moderate
                if q["feature_set"] == f and q["seed"] == seed
            ]
            for condition, method, metrics in refs:
                case = next(
                    q
                    for q in cases
                    if q["descriptor"]["feature_set"] == f
                    and q["descriptor"]["seed"] == seed
                    and q["descriptor"]["condition"] == condition
                    and q["descriptor"]["method"] == method
                    and q["descriptor"]["representation"] == "density_stack"
                )
                pop = next(q for q in case["records"] if q["cohort"] == "all")
                joined.append(
                    dict(
                        feature_set=f,
                        seed=seed,
                        condition=condition,
                        method=method,
                        common_grid_individual_CRPS=metrics["mean_crps"],
                        individual_interval_coverage90=metrics["coverage_90"],
                        population_absolute_mean_z_bias=pop["metrics"]["absolute_mean_z_bias"],
                        population_wasserstein1=pop["metrics"]["wasserstein_1"],
                        geometric_integrated_absolute_error=pop["metrics"][
                            "geometric_integrated_absolute_error"
                        ],
                        rows=pop["rows"],
                        blocks=pop["blocks"],
                        status="validation_development",
                    )
                )
    table(out / "individual_population_metrics.csv", joined)
    calibration = read(r / c["calibration"] / "validation_records.json")
    quadrature = read(run / "quadrature.json")
    largest_source = max(q["maximum_prediction_g_change"] or 0 for q in source_resolution)
    largest_ref = max(q["reference_grid_direct_max_g_difference"] for q in source_resolution)
    lens_deltas = []
    for case in cases:
        ls = case["lens_refinement"]
        lens_deltas.append(
            abs(
                ls[0]["geometric_integrated_absolute_error"]
                - ls[-1]["geometric_integrated_absolute_error"]
            )
        )
    summary = {
        "scope": "Measured validation diagnostics on the restricted sampled BGS/LRG cohort",
        "run_manifest_sha256": file_hash(run / "manifest.json"),
        "phase06_comparison_manifest_sha256": c["comparison_freeze_manifest_sha256"],
        "models_refit": False,
        "cap_reselected": False,
        "population_weights": "uniform",
        "cosmology": read(run / "cosmology.json"),
        "population": read(run / "population.json"),
        "per_family_seed_mean_metrics": families,
        "paired_contrasts": pairs,
        "individual_population_join": joined,
        "calibration_snapshot": calibration,
        "CQR_population_effect": "Intervals change only; no new density or point location.",
        "numerical": {
            "source_bins": [150, 300, 600],
            "lens_steps": [0.01, 0.005, 0.0025],
            "max_order8_order16_kernel_difference": max(
                q["max_kernel_order8_order16_difference"] for q in quadrature
            ),
            "max_adjacent_source_refinement_prediction_g_change": largest_source,
            "max_reference_grid_direct_g_difference": largest_ref,
            "max_lens_step01_to0025_integrated_error_change": max(lens_deltas),
        },
        "uncertainty": (
            "Paired whole-block intervals; nonlinear metrics per seed before averaging. "
            "Curves average paired per-seed curves. Pointwise bands, not simultaneous; "
            "fixed fits and validation reuse; no survey-selection uncertainty."
        ),
        "deferred": [
            "severe/support-gap fitted comparisons",
            "natural South-to-North",
            "tomography",
            "relative-error floor",
            "full lensing kernel/shear",
            "parameter inference",
            "final test",
        ],
        "final_test_state": "closed",
        "phase08_started": False,
    }
    (out / "summary.json").open("xb").write(json_bytes(summary))
    allfamilies = [q for q in families if q["cohort"] == "all"]

    def family(name):
        return next(q for q in allfamilies if q["family"] == name)

    chosen = [
        ("F1/random_control/B1/density_stack", "random B1"),
        ("F1/random_control/P1/density_stack", "random P1"),
        ("F1/moderate/P1_none/density_stack", "moderate P1 unweighted"),
        ("F1/moderate/P1_selected/density_stack", "moderate P1 selected weighted"),
    ]
    with (
        np.load(run / "aggregate_curves.npz", allow_pickle=False) as curves,
        np.load(run / "grids.npz", allow_pickle=False) as grids,
    ):
        edges = grids["edges_150"]
        lens = grids["lens_0"]
        kernel = grids["kernel_150"]
        first = descriptors[0]
        name = estimator_id(first)
        with np.load(run / name / "curves.npz", allow_pickle=False) as cc:
            ref_mass = cc["G0_reference_mass"]
            ref_g = cc["G0_reference_g"]
        fig, axes = plt.subplots(1, 2, figsize=(11, 4), constrained_layout=True)
        for ax, names, title in [
            (axes[0], chosen[:2], "Random-control sources"),
            (axes[1], chosen[2:], "Moderate selected sources"),
        ]:
            ax.stairs(ref_mass / np.diff(edges), edges, color="black", label="empirical reference")
            for fname, label in names:
                a = family(fname)
                mass = curves[a["curve_key"] + "_mean_mass"]
                ax.stairs(mass / np.diff(edges), edges, label=label)
            ax.set(
                xlabel="Source redshift",
                ylabel="n(z) per unit redshift",
                title=title,
                xlim=(0.001, 1.5),
            )
            ax.legend(fontsize=8)
        fig.suptitle("Validation n(z): F1, same9017 objects, three-seed mean stacks")
        fig.savefig(out / "population_nz.png", dpi=160)
        plt.close(fig)
        fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True, constrained_layout=True)
        axes[0].plot(lens, ref_g, color="black", label="binned reference")
        for fname, label in chosen:
            a = family(fname)
            key = a["curve_key"]
            mass = curves[key + "_mean_mass"]
            line = axes[0].plot(lens, mass @ kernel.T, label=label)[0]
            residual = curves[key + "_mean_residual_g"]
            bands = curves[key + "_residual_g_pointwise_95"]
            axes[1].plot(lens, residual, label=label, color=line.get_color())
            axes[1].fill_between(lens, bands[0], bands[1], alpha=0.13, color=line.get_color())
        axes[0].set(ylabel="Geometric efficiency g (dimensionless)")
        axes[0].legend(fontsize=8)
        axes[1].axhline(0, color="black", linewidth=0.8)
        axes[1].set(xlabel="Lens redshift", ylabel="Predicted minus reference g")
        fig.suptitle("Fixed illustrative cosmology; validation paired pointwise95% bands")
        fig.savefig(out / "geometric_efficiency.png", dpi=160)
        plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), constrained_layout=True)
    for ax, f in zip(axes, ["F1", "F0"], strict=True):
        for method, condition, label in [
            ("B1", "random_control", "random B1"),
            ("P1", "random_control", "random P1"),
            ("P1_none", "moderate", "moderate none"),
            ("P1_cap5", "moderate", "moderate cap5"),
        ]:
            rows = [
                q
                for q in joined
                if q["feature_set"] == f and q["method"] == method and q["condition"] == condition
            ]
            ax.scatter(
                np.mean([q["common_grid_individual_CRPS"] for q in rows]),
                np.mean([q["geometric_integrated_absolute_error"] for q in rows]),
                label=label,
            )
        ax.set(xlabel="Individual CRPS (redshift)", ylabel="Integrated absolute g error", title=f)
        ax.legend(fontsize=8)
    fig.suptitle(
        "Individual and population endpoints: development comparison, no single-metric winner"
    )
    fig.savefig(out / "individual_geometry.png", dpi=160)
    plt.close(fig)
    print(
        json.dumps(
            {
                "status": "built",
                "directory": str(out),
                "main_density_families": [
                    {k: q[k] for k in ["family", "metrics"]}
                    for q in allfamilies
                    if q["family"].startswith("F1/") and q["family"].endswith("/density_stack")
                ],
                "numerical": summary["numerical"],
            }
        )
    )


if __name__ == "__main__":
    main()
