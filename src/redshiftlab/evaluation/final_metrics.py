"""Fixed-fit final metrics and paired whole-block uncertainty, including infinity."""

import numpy as np

from redshiftlab.calibration.intervals import ENDPOINTS, QUANTILES
from redshiftlab.errors import RedshiftLabError
from redshiftlab.evaluation.baselines import point_metrics
from redshiftlab.evaluation.density import density_diagnostics, grid_scores


def number(value):
    value = float(value)
    return {
        "value": value if np.isfinite(value) else None,
        "status": (
            "finite"
            if np.isfinite(value)
            else "undefined"
            if np.isnan(value)
            else "positive_infinity"
            if value > 0
            else "negative_infinity"
        ),
    }


def interval(values, blocks, c):
    if blocks < 2:
        return {"status": "unavailable_fewer_than_two_blocks", "blocks": blocks, "interval": None}
    a = np.asarray(values, float)
    if a.shape != (c["bootstrap_replicates"],):
        raise RedshiftLabError("Bootstrap shape mismatch")
    if np.any(np.isnan(a)):
        return {"status": "undefined_extended_difference", "blocks": blocks, "interval": None}
    finite = np.all(np.isfinite(a))
    endpoints = (
        np.quantile(a, [0.025, 0.975])
        if finite
        else np.sort(a)[np.ceil(np.array([0.025, 0.975]) * len(a)).astype(int) - 1]
    )
    return {
        "status": "locked_final_conditional",
        "blocks": blocks,
        "replicates": len(a),
        "seed": c["bootstrap_seed"],
        "interval": [number(v) for v in endpoints],
        "percentile": "linear" if finite else "extended empirical order statistics",
        "warning": "fixed fits/ratios/calibrators; paired skies; seeds are not new skies",
    }


def interval_rows(y, endpoints, prefix=""):
    result = {}
    for j, level in enumerate(ENDPOINTS):
        low, high = endpoints[:, j, 0], endpoints[:, j, 1]
        if np.any(np.isnan(endpoints)) or np.any(low > high):
            raise RedshiftLabError("Invalid frozen interval endpoints")
        result[f"{prefix}coverage_{level}"] = ((y >= low) & (y <= high)).astype(float)
        result[f"{prefix}mean_width_{level}"] = high - low
    return result


def q_intervals(q):
    q = np.sort(q, axis=1)
    return np.stack([q[:, [a, b]] for a, b in ENDPOINTS.values()], axis=1)


def row_scores(y, prediction, edges):
    rows, diagnostics = {}, {}
    if "masses" in prediction:
        diagnostics, a = density_diagnostics(y, prediction["masses"], edges, QUANTILES)
        rows.update({k: a[k] for k in ["crps", "common_density_nll", "bin_mass_nll"]})
        rows.update(interval_rows(y, q_intervals(a["quantiles"])))
    if "raw_quantiles" in prediction:
        q = prediction["raw_quantiles"]
        error = y[:, None] - q
        rows["raw_mean_pinball_loss"] = np.maximum(
            np.array(QUANTILES) * error, (np.array(QUANTILES) - 1) * error
        ).mean(axis=1)
        rows["raw_crossing_fraction"] = np.any(np.diff(q, axis=1) < 0, axis=1).astype(float)
        rows.update(interval_rows(y, q_intervals(q)))
    if "native_quantiles" in prediction:
        rows.update(interval_rows(y, q_intervals(prediction["native_quantiles"]), "native_"))
        rows["native_continuous_nll"] = -prediction["native_log_density"]
        if np.any(~np.isfinite(rows["native_continuous_nll"])):
            raise RedshiftLabError("Nonfinite native P1 likelihood")
    if "intervals" in prediction:
        rows.update(interval_rows(y, prediction["intervals"]))
        rows["group_fallback_fraction"] = prediction["fallback"].astype(float)
        a = prediction["intervals"]
        rows["nonnested_levels_fraction"] = (
            (a[:, 1, 0] > a[:, 0, 0])
            | (a[:, 1, 1] < a[:, 0, 1])
            | (a[:, 2, 0] > a[:, 1, 0])
            | (a[:, 2, 1] < a[:, 1, 1])
        ).astype(float)
    return rows, diagnostics


