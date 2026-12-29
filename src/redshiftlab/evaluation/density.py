"""Exact piecewise-uniform density scores, PIT and quantile validation diagnostics."""

import numpy as np

from redshiftlab.errors import RedshiftLabError
from redshiftlab.evaluation.baselines import point_metrics, quantile_metrics
from redshiftlab.probability import unit_probability


def validate_masses(masses, edges, y=None):
    p, e = np.asarray(masses, float), np.asarray(edges, float)
    if (
        e.ndim != 1
        or len(e) < 2
        or not np.all(np.isfinite(e))
        or not np.all(np.diff(e) > 0)
        or p.ndim != 2
        or not len(p)
        or p.shape[1] != len(e) - 1
        or not np.all(np.isfinite(p))
        or np.any(p < 0)
        or not np.allclose(p.sum(axis=1), 1, rtol=0, atol=1e-12)
    ):
        raise RedshiftLabError("Invalid/non-normalized bin probability masses")
    if y is not None:
        y = np.asarray(y, float)
        if (
            y.shape != (len(p),)
            or not np.all(np.isfinite(y))
            or np.any(y < e[0])
            or np.any(y > e[-1])
        ):
            raise RedshiftLabError("Observed label outside declared support or misaligned")
    return p, e


def grid_quantiles(masses, edges, levels):
    p, e = validate_masses(masses, edges)
    q = np.asarray(levels, float)
    if q.ndim != 1 or not np.all((q > 0) & (q < 1)) or not np.all(np.diff(q) > 0):
        raise RedshiftLabError("Invalid increasing quantile levels")
    cdf = np.cumsum(p, axis=1)
    values = []
    for level in q:
        j = np.argmax(cdf >= level, axis=1)
        before = np.where(j > 0, cdf[np.arange(len(p)), np.maximum(j - 1, 0)], 0.0)
        values.append(e[j] + (level - before) / p[np.arange(len(p)), j] * np.diff(e)[j])
    return np.column_stack(values)


def grid_scores(y, masses, edges, *, pit_seed=314159):
    p, e = validate_masses(masses, edges, y)
    y = np.asarray(y, float)
    w = np.diff(e)
    c = np.cumsum(p, axis=1) - p
    j = np.minimum(np.searchsorted(e, y, side="right") - 1, len(w) - 1)
    row = np.arange(len(y))
    t = (y - e[j]) / w[j]
    pit, pit_roundoff = unit_probability(c[row, j] + p[row, j] * t)
    randomized, randomized_roundoff = unit_probability(
        c[row, j] + p[row, j] * np.random.default_rng(pit_seed).random(len(y))
    )
    # Exact integration of the linear CDF, split at the actual label within its bin.
    left = w * (c * c + c * p + p * p / 3)
    right = w * ((1 - c) ** 2 - (1 - c) * p + p * p / 3)
    bin_index = np.arange(len(w))[None, :]
    partial_left = w[j] * (
        c[row, j] ** 2 * t + c[row, j] * p[row, j] * t * t + p[row, j] ** 2 * t**3 / 3
    )
    partial_right = w[j] * (
        (1 - c[row, j]) ** 2 * (1 - t)
        - (1 - c[row, j]) * p[row, j] * (1 - t * t)
        + p[row, j] ** 2 * (1 - t**3) / 3
    )
    crps = (
        np.sum(
            np.where(bin_index < j[:, None], left, 0) + np.where(bin_index > j[:, None], right, 0),
            axis=1,
        )
        + partial_left
        + partial_right
    )
    with np.errstate(divide="ignore"):
        mass_nll = -np.log(p[row, j])
        nll = mass_nll + np.log(w[j])
    if np.any(crps < -1e-13) or not np.all(np.isfinite(crps)):
        raise RedshiftLabError("Invalid CRPS integration")
    return {
        "crps": crps,
        "common_density_nll": nll,
        "bin_mass_nll": mass_nll,
        "pit_continuous_grid": pit,
        "pit_randomized_discrete": randomized,
        "pit_grid_roundoff_mask": pit_roundoff,
        "pit_randomized_roundoff_mask": randomized_roundoff,
    }


