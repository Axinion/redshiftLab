"""Small independent final-score/access conventions, not scientific findings."""

import numpy as np

from redshiftlab.evaluation.baselines import point_metrics
from redshiftlab.evaluation.final_metrics import cohort_scores, interval, row_scores


def test_exact_nonlinear_paired_block_metrics():
    y = np.array([0.1, 0.2, 0.7, 0.9])
    p = {"prediction": np.array([0.3, 0.4, 0.5, 0.6])}
    sky = np.array([0, 0, 1, 1])
    c = {"bootstrap_seed": 271828, "bootstrap_replicates": 8}
    rows = {"coverage_90": np.array([1.0, 1.0, 0.0, 0.0])}
    metrics, boot, blocks = cohort_scores(y, p, sky, np.ones(4, bool), rows, c)
    assert blocks == 2 and metrics["absolute_coverage_deviation_90"] == 0.4
    draws = np.random.default_rng(c["bootstrap_seed"]).integers(0, 2, size=(8, 2))
    for j, draw in enumerate(draws):
        ix = np.concatenate([np.flatnonzero(sky == b) for b in draw])
        for k, v in point_metrics(y[ix], p["prediction"][ix]).items():
            assert boot[k][j] == v
        assert boot["absolute_coverage_deviation_90"][j] == abs(
            rows["coverage_90"][ix].mean() - 0.9
        )


def test_zero_mass_nll_and_extended_uncertainty_are_not_dropped():
    y = np.array([0.1, 0.9])
    p = {"prediction": np.array([0.2, 0.8]), "masses": np.array([[0.0, 1.0], [1.0, 0.0]])}
    rows, detail = row_scores(y, p, np.array([0.0, 0.5, 1.0]))
    assert np.all(np.isposinf(rows["common_density_nll"]))
    assert detail["common_density_nll"]["status"] == "infinite_zero_mass"
    c = {"bootstrap_replicates": 4, "bootstrap_seed": 1}
    ci = interval(np.array([0.0, 1.0, np.inf, np.inf]), 2, c)
    assert ci["interval"][1]["status"] == "positive_infinity"
    assert ci["percentile"] == "extended empirical order statistics"
    assert interval(None, 1, c)["status"] == "unavailable_fewer_than_two_blocks"
    assert interval(np.full(4, np.nan), 2, c)["status"] == "undefined_extended_difference"
