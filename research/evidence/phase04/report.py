"""Aggregate frozen Phase04 development artifacts; never opens survey labels."""

import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from redshiftlab.provenance import json_bytes

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("artifacts/phase04-review"))
    args = parser.parse_args()
    bundle = ROOT / "artifacts/phase04-baselines-v1"
    selected = json.loads((bundle / "selected.json").read_text())
    candidates = json.loads((bundle / "candidates.json").read_text())
    out = ROOT / args.output
    out.mkdir(exist_ok=False)
    fields = [
        "feature_set",
        "seed",
        "method",
        "train_rows",
        "validation_rows",
        "validation_blocks",
        "median_normalized_bias",
        "mean_normalized_bias",
        "nmad",
        "normalized_rmse",
        "raw_redshift_rmse",
        "catastrophic_fraction_0.15",
        "catastrophic_fraction_0.10",
        "fit_seconds",
        "inference_seconds",
        "validation_loss",
        "settings",
    ]
    with (out / "validation_metrics.csv").open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in selected:
            flat = {**r, **r["metrics"], "settings": json.dumps(r["settings"], sort_keys=True)}
            writer.writerow({k: flat[k] for k in fields})
    summary = []
    for feature in ("F1", "F0"):
        for method in ("B0", "B1", "B2", "B3"):
            rows = [r for r in selected if r["feature_set"] == feature and r["method"] == method]
            all_rows = [
                r for r in candidates if r["feature_set"] == feature and r["method"] == method
            ]
            rmse = [r["metrics"]["normalized_rmse"] for r in rows]
            summary.append(
                {
                    "feature_set": feature,
                    "method": method,
                    "seeds": [r["seed"] for r in rows],
                    "validation_rows_per_seed": 9017,
                    "validation_blocks": 8,
                    "mean_normalized_rmse": float(np.mean(rmse)),
                    "seed_range_normalized_rmse": [min(rmse), max(rmse)],
                    "mean_nmad": float(np.mean([r["metrics"]["nmad"] for r in rows])),
                    "mean_catastrophic_fraction_0.15": float(
                        np.mean([r["metrics"]["catastrophic_fraction_0.15"] for r in rows])
                    ),
                    "total_candidate_fit_seconds": sum(r["fit_seconds"] for r in all_rows),
                    "total_candidate_inference_seconds": sum(
                        r["inference_seconds"] for r in all_rows
                    ),
                    "mean_selected_inference_seconds": float(
                        np.mean([r["inference_seconds"] for r in rows])
                    ),
                    "selected_settings": [r["settings"] for r in rows],
                }
            )
    (out / "summary.json").open("xb").write(
        json_bytes(
            {
                "scope": "Validation only: same 9017 objects/eight blocks for every seed",
                "seed_range_is_not_ci": True,
                "rows": summary,
                "interval_diagnostics": [r for r in selected if r["method"] == "B3"],
            }
        )
    )
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.2), layout="constrained")
    colors = {"F1": "#167989", "F0": "#bd6332"}
    x = np.arange(4)
    for feature, shift in (("F1", -0.13), ("F0", 0.13)):
        rows = [r for r in summary if r["feature_set"] == feature]
        mean = np.array([r["mean_normalized_rmse"] for r in rows])
        low = np.array([r["seed_range_normalized_rmse"][0] for r in rows])
        high = np.array([r["seed_range_normalized_rmse"][1] for r in rows])
        axes[0].errorbar(
            x + shift,
            mean,
            yerr=[mean - low, high - mean],
            fmt="o",
            capsize=4,
            label=feature,
            color=colors[feature],
        )
        axes[1].bar(
            x + shift,
            [r["total_candidate_fit_seconds"] for r in rows],
            width=0.24,
            label=feature,
            color=colors[feature],
        )
    for ax in axes:
        ax.set_xticks(x, ["B0 median", "B1 NN", "B2 point", "B3 quantile"])
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.2)
        ax.legend(frameon=False)
    axes[0].set_ylabel("Normalized RMSE")
    axes[0].set_title("Validation: mean and range of three seeds")
    axes[1].set_ylabel("Seconds, one CPU thread")
    axes[1].set_title("All candidate fitting, three seeds")
    fig.suptitle("DESI DR1/DR9 reference baselines · validation only · 9,017 objects / 8 blocks")
    fig.savefig(out / "validation_accuracy_runtime.png", dpi=180)
    plt.close(fig)
    print(json.dumps({"status": "success", "output": str(out), "selected_rows": len(selected)}))


if __name__ == "__main__":
    main()
