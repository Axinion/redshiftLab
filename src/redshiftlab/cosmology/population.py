"""Probability masses, exact piecewise-uniform population metrics, and sufficient statistics."""

import numpy as np

from redshiftlab.errors import RedshiftLabError


def edges_array(edges):
    e = np.asarray(edges, float)
    if e.ndim != 1 or len(e) < 2 or not np.all(np.isfinite(e)) or np.any(np.diff(e) <= 0):
        raise RedshiftLabError("Finite increasing population bin edges required")
    return e


def masses_array(masses, edges):
    e, p = edges_array(edges), np.asarray(masses, float)
    if (
        p.ndim < 1
        or p.shape[-1] != len(e) - 1
        or not p.size
        or not np.all(np.isfinite(p))
        or np.any(p < 0)
        or not np.allclose(p.sum(axis=-1), 1, atol=1e-12, rtol=0)
    ):
        raise RedshiftLabError("Normalized nonnegative population bin masses required")
    return p


def population_weights(n, weights=None):
    w = np.ones(n) if weights is None else np.asarray(weights, float)
    if w.shape != (n,) or not n or not np.all(np.isfinite(w)) or np.any(w < 0) or w.sum() <= 0:
        raise RedshiftLabError("Aligned finite nonnegative population weights required")
    return w


def histogram(values, edges, weights=None):
    e, z = edges_array(edges), np.asarray(values, float)
    if (
        z.ndim != 1
        or not len(z)
        or not np.all(np.isfinite(z))
        or np.any(z < e[0])
        or np.any(z > e[-1])
    ):
        raise RedshiftLabError("Population values outside shared support or invalid; no clipping")
    w = population_weights(len(z), weights)
    return np.histogram(z, bins=e, weights=w)[0] / w.sum()


def stack(masses, edges, weights=None):
    p = masses_array(masses, edges)
    if p.ndim != 2:
        raise RedshiftLabError("Stacking requires object-by-bin probability masses")
    w = population_weights(len(p), weights)
    return np.sum(p * w[:, None], axis=0) / w.sum()


def absolute_linear_integral(left, right, width):
    """Integral of |linear interpolant|, including a sign crossing inside each interval."""
    a, b = np.asarray(left, float), np.asarray(right, float)
    denom = 2 * (np.abs(a) + np.abs(b))
    crossed = np.divide(a * a + b * b, denom, out=np.zeros_like(a + b), where=denom > 0)
    return np.asarray(width) * np.where(a * b < 0, crossed, (np.abs(a) + np.abs(b)) / 2)


def mass_metrics(prediction, reference, edges, *, reference_mean):
    """W1 and density IAD use the shared piecewise-uniform representation; bias uses true mean."""
    e = edges_array(edges)
    p, q = masses_array(prediction, e), masses_array(reference, e)
    if p.shape != q.shape:
        raise RedshiftLabError("Population metrics require identical eligible population and grid")
    mean = np.asarray(reference_mean, float)
    if mean.shape != p.shape[:-1] or not np.all(np.isfinite(mean)):
        raise RedshiftLabError("Aligned actual reference-redshift mean required")
    center = (e[:-1] + e[1:]) / 2
    delta = p - q
    end = np.cumsum(delta, axis=-1)
    start = np.concatenate([np.zeros_like(end[..., :1]), end[..., :-1]], axis=-1)
    bias = np.sum(p * center, axis=-1) - mean
    return {
        "signed_mean_z_bias": bias,
        "absolute_mean_z_bias": np.abs(bias),
        "grid_reference_mean_z": np.sum(q * center, axis=-1),
        "predicted_grid_mean_z": np.sum(p * center, axis=-1),
        "reference_actual_mean_z": mean,
        "reference_grid_minus_actual_mean_z": np.sum(q * center, axis=-1) - mean,
        "wasserstein_1": np.sum(absolute_linear_integral(start, end, np.diff(e)), axis=-1),
        "integrated_absolute_density_difference": np.sum(np.abs(delta), axis=-1),
    }


def refined_uniform(masses, edges, factor):
    """Exact subdivision of a fixed piecewise-uniform density, not native model reevaluation."""
    p = masses_array(masses, edges)
    if type(factor) is not int or not 1 <= factor <= 4:
        raise RedshiftLabError("Bounded integer density subdivision required")
    e = edges_array(edges)
    new = np.concatenate(
        [np.linspace(a, b, factor + 1)[:-1] for a, b in zip(e[:-1], e[1:], strict=True)] + [e[-1:]]
    )
    return np.repeat(p / factor, factor, axis=-1), new


def sufficient_statistics(y, prediction, edges, sky, geometry, lens, weights=None, point=None):
    """Per-block sums preserve object weighting; never treat seeds as independent objects."""
    y, sky = np.asarray(y, float), np.asarray(sky)
    p = masses_array(prediction, edges)
    if p.ndim != 2 or len(p) != len(y) or sky.shape != y.shape:
        raise RedshiftLabError("Aligned population rows and sky blocks required")
    histogram(y, edges)  # Validate every label, including rows assigned zero population weight.
    w = population_weights(len(y), weights)
    blocks = np.unique(sky)
    direct = geometry.kernel(y, lens).T
    stats = {k: [] for k in ("weight", "reference", "prediction", "reference_z_sum", "direct_g")}
    if point is not None:
        point = np.asarray(point, float)
        if point.shape != y.shape:
            raise RedshiftLabError("Aligned point predictions required")
        histogram(point, edges)
        stats["point_z_sum"] = []
    for block in blocks:
        keep = sky == block
        wk = w[keep]
        stats["weight"].append(wk.sum())
        stats["reference"].append(np.histogram(y[keep], edges, weights=wk)[0])
        stats["prediction"].append(np.sum(p[keep] * wk[:, None], axis=0))
        stats["reference_z_sum"].append(np.sum(y[keep] * wk))
        stats["direct_g"].append(np.sum(direct[keep] * wk[:, None], axis=0))
        if point is not None:
            stats["point_z_sum"].append(np.sum(point[keep] * wk))
    return {"blocks": blocks, **{k: np.asarray(v) for k, v in stats.items()}}


def aggregate(stats, multiplicities):
    a = np.asarray(multiplicities)
    if a.ndim != 2 or a.shape[1] != len(stats["blocks"]) or np.any(a < 0):
        raise RedshiftLabError("Aligned nonnegative whole-block multiplicities required")
    total = a @ stats["weight"]
    if np.any(total <= 0):
        raise RedshiftLabError("Empty population in resampled blocks")
    result = {
        "reference": (a @ stats["reference"]) / total[:, None],
        "prediction": (a @ stats["prediction"]) / total[:, None],
        "reference_mean": (a @ stats["reference_z_sum"]) / total,
        "direct_g": (a @ stats["direct_g"]) / total[:, None],
    }
    if "point_z_sum" in stats:
        result["point_mean"] = (a @ stats["point_z_sum"]) / total
    return result


def bootstrap_multiplicities(blocks, replicates, seed):
    if blocks < 2:
        return None
    draws = np.random.default_rng(seed).integers(0, blocks, size=(replicates, blocks))
    return np.stack([np.sum(draws == b, axis=1) for b in range(blocks)], axis=1)
