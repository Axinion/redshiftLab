"""Rebuild Phase05 validation summaries from immutable predictions, never raw outcomes."""

import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyarrow.parquet as pq

from redshiftlab.evaluation.density import block_mean_interval
from redshiftlab.provenance import json_bytes

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("artifacts/phase05-review-v2"))
    args = parser.parse_args()
    out = ROOT / args.output
    out.mkdir(parents=True, exist_ok=False)
    run = ROOT / "artifacts/phase05-density-v2"
    selected = json.loads((run / "selected.json").read_text())
    plan = json.loads((run / "config.json").read_text())
    ledger = pq.read_table(
        ROOT / plan["benchmark"] / "identities.parquet", columns=["target_id", "sky_group", "role"]
    ).to_pydict()
    sky = {
        i: g
        for i, g, r in zip(ledger["target_id"], ledger["sky_group"], ledger["role"], strict=True)
        if r == "validation"
    }
    rows = []
    aggregate = []
    intervals = []
    resolution = []
    for feature in ("F1", "F0"):
        differences = []
        ids = None
        for seed in plan["seeds"]:
            cell = run / f"{feature}_{seed}"
            record = next(r for r in selected if r["feature_set"] == feature and r["seed"] == seed)
            b1 = json.loads((cell / "B1_metrics.json").read_text())
            for method, metrics in (("P1", record["metrics"]), ("B1", b1)):
                rows.append(
                    {
                        "feature_set": feature,
                        "seed": seed,
                        "method": method,
                        "validation_rows": record["validation_rows"],
                        "validation_blocks": record["validation_blocks"],
                        "components": record["components"] if method == "P1" else None,
                        "best_epoch": record["best_epoch"] if method == "P1" else None,
                        "epochs_completed": record["epochs_completed"] if method == "P1" else None,
                        "metrics": metrics,
                    }
                )
            with (
                np.load(cell / "P1_validation.npz", allow_pickle=False) as p1,
                np.load(cell / "B1_validation.npz", allow_pickle=False) as base,
            ):
                np.testing.assert_array_equal(p1["target_id"], base["target_id"])
                if ids is None:
                    ids = p1["target_id"].copy()
                np.testing.assert_array_equal(ids, p1["target_id"])
                differences.append(p1["crps"] - base["crps"])
            b3 = json.loads((cell / "B3_interval_only.json").read_text())
            intervals.extend(
                [
                    {
                        "feature_set": feature,
                        "seed": seed,
                        "method": "P1 grid",
                        "coverage90": record["metrics"]["coverage_90"],
                        "width90": record["metrics"]["mean_width_90"],
                    },
                    {
                        "feature_set": feature,
                        "seed": seed,
                        "method": "P1 native",
                        "coverage90": record["metrics"]["native_quantile_diagnostics"][
                            "coverage_90"
                        ],
                        "width90": record["metrics"]["native_quantile_diagnostics"][
                            "mean_width_90"
                        ],
                    },
                    {
                        "feature_set": feature,
                        "seed": seed,
                        "method": "B1 grid",
                        "coverage90": b1["coverage_90"],
                        "width90": b1["mean_width_90"],
                    },
                    {
                        "feature_set": feature,
                        "seed": seed,
                        "method": "B3 interval",
                        "coverage90": b3["coverage_90"],
                        "width90": b3["mean_width_90"],
                    },
                ]
            )
            for r in json.loads((cell / "resolution.json").read_text()):
                resolution.append({"feature_set": feature, "seed": seed, **r})
        contrast = np.mean(differences, axis=0)
        groups = np.array([sky[i] for i in ids])
        aggregate.append(
            {
                "feature_set": feature,
                "paired_mean_crps_P1_minus_B1": float(contrast.mean()),
                "bootstrap": block_mean_interval(
                    contrast,
                    groups,
                    seed=plan["bootstrap_seed"],
                    replicates=plan["bootstrap_replicates"],
                ),
                "scope": (
                    "9017 objects/eight blocks; seeds averaged per object, never extra galaxies"
                ),
            }
        )
    summary = []
    for feature in ("F1", "F0"):
        for method in ("P1", "B1"):
            subset = [r for r in rows if r["feature_set"] == feature and r["method"] == method]
            metrics = [r["metrics"] for r in subset]
            nll = [r["common_density_nll"]["mean"] for r in metrics]
            native = [r.get("native_continuous_nll", {}).get("mean") for r in metrics]
            record = {
                "feature_set": feature,
                "method": method,
                "seeds": plan["seeds"],
                "mean_crps": float(np.mean([r["mean_crps"] for r in metrics])),
                "mean_common_density_nll": None
                if any(v is None for v in nll)
                else float(np.mean(nll)),
                "common_density_nll_status": "infinite_zero_mass"
                if any(v is None for v in nll)
                else "finite",
                "zero_mass_observation_seed_occurrences": sum(
                    r["common_density_nll"]["infinite_rows"] for r in metrics
                ),
                "mean_native_continuous_nll": float(np.mean(native)) if method == "P1" else None,
                "mean_normalized_rmse": float(np.mean([r["normalized_rmse"] for r in metrics])),
                "mean_coverage90": float(np.mean([r["coverage_90"] for r in metrics])),
                "mean_width90": float(np.mean([r["mean_width_90"] for r in metrics])),
                "maximum_mass_sum_error": max(r["max_mass_sum_error"] for r in metrics),
            }
            summary.append(record)
    (out / "summary.json").open("xb").write(
        json_bytes(
            {
                "rows": summary,
                "per_seed": rows,
                "intervals": intervals,
                "paired_block_contrasts": aggregate,
                "resolution": resolution,
                "excluded_density_methods": {
                    "B0": "point only",
                    "B2": "point only",
                    "B3": "interval only; no PDF",
                },
                "final_test_state": "closed",
                "status": "validation_development_only",
            }
        )
    )
    fields = [
        "feature_set",
        "seed",
        "method",
        "components",
        "best_epoch",
        "epochs_completed",
        "validation_rows",
        "validation_blocks",
        "mean_crps",
        "normalized_rmse",
        "coverage_68",
        "coverage_90",
        "coverage_95",
        "mean_width_90",
        "common_nll",
        "common_nll_status",
        "infinite_nll_rows",
        "native_nll",
    ]
    with (out / "validation_metrics.csv").open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            m = r["metrics"]
            flat = {
                **r,
                **m,
                "common_nll": m["common_density_nll"]["mean"],
                "common_nll_status": m["common_density_nll"]["status"],
                "infinite_nll_rows": m["common_density_nll"]["infinite_rows"],
                "native_nll": m.get("native_continuous_nll", {}).get("mean"),
            }
            writer.writerow({k: flat.get(k) for k in fields})
    colors = {"P1": "#167989", "B1": "#bd6332"}
    fig, axes = plt.subplots(2, 3, figsize=(11, 6.4), layout="constrained")
    for i, feature in enumerate(("F1", "F0")):
        for method in ("P1", "B1"):
            mm = [
                r["metrics"] for r in rows if r["feature_set"] == feature and r["method"] == method
            ]
            frequencies = np.mean([r["pit_continuous_grid_counts"] for r in mm], axis=0) / 9017
            axes[i, 0].step(
                np.linspace(0, 1, 11),
                np.r_[frequencies, frequencies[-1]],
                where="post",
                label=method,
                color=colors[method],
            )
            values = [r["mean_crps"] for r in mm]
            x = 0 if method == "P1" else 1
            axes[i, 1].plot(np.full(3, x), values, "o", color=colors[method], alpha=0.7)
            axes[i, 1].plot(x, np.mean(values), "_", color="black", markersize=15)
        axes[i, 0].axhline(0.1, color="grey", linestyle="--", linewidth=1)
        axes[i, 0].set(
            xlim=(0, 1), xlabel="Continuous grid PIT", ylabel=f"{feature}: mean seed fraction"
        )
        axes[i, 0].legend(frameon=False)
        axes[i, 1].set(xticks=[0, 1], xticklabels=["P1", "B1"], ylabel="CRPS (redshift)")
        for j, method in enumerate(("P1 grid", "P1 native", "B1 grid", "B3 interval")):
            values = [
                r["coverage90"]
                for r in intervals
                if r["feature_set"] == feature and r["method"] == method
            ]
            axes[i, 2].plot(
                np.full(3, j), values, "o", color="#167989" if "P1" in method else "#bd6332"
            )
        axes[i, 2].axhline(0.9, color="grey", linestyle="--", linewidth=1)
        axes[i, 2].set(
            xticks=np.arange(4),
            xticklabels=["P1 grid", "P1 native", "B1 grid", "B3 interval"],
            ylabel="Uncalibrated 90% coverage",
            ylim=(0.7, 1),
        )
        axes[i, 2].tick_params(axis="x", rotation=18)
        for ax in axes[i]:
            ax.spines[["top", "right"]].set_visible(False)
            ax.grid(axis="y", alpha=0.2)
    axes[0, 0].set_title("Marginal PIT: averaged over seeds")
    axes[0, 1].set_title("Three seeds on the same objects")
    axes[0, 2].set_title("Quantiles remain distinct from densities")
    fig.suptitle("Phase05 · validation only · 9,017 objects / 8 blocks per seed")
    fig.savefig(out / "validation_density_diagnostics.png", dpi=180)
    plt.close(fig)
    print(
        json.dumps({"status": "success", "output": str(out), "scored_seed_method_rows": len(rows)})
    )


if __name__ == "__main__":
    main()