def nll_summary(values):
    values = np.asarray(values, float)
    if np.any(np.isnan(values)) or np.any(np.isneginf(values)):
        raise RedshiftLabError("Invalid NLL values")
    infinite = int(np.sum(np.isposinf(values)))
    return {
        "mean": None if infinite else float(np.mean(values)),
        "status": "infinite_zero_mass" if infinite else "finite",
        "infinite_rows": infinite,
    }


def density_diagnostics(y, masses, edges, levels, *, pit_seed=314159):
    p, e = validate_masses(masses, edges, y)
    scores = grid_scores(y, p, e, pit_seed=pit_seed)
    q = grid_quantiles(p, e, levels)
    point = q[:, list(levels).index(0.5)]
    centers = (e[:-1] + e[1:]) / 2
    means = p @ centers
    variances = np.sum(p * (centers[None, :] - means[:, None]) ** 2, axis=1) + p @ (
        np.diff(e) ** 2 / 12
    )
    pit_edges = np.linspace(0, 1, 11)
    summary = {
        **point_metrics(y, point),
        **quantile_metrics(y, q, levels),
        "mean_crps": float(np.mean(scores["crps"])),
        "common_density_nll": nll_summary(scores["common_density_nll"]),
        "bin_mass_nll": nll_summary(scores["bin_mass_nll"]),
        "max_mass_sum_error": float(np.max(np.abs(p.sum(axis=1) - 1))),
        "zero_mass_bins": int(np.sum(p == 0)),
        "mean_first_bin_mass": float(np.mean(p[:, 0])),
        "mean_last_bin_mass": float(np.mean(p[:, -1])),
        "mean_predictive_std_redshift": float(np.mean(np.sqrt(variances))),
        "pit_edges": pit_edges.tolist(),
        "pit_continuous_grid_counts": np.histogram(scores["pit_continuous_grid"], pit_edges)[
            0
        ].tolist(),
        "pit_randomized_discrete_counts": np.histogram(
            scores["pit_randomized_discrete"], pit_edges
        )[0].tolist(),
        "pit_continuous_grid_mean": float(np.mean(scores["pit_continuous_grid"])),
        "pit_grid_roundoff_repairs": int(np.sum(scores["pit_grid_roundoff_mask"])),
        "pit_randomized_roundoff_repairs": int(np.sum(scores["pit_randomized_roundoff_mask"])),
        "pit_convention": "piecewise-uniform continuous CDF; randomized bin-label PIT separate",
        "representation": "normalized bin masses; piecewise-uniform density/CDF; no epsilon",
    }
    return summary, {**scores, "quantiles": q, "prediction": point}


def block_mean_interval(values, groups, *, seed=271828, replicates=200):
    values, groups = np.asarray(values, float), np.asarray(groups)
    if values.shape != groups.shape or not len(values) or not np.all(np.isfinite(values)):
        raise RedshiftLabError("Invalid finite per-object block diagnostic")
    blocks = np.unique(groups)
    if len(blocks) < 2:
        return {
            "status": "unavailable_fewer_than_two_blocks",
            "blocks": len(blocks),
            "interval": None,
        }
    sums = np.array([values[groups == g].sum() for g in blocks])
    counts = np.array([np.sum(groups == g) for g in blocks])
    draws = np.random.default_rng(seed).integers(0, len(blocks), size=(replicates, len(blocks)))
    averages = sums[draws].sum(axis=1) / counts[draws].sum(axis=1)
    return {
        "status": "development_conditional",
        "blocks": len(blocks),
        "replicates": replicates,
        "seed": seed,
        "interval": np.quantile(averages, [0.025, 0.975]).tolist(),
        "warning": "fixed fits; validation reused for selection; seeds not independent skies",
    }
