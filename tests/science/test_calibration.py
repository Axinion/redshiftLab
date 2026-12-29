import json

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from redshiftlab.calibration.access import Phase06Access, calibration_labels
from redshiftlab.calibration.intervals import IntervalCalibrator, interval_metrics, rank, threshold
from redshiftlab.calibration.ratios import DomainRatio, odds_ratio, weight_summary
from redshiftlab.errors import PhaseBoundaryError, RedshiftLabError
from redshiftlab.models.density import MixtureDensity
from redshiftlab.provenance import create_bundle, digest


def test_exact_ranks_ties_and_unbounded_outputs(tmp_path):
    assert rank(9, 90) == 9 and rank(18, 95) == 19 and rank(19, 95) == 19
    assert threshold(np.zeros(20), 95)["value"] == 0
    assert threshold(np.ones(18), 95)["status"] == "unbounded_rank"
    y = np.arange(10, dtype=float)
    ids = list(range(1, 11))
    point = np.zeros(10)
    cal = IntervalCalibrator("absolute").fit(y, point, fit_ids=ids, role="calibration")
    bounds, fallback = cal.predict([0.0, 1.0])
    assert np.isneginf(bounds[:, 2, 0]).all() and np.isposinf(bounds[:, 2, 1]).all()
    metrics, _ = interval_metrics([100.0, -100.0], bounds)
    assert metrics["95"]["coverage"] == 1 and metrics["95"]["mean_width"] is None
    assert metrics["95"]["unbounded_rows"] == 2 and not fallback.any()
    cal.save(tmp_path / "cal.json")
    loaded = IntervalCalibrator.load(tmp_path / "cal.json")
    np.testing.assert_array_equal(loaded.predict([0.0, 1.0])[0], bounds)
    with pytest.raises(RedshiftLabError):
        cal.fit(y, point, fit_ids=ids, role="validation")
    bad = json.loads((tmp_path / "cal.json").read_text())
    bad["global"]["90"]["rank"] = 1
    (tmp_path / "bad.json").write_text(json.dumps(bad))
    with pytest.raises(RedshiftLabError):
        IntervalCalibrator.load(tmp_path / "bad.json")


def test_nonnegative_cqr_group_fallback_and_synthetic_coverage():
    rng = np.random.default_rng(1)
    y = rng.normal(size=1000)
    levels = np.array([0.025, 0.05, 0.16, 0.5, 0.84, 0.95, 0.975])
    from scipy.stats import norm

    q = np.tile(norm.ppf(levels), (1000, 1))
    groups = np.where(np.arange(1000) < 500, "r_bright", "r_faint")
    cal = IntervalCalibrator("cqr", grouped=True).fit(
        y, q, fit_ids=list(range(1000)), role="calibration", groups=groups
    )
    query = np.tile(norm.ppf(levels), (10000, 1))
    test = rng.normal(size=10000)
    b, fallback = cal.predict(query, groups=np.repeat("r_bright", 10000))
    coverage = np.mean((test >= b[:, 1, 0]) & (test <= b[:, 1, 1]))
    assert 0.87 < coverage < 0.94
    assert np.all(b[:, 1, 0] <= query[:, 1]) and np.all(b[:, 1, 1] >= query[:, 5])
    assert not fallback.any() and cal.state["groups"]["invalid_r"]["status"] == "global_fallback"
    _, missing = cal.predict(query[:2], groups=["invalid_r", "invalid_r"])
    assert missing.all()
    assert cal.state["groups"]["invalid_r"]["thresholds"] == cal.state["global"]
    cross = query[:2].copy()
    cross[:, [0, 1]] = cross[:, [1, 0]]
    b, _ = cal.predict(cross, groups=["r_bright", "r_bright"])
    assert np.all(b[:, :, 0] <= b[:, :, 1])


