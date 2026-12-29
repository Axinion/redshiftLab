"""Local fixed final tables and figures; reads sealed caches, never catalog outcomes."""

import csv
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from redshiftlab.cosmology.inputs import read
from redshiftlab.evaluation.final_summary import value
from redshiftlab.evaluation.final_workflow import cached_data, load_prediction
from redshiftlab.models.experiment import write_json


def csv_file(path, records):
    if not records:
        return
    with path.open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def render_report(out):
    report = out / "report"
    report.mkdir()
    c = read(out / "config.json")
    n = c["numerical_plan"]
    root = out.parents[1]
    scope = read(out / "scope.json")
    profile = "-profile" in out.name
    pred = out / "predictions"
    descriptors = read(pred / "registry.json")
    data = cached_data(pred, "validation" if profile else "test")
    with np.load(out / "observations.npz", allow_pickle=False) as f:
        y = f["z_spec"]
    aggregates = read(out / "analysis/aggregate.json")
    paired = read(out / "analysis/paired.json")
    table = []
    for rec in aggregates:
        for metric, v in rec["metrics"].items():
            table.append(
                {k: rec[k] for k in ["family", "cohort", "rows", "blocks"]}
                | {
                    "seeds": ",".join(map(str, rec["seeds"])),
                    "metric": metric,
                    "value": v["value"],
                    "value_status": v["status"],
                    "uncertainty_json": json.dumps(rec["uncertainty"][metric], sort_keys=True),
                }
            )
    csv_file(report / "individual_seed_means.csv", table)
    table = []
    for rec in paired:
        table.append(
            {
                k: rec[k]
                for k in ["first", "second", "contrast", "cohort", "rows", "blocks", "metric"]
            }
            | {
                "difference": rec["difference"]["value"],
                "value_status": rec["difference"]["status"],
                "uncertainty_json": json.dumps(rec["uncertainty"], sort_keys=True),
            }
        )
    csv_file(report / "individual_paired.csv", table)
    cases = []
    for d in descriptors:
        for r in read(out / "analysis" / d["id"] / "metrics.json")["records"]:
            for metric, v in r["metrics"].items():
                cases.append(
                    {
                        "id": d["id"],
                        "seed": d["seed"],
                        "cohort": r["cohort"],
                        "rows": r["rows"],
                        "blocks": r["blocks"],
                        "metric": metric,
                        "value": v["value"],
                        "status": v["status"],
                        "uncertainty_json": json.dumps(r["uncertainty"][metric], sort_keys=True),
                    }
                )
    csv_file(report / "individual_per_seed.csv", cases)

    def finish(fig, name):
        fig.tight_layout()
        fig.savefig(report / (name + ".png"), dpi=150)
        plt.close(fig)

    main = [
        d
        for d in descriptors
        if d["feature_set"] == "F1"
        and d["seed"] == 17
        and d["condition"] == "random_control"
        and d["method"] in ["B1", "P1"]
        and d["calibration_variant"] == "uncalibrated"
    ]
    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    for ax, d in zip(axes, main, strict=True):
        p = load_prediction(pred, d)
        ax.hexbin(y, p["prediction"], gridsize=45, mincnt=1, bins="log")
        ax.plot([0.001, 1.5], [0.001, 1.5], color="black", lw=0.6)
        ax.set(
            title=d["method"] + " F1 seed17",
            xlabel="Spectroscopic redshift",
            ylabel="Grid-median redshift",
        )
    finish(fig, "redshift_predictions")
    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    for d in main:
        p = load_prediction(pred, d)
        res = (p["prediction"] - y) / (1 + y)
        for ax, x, label in zip(
            axes, [data["r_mag"], y], ["r magnitude", "Spectroscopic redshift"], strict=True
        ):
            ax.scatter(x, res, s=2, alpha=0.12, label=d["method"])
            ax.axhline(0, color="black", lw=0.5)
            ax.set(xlabel=label, ylabel="Normalized residual")
    axes[0].legend()
    finish(fig, "residual_diagnostics")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    labels = []
    cover = []
    width = []
    for r in aggregates:
        if r["cohort"] == "all" and r["family"].startswith("F1/") and "coverage_90" in r["metrics"]:
            labels.append(r["family"].removeprefix("F1/"))
            cover.append(value(r["metrics"]["coverage_90"]))
            width.append(value(r["metrics"]["mean_width_90"]))
    for ax, vals, label in zip(
        axes, [cover, width], ["90% empirical coverage", "90% mean width (redshift)"], strict=True
    ):
        ax.barh(np.arange(len(labels)), vals)
        ax.set_yticks(np.arange(len(labels)), labels, fontsize=6)
        ax.set_xlabel(label)
    axes[0].axvline(0.9, color="black", ls="--")
    finish(fig, "coverage_and_width")
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.5))
    for d in main:
        r = read(out / "analysis" / d["id"] / "metrics.json")["records"][0]["density_diagnostics"]
        for ax, key in zip(
            axes, ["pit_grid_counts", "pit_randomized_bin_counts", "pit_native_counts"], strict=True
        ):
            if key in r:
                ax.stairs(np.array(r[key]) / len(y), np.linspace(0, 1, 11), label=d["method"])
            ax.axhline(0.1, color="black", ls="--", lw=0.5)
            ax.set(xlabel=key, ylabel="Fraction")
    axes[0].legend()
    finish(fig, "pit_conventions")
    # Sample and whole-sky-role context uses frozen identity metadata only.
    import pyarrow.parquet as pq
    from astropy_healpix import HEALPix

    ledger = pq.read_table(
        root / n["benchmark"] / "identities.parquet", columns=["role", "sky_group"]
    ).to_pydict()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    roles = ["train", "validation", "calibration", "test", "adaptation"]
    counts = [ledger["role"].count(r) for r in roles]
    axes[0].bar(roles, counts)
    axes[0].tick_params(axis="x", rotation=30)
    axes[0].set_ylabel("Frozen reference objects")
    hp = HEALPix(nside=8, order="nested")
    for role in roles:
        groups = np.unique(
            [g for r, g in zip(ledger["role"], ledger["sky_group"], strict=True) if r == role]
        )
        lon, lat = hp.healpix_to_lonlat(groups.astype(int))
        axes[1].scatter(lon.deg, lat.deg, label=role, s=12)
    axes[1].legend(fontsize=6)
    axes[1].set(xlabel="RA block center (deg)", ylabel="Dec block center (deg)")
    finish(fig, "selection_and_spatial_context")
    # This is a retained Phase03 design plot, not newly fitted final-test selection evidence.
    design = root / n["benchmark"] / "design_diagnostics.png"
    if design.exists():
        (report / "frozen_selection_design.png").write_bytes(design.read_bytes())
    weights = []
    for feature in n["feature_sets"][:1] if profile else n["feature_sets"]:
        for seed in n["seeds"][:1] if profile else n["seeds"]:
            path = root / n["predictors"] / f"{feature}_{seed}" / "ratio_diagnostics.json"
            if path.exists():
                weights.append(
                    {"feature_set": feature, "seed": seed, "frozen_diagnostics": read(path)}
                )
    write_json(report / "frozen_weight_diagnostics.json", weights)
    if not profile:
        pop = out / "analysis/population"
        pa = read(pop / "aggregate.json")
        pp = read(pop / "paired.json")
        csv_file(
            report / "population_seed_means.csv",
            [
                {
                    "family": r["family"],
                    "cohort": r["cohort"],
                    "rows": r["rows"],
                    "blocks": r["blocks"],
                    "metric": k,
                    "value": v,
                    "uncertainty_json": json.dumps(r["uncertainty"][k], sort_keys=True),
                }
                for r in pa
                if r["metrics"]
                for k, v in r["metrics"].items()
            ],
        )
        csv_file(
            report / "population_paired.csv",
            [
                {k: v for k, v in r.items() if k not in ["uncertainty", "seeds"]}
                | {"uncertainty_json": json.dumps(r["uncertainty"], sort_keys=True)}
                for r in pp
            ],
        )
        fig, axes = plt.subplots(1, 3, figsize=(13, 3.7))
        edges = np.linspace(0.001, 1.5, 151)
        lens = np.linspace(0.05, 0.8, 76)
        with np.load(pop / "aggregate_curves.npz", allow_pickle=False) as cur:
            for r in pa:
                if (
                    r["cohort"] != "all"
                    or not r["family"].startswith("F1/random_control/")
                    or not any(
                        r["family"].endswith("/" + v) for v in ["density_stack", "point_histogram"]
                    )
                ):
                    continue
                if not ("/B1/" in r["family"] or "/P1/" in r["family"]):
                    continue
                key = r["curve_key"]
                label = r["family"].removeprefix("F1/random_control/")
                mass = cur[key + "_mean_mass"]
                res = cur[key + "_mean_residual_g"]
                axes[0].stairs(mass / np.diff(edges), edges, label=label)
                axes[2].plot(lens, res, label=label)
            # Actual seed17 reference and geometry curves, plus paired seed-mean residual bands.
            d = next(
                d
                for d in read(pop / "estimators.json")
                if d["feature_set"] == "F1"
                and d["seed"] == 17
                and d["condition"] == "random_control"
                and d["method"] == "P1"
                and d["representation"] == "density_stack"
            )
            from redshiftlab.cosmology.inputs import estimator_id

            with np.load(pop / estimator_id(d) / "curves.npz", allow_pickle=False) as f:
                axes[0].stairs(
                    f["G0_reference_mass"] / np.diff(edges), edges, color="black", label="Reference"
                )
                axes[1].plot(lens, f["G0_reference_g"], color="black", label="Reference grid")
                axes[1].plot(lens, f["G0_direct_reference_g"], ls=":", label="Reference direct")
                axes[1].plot(lens, f["G0_prediction_g"], label="P1 stack F1 seed17")
            r = next(
                r
                for r in pa
                if r["family"] == "F1/random_control/P1/density_stack" and r["cohort"] == "all"
            )
            bands = cur[r["curve_key"] + "_residual_g_pointwise_95"]
            axes[2].fill_between(lens, *bands, alpha=0.15, color="black", label="P1 pointwise95%")
        for ax, label, ylabel in zip(
            axes,
            ["Source redshift", "Lens redshift", "Lens redshift"],
            ["n(z), per redshift", "Dimensionless g", "Signed g residual"],
            strict=True,
        ):
            ax.set(xlabel=label, ylabel=ylabel)
            ax.legend(fontsize=5)
        finish(fig, "population_and_geometry")
        fig, axes = plt.subplots(1, 2, figsize=(10, 4))
        for r in pa:
            if r["cohort"] != "all" or not r["family"].endswith("/density_stack"):
                continue
            parts = r["family"].split("/")
            family = "/".join(parts[:3] + ["uncalibrated"])
            ind = next(
                (i for i in aggregates if i["family"] == family and i["cohort"] == "all"), None
            )
            if ind is None or "crps" not in ind["metrics"]:
                continue
            x = value(ind["metrics"]["crps"])
            label = "/".join(parts[:3])
            for ax, key in zip(
                axes, ["absolute_mean_z_bias", "geometric_integrated_absolute_error"], strict=True
            ):
                ax.scatter(x, r["metrics"][key], s=20)
                ax.annotate(label, (x, r["metrics"][key]), fontsize=5)
                ax.set(xlabel="Individual CRPS (redshift)", ylabel=key)
        finish(fig, "individual_population_tradeoffs")
    progress = [json.loads(line) for line in (pred / "progress.jsonl").read_text().splitlines()]
    fig, ax = plt.subplots(figsize=(7, 4))
    for p in progress:
        d = next(d for d in descriptors if d["id"] == p["id"])
        r = next(
            r
            for r in aggregates
            if r["family"]
            == "/".join([d["feature_set"], d["condition"], d["method"], "uncalibrated"])
            and r["cohort"] == "all"
        )
        ax.scatter(
            p["seconds"],
            value(r["metrics"]["normalized_rmse"]),
            s=15,
            label=d["method"] if d["seed"] == 17 else None,
        )
    ax.set(
        xlabel=f"Inference seconds on {len(y)} rows (one thread)",
        ylabel="Normalized RMSE (seed mean)",
    )
    ax.legend(fontsize=6)
    finish(fig, "inference_runtime_accuracy")
    lines = [
        "# Locked final evaluation" if not profile else "# Validation-only engineering profile",
        "",
        (
            f"Rows: {scope['rows']}; sky blocks: {scope['blocks']}. "
            f"Models: {10 if profile else 57}; individual records: {len(descriptors)}."
        ),
        "",
        scope["final_test_state"] + ". No scientific fit, recalibration or selection occurred.",
        "",
        (
            "All per-seed/cohort scores, seed means and paired whole-block intervals are "
            "in the CSV files and immutable analysis JSON/NPZ files. Infinities have "
            "explicit status fields. Coverage and width must be read together; CQR is "
            "interval-only. Native and grid likelihood/PIT conventions are separate."
        ),
        "",
        (
            "Population metrics use uniform weights, fixed reference cosmology and Phase07 "
            "numerical sensitivities. The curves are a controlled sensitivity diagnostic, "
            "not a cosmological measurement. Intervals are conditional on fixed fits and "
            "few sky blocks; seed means do not increase the sky sample."
        ),
        "",
        "Deferred, not executed: "
        + ", ".join(scope["deferred"])
        + ". Test PHOTSYS cohorts do not constitute a South-trained natural-transfer experiment.",
        "",
        (
            "The copied selection design and saved weighting diagnostics are frozen "
            "pre-test development context. Runtime plots measure inference, not training. "
            "Failure examples remain in each model metrics file; no objects were removed. "
            "No survey prevalence, unlabeled-population or unconditional conformal "
            "guarantee is claimed."
        ),
        "",
        "Stop at Phase08 review. No Phase09 or publication.",
    ]
    (report / "README.md").write_text("\n".join(lines) + "\n")
