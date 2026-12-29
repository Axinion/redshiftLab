"""Paired spatial statistics for population masses and dimensionless geometric curves."""

import numpy as np

from redshiftlab.cosmology.geometry import efficiency, geometric_metrics
from redshiftlab.cosmology.population import aggregate, mass_metrics


def assess(stats, multiplicities, edges, lens, kernel):
    pop = aggregate(stats, multiplicities)
    metrics = mass_metrics(
        pop["prediction"], pop["reference"], edges, reference_mean=pop["reference_mean"]
    )
    pred = efficiency(pop["prediction"], edges, kernel)
    ref = efficiency(pop["reference"], edges, kernel)
    metrics.update(geometric_metrics(pred, ref, lens))
    metrics["reference_grid_direct_g_max_difference"] = np.max(
        np.abs(ref - pop["direct_g"]), axis=-1
    )
    if "point_mean" in pop:
        metrics["point_actual_mean_z_bias"] = pop["point_mean"] - pop["reference_mean"]
        metrics["point_grid_minus_actual_mean_z"] = (
            metrics["predicted_grid_mean_z"] - pop["point_mean"]
        )
    return metrics, {
        "prediction_g": pred,
        "reference_g": ref,
        "signed_g_residual": pred - ref,
        "direct_reference_g": pop["direct_g"],
        "prediction_mass": pop["prediction"],
        "reference_mass": pop["reference"],
    }


def uncertainty(values, blocks, *, replicates, seed):
    if blocks < 2:
        return {"status": "unavailable_fewer_than_two_blocks", "blocks": blocks, "interval": None}
    return {
        "status": "development_conditional",
        "blocks": blocks,
        "replicates": replicates,
        "seed": seed,
        "interval": np.quantile(values, [0.025, 0.975], axis=0).tolist(),
        "warning": "paired block resampling; fixed models/ratios/calibrators, validation reused",
    }