def test_prior_correction_crossfit_groups_and_known_gaussian_shift(tmp_path):
    np.testing.assert_allclose(odds_ratio([np.log(0.2 / 0.8)], 0.8, 0.2), [1])
    rng = np.random.default_rng(12)
    source = rng.normal(size=(3000, 1)).astype(np.float32)
    target = rng.normal(1, 1, size=(1800, 1)).astype(np.float32)
    settings = {
        "folds": 3,
        "max_iter": 40,
        "max_leaf_nodes": 15,
        "learning_rate": 0.08,
        "min_samples_leaf": 20,
        "l2_regularization": 1.0,
        "platt_C": 1.0,
        "balanced_effective_priors": [0.5, 0.5],
    }
    estimator = DomainRatio(settings, 17)
    sid = list(range(9007199254740993, 9007199254743993))
    tid = list(range(9007199254750000, 9007199254751800))
    sg = np.arange(3000) % 9
    tg = 100 + np.arange(1800) % 3
    out = estimator.fit(
        source, target, source_ids=sid, target_ids=tid, source_groups=sg, target_groups=tg
    )
    np.testing.assert_array_equal(
        estimator.replay_source(source, out["source_fold"]), out["source_ratio"]
    )
    grid = np.linspace(-1.5, 2, 50, dtype=np.float32).reshape(-1, 1)
    estimated = estimator.predict(grid)
    truth = np.exp(grid[:, 0] - 0.5)
    assert np.mean(np.abs(np.log(estimated) - np.log(truth))) < 0.7
    assert np.corrcoef(np.log(estimated), np.log(truth))[0, 1] > 0.85
    for domain, g in (("source", sg), ("target", tg)):
        folds = out[f"{domain}_fold"]
        assert all(len(set(folds[g == block])) == 1 for block in np.unique(g))
    for record in estimator.state["folds"]:
        assert (
            len({record["holdout_fold"], record["fit_fold"], record["domain_calibration_fold"]})
            == 3
        )
        assert record["export_max_error"] < 1e-12
    estimator.save(tmp_path / "ratio")
    loaded = DomainRatio.load(tmp_path / "ratio")
    np.testing.assert_array_equal(loaded.predict(grid), estimated)
    weights, summary = weight_summary([1, 2, 100], 5)
    assert weights.mean() == pytest.approx(1) and summary["clipped_rows"] == 1
    assert summary["ess"] == pytest.approx(64 / 30)


def test_weighted_density_gradient_and_global_unit_weight_equivalence():
    rng = np.random.default_rng(21)
    x = rng.normal(size=(8, 2)).astype(np.float32)
    y = np.linspace(0.02, 1.4, 8)
    w = np.linspace(0.1, 2, 8)
    model = MixtureDensity(components=3, hidden=(3, 3)).initialize(x, y)
    _, gradient = model.loss_gradient(x, y, l2=0.003, sample_weight=w)
    for key, value in model.arrays.items():
        for ix in np.ndindex(value.shape):
            old = value[ix]
            h = 1e-5
            value[ix] = old + h
            up = model.loss_gradient(x, y, l2=0.003, sample_weight=w, gradient=False)
            value[ix] = old - h
            down = model.loss_gradient(x, y, l2=0.003, sample_weight=w, gradient=False)
            value[ix] = old
            assert gradient[key][ix] == pytest.approx((up - down) / (2 * h), rel=4e-4, abs=2e-7)
    a = MixtureDensity(components=3, hidden=(3, 3))
    b = MixtureDensity(components=3, hidden=(3, 3))
    kwargs = {
        "fit_ids": list(range(8)),
        "role": "train",
        "validation": (x, y),
        "max_epochs": 2,
        "patience": 1,
    }
    a.fit(x, y, **kwargs)
    b.fit(x, y, sample_weight=np.full(8, 5.0), **kwargs)
    for key in a.arrays:
        np.testing.assert_array_equal(a.arrays[key], b.arrays[key])
    assert b.metadata["weighting"]["global_normalization_mean"] == 5.0


def test_calibration_grant_and_threshold_freeze_precede_label_access(tmp_path):
    bundle = tmp_path / "benchmark"
    (bundle / "private").mkdir(parents=True)
    (bundle / "manifest.json").write_bytes(b"{}\n")
    pq.write_table(
        pa.table({"target_id": [1], "z_spec": [0.5]}), bundle / "private/labels_calibration.parquet"
    )
    with pytest.raises(PhaseBoundaryError):
        calibration_labels(bundle)
    stage = tmp_path / "stage"
    stage.mkdir()
    (stage / "manifest.json").write_bytes(b"{}\n")
    freeze = create_bundle(
        tmp_path,
        "synthetic-predictor-freeze",
        {"evidence.json": b"{}\n"},
        {
            "kind": "phase06_predictor_freeze",
            "status": "frozen",
            "predictor_manifest_sha256": digest((stage / "manifest.json").read_bytes()),
            "benchmark_manifest_sha256": digest((bundle / "manifest.json").read_bytes()),
        },
    )
    with Phase06Access("predictors"), pytest.raises(PhaseBoundaryError):
        pq.read_table(bundle / "private/labels_calibration.parquet")
    with Phase06Access("calibration") as access:
        with pytest.raises(PhaseBoundaryError):
            pq.read_table(bundle / "private/labels_validation.parquet")
        with access.calibration_fit(freeze, stage):
            assert calibration_labels(bundle).num_rows == 1
            for role in ("test", "adaptation"):
                with pytest.raises(PhaseBoundaryError):
                    pq.read_table(bundle / f"private/labels_{role}.parquet")
        with pytest.raises(PhaseBoundaryError):
            calibration_labels(bundle)
    assert any(x.get("event") == "predictor_freeze_verified" for x in access.events)