def means_with_deviations(values):
    result = {k: float(np.mean(v)) for k, v in values.items()}
    for k, value in list(result.items()):
        if "coverage_" in k:
            prefix, level = k.rsplit("coverage_", 1)
            result[prefix + "absolute_coverage_deviation_" + level] = abs(value - int(level) / 100)
    return result


def cohort_scores(y, pred, sky, keep, row_values, c):
    """Nonlinear point and coverage metrics precede seed averaging and pairing."""
    indices = np.flatnonzero(keep)
    blocks = np.unique(sky[indices])
    if not len(indices):
        return {}, {}, 0

    def evaluate(ix):
        p = point_metrics(y[ix], pred["prediction"][ix]) if "prediction" in pred else {}
        return {**p, **means_with_deviations({k: v[ix] for k, v in row_values.items()})}

    metrics = evaluate(indices)
    boot = {k: np.empty(c["bootstrap_replicates"]) for k in metrics} if len(blocks) > 1 else {}
    if boot:
        members = [indices[sky[indices] == b] for b in blocks]
        draws = np.random.default_rng(c["bootstrap_seed"]).integers(
            0, len(blocks), size=(c["bootstrap_replicates"], len(blocks))
        )
        for r, draw in enumerate(draws):
            scores = evaluate(np.concatenate([members[b] for b in draw]))
            for k, v in scores.items():
                boot[k][r] = v
    return metrics, boot, len(blocks)


def score_case(d, pred, data, n):
    y = data["y"]
    edges = np.linspace(*n["support"], n["primary_bins"] + 1)
    rows, diagnostics = row_scores(y, pred, edges)
    records, arrays = [], {}
    for j, (group, keep) in enumerate(data["groups"].items()):
        metrics, boot, blocks = cohort_scores(y, pred, data["sky"], keep, rows, n)
        detail = {}
        if keep.any() and "masses" in pred:
            p = pred["masses"][keep]
            scores = grid_scores(y[keep], p, edges)
            centers = (edges[:-1] + edges[1:]) / 2
            mean = p @ centers
            variance = np.sum(p * (centers[None, :] - mean[:, None]) ** 2, axis=1) + p @ (
                np.diff(edges) ** 2 / 12
            )
            detail = {
                "max_mass_sum_error": float(np.max(np.abs(p.sum(axis=1) - 1))),
                "zero_mass_bins": int((p == 0).sum()),
                "zero_mass_observed_rows": int(np.isinf(scores["common_density_nll"]).sum()),
                "mean_first_bin_mass": float(p[:, 0].mean()),
                "mean_last_bin_mass": float(p[:, -1].mean()),
                "mean_predictive_std_redshift": float(np.sqrt(variance).mean()),
                "pit_grid_counts": np.histogram(
                    scores["pit_continuous_grid"], np.linspace(0, 1, 11)
                )[0].tolist(),
                "pit_randomized_bin_counts": np.histogram(
                    scores["pit_randomized_discrete"], np.linspace(0, 1, 11)
                )[0].tolist(),
            }
            if "pit_native_continuous" in pred:
                detail["pit_native_counts"] = np.histogram(
                    pred["pit_native_continuous"][keep], np.linspace(0, 1, 11)
                )[0].tolist()
        records.append(
            {
                "cohort": group,
                "rows": int(keep.sum()),
                "blocks": blocks,
                "status": "locked_final_test" if keep.any() else "empty",
                "metrics": {k: number(v) for k, v in metrics.items()},
                "uncertainty": {k: interval(boot.get(k), blocks, n) for k in metrics},
                "density_diagnostics": detail,
            }
        )
        arrays.update({f"G{j}_{k}": v for k, v in boot.items()})
    failures = []
    if "prediction" in pred:
        residual = (pred["prediction"] - y) / (1 + y)
        for i in np.argsort(-np.abs(residual), kind="stable")[:5]:
            failures.append(
                {
                    "target_id": int(data["ids"][i]),
                    "z_spec": float(y[i]),
                    "prediction": float(pred["prediction"][i]),
                    "normalized_residual": float(residual[i]),
                }
            )
    return {
        "descriptor": d,
        "records": records,
        "full_density_diagnostics": diagnostics,
        "failure_examples": failures,
    }, arrays
