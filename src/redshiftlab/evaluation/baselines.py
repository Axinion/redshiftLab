"""Explicit point/quantile metrics and the NN replication's validation risk."""

import numpy as np

from redshiftlab.errors import RedshiftLabError


def aligned(y, prediction):
    y, prediction = np.asarray(y, float), np.asarray(prediction, float)
    if y.ndim != 1 or not y.size or prediction.shape != y.shape:
        raise RedshiftLabError("Nonempty aligned prediction/label vectors required")
    if not np.all(np.isfinite(y)) or not np.all(np.isfinite(prediction)) or np.any(y <= -1):
        raise RedshiftLabError("Nonfinite prediction/label or invalid residual denominator")
    return y, prediction


def point_metrics(y, prediction):
    y, prediction = aligned(y, prediction)
    residual = (prediction - y) / (1 + y)
    median = np.median(residual)
    return {
        "median_normalized_bias": float(median),
        "mean_normalized_bias": float(np.mean(residual)),
        "nmad": float(1.4826 * np.median(np.abs(residual - median))),
        "normalized_rmse": float(np.sqrt(np.mean(residual**2))),
        "raw_redshift_rmse": float(np.sqrt(np.mean((prediction - y) ** 2))),
        "catastrophic_fraction_0.15": float(np.mean(np.abs(residual) > 0.15)),
        "catastrophic_fraction_0.10": float(np.mean(np.abs(residual) > 0.10)),
    }


def quantile_metrics(y, raw, levels):
    y = np.asarray(y, float)
    raw, levels = np.asarray(raw, float), np.asarray(levels, float)
    if raw.shape != (len(y), len(levels)) or not len(y) or not np.all(np.isfinite(raw)):
        raise RedshiftLabError("Invalid quantile predictions")
    if not np.all(np.diff(levels) > 0) or levels[0] <= 0 or levels[-1] >= 1:
        raise RedshiftLabError("Quantile levels must increase inside (0,1)")
    aligned(y, raw[:, 0])
    error = y[:, None] - raw
    repaired = np.sort(raw, axis=1)
    result = {
        "raw_mean_pinball_loss": float(np.mean(np.maximum(levels * error, (levels - 1) * error))),
        "raw_crossing_fraction": float(np.mean(np.any(np.diff(raw, axis=1) < 0, axis=1))),
        "repair": "ascending rearrangement per object; no support clipping",
    }
    for coverage, lo, hi in ((68, 0.16, 0.84), (90, 0.05, 0.95), (95, 0.025, 0.975)):
        a, b = [np.flatnonzero(np.isclose(levels, q, rtol=0, atol=1e-12)) for q in (lo, hi)]
        if len(a) != 1 or len(b) != 1:
            raise RedshiftLabError("Missing interval quantile endpoints")
        low, high = repaired[:, a[0]], repaired[:, b[0]]
        result[f"coverage_{coverage}"] = float(np.mean((y >= low) & (y <= high)))
        result[f"mean_width_{coverage}"] = float(np.mean(high - low))
    return result


def histogram_risk(y, masses, edges):
    """Paper Eq.7: integrated squared error risk, without the unknown constant."""
    y, masses, edges = np.asarray(y, float), np.asarray(masses, float), np.asarray(edges, float)
    if (
        edges.ndim != 1
        or len(edges) < 2
        or not np.all(np.isfinite(edges))
        or np.any(np.diff(edges) <= 0)
        or masses.shape != (len(y), len(edges) - 1)
        or not len(y)
        or not np.all(np.isfinite(y))
        or not np.all(np.isfinite(masses))
        or np.any(masses < 0)
        or not np.allclose(masses.sum(axis=1), 1, atol=1e-12)
        or np.any(y < edges[0])
        or np.any(y > edges[-1])
    ):
        raise RedshiftLabError("Invalid normalized histogram/support")
    bins = np.minimum(np.searchsorted(edges, y, side="right") - 1, len(edges) - 2)
    widths = np.diff(edges)
    return float(
        np.mean(
            np.sum(masses**2 / widths, axis=1) - 2 * masses[np.arange(len(y)), bins] / widths[bins]
        )
    )


def paired_block_summary(y, predictions, groups, *, seed, replicates):
    """Conditional paired RMSE differences; no object-iid or retraining inference."""
    groups = np.asarray(groups)
    blocks = np.unique(groups)
    if len(groups) != len(y) or len(blocks) < 2 or replicates < 1:
        raise RedshiftLabError("At least two aligned validation blocks required")
    for pred in predictions.values():
        aligned(y, pred)
    rng = np.random.default_rng(seed)
    index = {g: np.flatnonzero(groups == g) for g in blocks}
    samples = {name: [] for name in predictions if name != "B0"}
    for _ in range(replicates):
        ids = np.concatenate([index[g] for g in rng.choice(blocks, len(blocks), replace=True)])
        base = point_metrics(np.asarray(y)[ids], predictions["B0"][ids])["normalized_rmse"]
        for name in samples:
            score = point_metrics(np.asarray(y)[ids], predictions[name][ids])["normalized_rmse"]
            samples[name].append(score - base)
    return {
        "blocks": len(blocks),
        "replicates": replicates,
        "seed": seed,
        "estimand": "validation normalized RMSE minus B0; conditional on selected fits",
        "selection_warning": "Same validation selected settings; development intervals only",
        "paired_percentile_95": {
            name: np.quantile(values, [0.025, 0.975]).tolist() for name, values in samples.items()
        },
    }
