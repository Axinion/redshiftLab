"""Prespecified cohort/weight context panels from sealed metrics and earlier freezes."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from redshiftlab.evaluation.final_summary import value
from redshiftlab.models.experiment import write_json
from redshiftlab.models.probabilistic import verify_artifacts

ROOT = Path(__file__).resolve().parents[3]


def read(p):
    return json.loads(p.read_text())


def main():
    r = ROOT
    out = r / "artifacts/phase08-final-v1"
    verify_artifacts(out)
    review = r / "artifacts/phase08-review-v1"
    review.mkdir(exist_ok=False)
    records = read(out / "analysis/aggregate.json")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    groups = [
        "all",
        "magnitude_group:r_bright",
        "magnitude_group:r_faint",
        "missing_wise:True",
        "photsys:N",
        "photsys:S",
    ]
    for cond in ["random_control", "moderate"]:
        for cal in ["uncalibrated", "global", "group"]:
            family = f"F1/{cond}/B3/{cal}"
            xs = []
            covers = []
            widths = []
            for j, g in enumerate(groups):
                rec = next(x for x in records if x["family"] == family and x["cohort"] == g)
                if not rec["rows"]:
                    continue
                xs.append(j)
                covers.append(value(rec["metrics"]["coverage_90"]))
                widths.append(value(rec["metrics"]["mean_width_90"]))
            for ax, vals in zip(axes, [covers, widths], strict=True):
                ax.plot(xs, vals, marker=".", label=cond + "/" + cal)
    for ax, label in zip(axes, ["90% coverage", "90% mean width (redshift)"], strict=True):
        ax.set_xticks(
            range(len(groups)), ["all", "bright", "faint", "missing WISE", "N", "S"], rotation=20
        )
        ax.set_ylabel(label)
        ax.legend(fontsize=6)
    axes[0].axhline(0.9, color="black", ls="--", lw=0.7)
    fig.tight_layout()
    fig.savefig(review / "conditional_interval_diagnostics.png", dpi=160)
    plt.close(fig)
    # Weight histograms/ESS are earlier training diagnostics, never final-test ratio fitting.
    c = read(out / "config.json")["numerical_plan"]
    saved = []
    for feature in c["feature_sets"]:
        for seed in c["seeds"]:
            base = r / c["predictors"] / f"{feature}_{seed}"
            diagnostics = read(base / "ratio_diagnostics.json")
            saved.append({"feature_set": feature, "seed": seed, "diagnostics": diagnostics})
    write_json(review / "frozen_ratio_context.json", saved)
    # Use the saved numeric training ratio outputs exactly as exported in Phase06.
    base = r / c["predictors"] / "F1_17"
    from redshiftlab.calibration.ratios import weight_summary

    frozen = read(r / c["predictors"] / "candidates.json")
    weight_records = []
    with np.load(base / "ratio_outputs.npz", allow_pickle=False) as f:
        fig, axes = plt.subplots(1, 2, figsize=(10, 4))
        for key, cap in [("raw", None), ("cap5", 5), ("cap20", 20)]:
            a, diag = weight_summary(f["source_ratio"], cap)
            saved = next(
                x["weight_diagnostics"]
                for x in frozen
                if x["feature_set"] == "F1" and x["seed"] == 17 and x["variant"] == key
            )
            assert diag == saved
            weight_records.append({"variant": key, **diag})
            axes[0].hist(a, bins=40, histtype="step", label=key)
        axes[0].legend(fontsize=7)
        axes[0].set(
            xlabel="Frozen training ratio weight",
            ylabel="Training rows",
            title="Phase06 context; no final-test weight fitting",
        )
        axes[1].bar(
            [x["variant"] for x in weight_records], [x["ess_fraction"] for x in weight_records]
        )
        axes[1].set(
            ylabel="Training ESS fraction", title="F1 seed17 frozen Phase06 weights", ylim=(0, 1)
        )
        fig.tight_layout()
        fig.savefig(review / "frozen_training_weights.png", dpi=160)
        plt.close(fig)
    write_json(review / "frozen_weight_summaries.json", weight_records)
    print(
        json.dumps(
            {"status": "built", "review": str(review), "test_value_reads": 0, "model_fits": 0}
        )
    )


if __name__ == "__main__":
    main()
