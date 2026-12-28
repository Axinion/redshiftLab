import json

import numpy as np
import pytest
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

from redshiftlab.errors import RedshiftLabError
from redshiftlab.evaluation.baselines import (
    histogram_risk,
    paired_block_summary,
    point_metrics,
    quantile_metrics,
)
from redshiftlab.models.baselines import Baseline


def test_point_metrics_perfect_constant_and_known_bias():
    y = np.array([0.1, 0.2, 0.5, 1.0])
    assert all(v == 0 for v in point_metrics(y, y).values())
    prediction = y + 0.2 * (1 + y)
    metrics = point_metrics(y, prediction)
    assert metrics["normalized_rmse"] == pytest.approx(0.2)
    assert metrics["mean_normalized_bias"] == pytest.approx(0.2)
    assert metrics["nmad"] == pytest.approx(0)
    assert metrics["catastrophic_fraction_0.15"] == 1
    for bad in (np.full(4, np.nan), np.zeros(3)):
        with pytest.raises(RedshiftLabError):
            point_metrics(y, bad)


def test_neighbors_equal_hand_histogram_support_and_safe_roundtrip(tmp_path):
    x = np.array([[0], [1], [3], [9]], dtype=np.float32)
    y = np.array([0, 0.5, 1.0, 1.0])
    model = Baseline("B1", settings={"k": 2}, edges=[0, 0.5, 1], batch_rows=1)
    model.fit(x, y, fit_ids=[9007199254740993 + i for i in range(4)], role="train")
    masses = model.predict_distribution([[0.1], [8.0]])
    np.testing.assert_array_equal(masses, [[0.5, 0.5], [0, 1]])
    np.testing.assert_allclose(model.predict_point([[0.1], [8]]), [0.5, 0.75])
    assert histogram_risk([0, 1], masses, [0, 0.5, 1]) == pytest.approx(-1.5)
    model.save(tmp_path / "nn")
    restored = Baseline.load(tmp_path / "nn")
    np.testing.assert_array_equal(restored.predict_distribution([[0.1], [8.0]]), masses)
    with pytest.raises(RedshiftLabError, match="support"):
        histogram_risk([1.01], [[0.5, 0.5]], [0, 0.5, 1])
    with pytest.raises(RedshiftLabError):
        Baseline("B1", settings={"k": 5}).fit(x, y, fit_ids=[1, 2, 3, 4], role="train")


@pytest.mark.parametrize("method", ["B0", "B2", "B3"])
def test_portable_numeric_predictions_agree_with_independent_sklearn(tmp_path, method):
    rng = np.random.default_rng(14)
    x = rng.normal(size=(120, 3)).astype(np.float32)
    y = 0.4 + 0.08 * x[:, 0] + 0.02 * x[:, 1] ** 2
    query = rng.normal(size=(40, 3)).astype(np.float32)
    settings = (
        {
            "max_iter": 5,
            "max_leaf_nodes": 7,
            "min_samples_leaf": 5,
            "learning_rate": 0.1,
            "l2_regularization": 1.0,
        }
        if method != "B0"
        else {}
    )
    if method == "B3":
        settings["quantiles"] = [0.025, 0.05, 0.16, 0.5, 0.84, 0.95, 0.975]
    model = Baseline(method, settings=settings).fit(x, y, fit_ids=list(range(1, 121)), role="train")
    if method == "B0":
        np.testing.assert_allclose(model.predict_point(query), np.median(y))
    else:
        for j, q in enumerate(settings.get("quantiles", [None])):
            params = {k: v for k, v in settings.items() if k != "quantiles"}
            with threadpool_limits(limits=1):
                reference = HistGradientBoostingRegressor(
                    loss="quantile" if q else "squared_error",
                    quantile=q,
                    early_stopping=False,
                    categorical_features=None,
                    random_state=17,
                    **params,
                ).fit(x, y)
                expected = reference.predict(query)
            actual = (
                model.predict_point(query)
                if method == "B2"
                else model.predict_quantiles(query, repair=False)[:, j]
            )
            np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-12)
    model.save(tmp_path / method)
    loaded = Baseline.load(tmp_path / method)
    np.testing.assert_array_equal(loaded.predict_point(query), model.predict_point(query))
    with pytest.raises(RedshiftLabError):
        model.predict_distribution(query)
    with pytest.raises(RedshiftLabError, match="train role"):
        model.fit(x, y, fit_ids=list(range(1, 121)), role="validation")
    path = tmp_path / method / "model.json"
    meta = json.loads(path.read_text())
    meta["state_sha256"] = "0" * 64
    path.write_text(json.dumps(meta))
    with pytest.raises(RedshiftLabError, match="integrity"):
        Baseline.load(tmp_path / method)


def test_crossing_repair_and_block_pairing():
    levels = [0.025, 0.05, 0.16, 0.5, 0.84, 0.95, 0.975]
    raw = np.array([[0.1, 0.4, 0.3, 0.5, 0.6, 0.9, 0.8]])
    metrics = quantile_metrics([0.5], raw, levels)
    assert metrics["raw_crossing_fraction"] == 1
    assert metrics["coverage_90"] == 1
    assert metrics["mean_width_90"] == pytest.approx(0.5)
    y = np.arange(10) / 20 + 0.01
    predictions = {"B0": y + 0.1, "B1": y + 0.1}
    summary = paired_block_summary(y, predictions, [0] * 5 + [1] * 5, seed=17, replicates=20)
    assert summary["paired_percentile_95"]["B1"] == [0, 0]
    with pytest.raises(RedshiftLabError):
        paired_block_summary(y, predictions, [0] * 10, seed=17, replicates=20)
