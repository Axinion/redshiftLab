"""Compare point histograms and density stacks on the identical validation cohort."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[3]


def main():
    run = ROOT / "artifacts/phase07-population-v2"
    out = ROOT / "artifacts/phase07-review-v2/point_and_stack.png"
    if out.exists():
        raise FileExistsError(out)
    families = json.loads((run / "aggregate.json").read_text())
    with (
        np.load(run / "aggregate_curves.npz", allow_pickle=False) as curves,
        np.load(run / "grids.npz", allow_pickle=False) as grids,
    ):
        edges = grids["edges_150"]
        case = run / "F1_17_random_control_B0_point_histogram/curves.npz"
        with np.load(case, allow_pickle=False) as f:
            reference = f["G0_reference_mass"]
        fig, axes = plt.subplots(1, 2, figsize=(11, 4), constrained_layout=True)
        for ax, condition, method, title in [
            (axes[0], "random_control", "P1", "Random control P1"),
            (axes[1], "moderate", "P1_none", "Moderate-source P1, unweighted"),
        ]:
            ax.stairs(reference / np.diff(edges), edges, label="empirical reference", color="black")
            for representation, label in [
                ("point_histogram", "histogram of frozen medians"),
                ("density_stack", "stacked predictive masses"),
            ]:
                family = f"F1/{condition}/{method}/{representation}"
                row = next(r for r in families if r["cohort"] == "all" and r["family"] == family)
                mass = curves[row["curve_key"] + "_mean_mass"]
                ax.stairs(mass / np.diff(edges), edges, label=label)
            ax.set(
                xlabel="Source redshift",
                ylabel="n(z) per unit redshift",
                title=title,
                xlim=(0.001, 1.5),
            )
            ax.legend(fontsize=8)
        fig.suptitle("Validation: 9017 common objects, three fixed fits, 150-bin representation")
        fig.savefig(out, dpi=160)
        plt.close(fig)
    print(json.dumps({"status": "built", "plot": str(out), "new_value_reads": 0, "model_fits": 0}))


if __name__ == "__main__":
    main()
