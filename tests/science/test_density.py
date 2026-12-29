import numpy as np
import pytest
from scipy.integrate import quad
from scipy.stats import truncnorm
from threadpoolctl import threadpool_limits

from redshiftlab.errors import RedshiftLabError
from redshiftlab.evaluation.density import (
    density_diagnostics,
    grid_quantiles,
    grid_scores,
    nll_summary,
    validate_masses,
)
from redshiftlab.models.density import MixtureDensity, normal_interval
from redshiftlab.probability import unit_probability


def test_full_network_truncation_gradients_against_central_differences():
    rng = np.random.default_rng(192)
    x = rng.normal(size=(7, 2)).astype(np.float32)
    y = np.linspace(0.002, 1.49, 7)
    model = MixtureDensity(components=3, hidden=(4, 4)).initialize(x, y)
    with threadpool_limits(limits=1):
        _, analytic = model.loss_gradient(x, y, l2=0.003)
        for key, value in model.arrays.items():
            for ix in np.ndindex(value.shape):
                old = value[ix]
                h = 1e-5
                value[ix] = old + h
                up = model.loss_gradient(x, y, l2=0.003, gradient=False)
                value[ix] = old - h
                down = model.loss_gradient(x, y, l2=0.003, gradient=False)
                value[ix] = old
                assert analytic[key][ix] == pytest.approx((up - down) / (2 * h), rel=3e-4, abs=2e-7)


def trained_small():
    x = np.linspace(-1, 1, 40, dtype=np.float32).reshape(-1, 1)
    y = 0.4 + 0.1 * x[:, 0]
    return (
        MixtureDensity(components=3, hidden=(4, 4)).fit(
            x,
            y,
            fit_ids=list(range(9007199254740993, 9007199254741033)),
            role="train",
            validation=(x, y),
            max_epochs=3,
            patience=2,
        ),
        x,
        y,
    )


def test_pdf_cdf_bin_masses_match_independent_truncnorm_and_safe_state(tmp_path):
    model, x, _ = trained_small()
    x = x[:3]
    logw, mu, sigma, norm = model.parameters(x)
    edges = np.linspace(0.001, 1.5, 151)
    masses = model.predict_distribution(x, edges)
    validate_masses(masses, edges)
    values = np.array([0.001, 0.6, 1.5])
    expected_pdf = np.zeros(3)
    expected_cdf = np.zeros(3)
    expected_mass = np.zeros_like(masses)
    for i in range(3):
        for j in range(model.k):
            a, b = (np.array(model.support) - mu[i, j]) / sigma[i, j]
            rv = truncnorm(a, b, loc=mu[i, j], scale=sigma[i, j])
            weight = np.exp(logw[i, j])
            expected_pdf[i] += weight * rv.pdf(values[i])
            expected_cdf[i] += weight * rv.cdf(values[i])
            expected_mass[i] += weight * np.diff(rv.cdf(edges))
    np.testing.assert_allclose(
        np.exp(model.log_prob(x, values)), expected_pdf, rtol=1e-12, atol=1e-14
    )
    np.testing.assert_allclose(model.cdf(x, values)[:, 0], expected_cdf, atol=1e-14)
    np.testing.assert_allclose(masses, expected_mass, atol=1e-14)
    q = model.predict_quantiles(x, [0.05, 0.5, 0.95])
    np.testing.assert_allclose(model.cdf(x, q), np.tile([0.05, 0.5, 0.95], (3, 1)), atol=1e-10)
    assert np.all(model.cdf(x, np.array([-0.1, 2, 2]))[:, 0] == [0, 1, 1])
    assert np.all(norm > 0.49)
    model.save(tmp_path / "model")
    loaded = MixtureDensity.load(tmp_path / "model")
    np.testing.assert_array_equal(loaded.predict_distribution(x, edges), masses)
    path = tmp_path / "model/state.npz"
    path.write_bytes(path.read_bytes() + b"changed")
    with pytest.raises(RedshiftLabError, match="integrity"):
        MixtureDensity.load(tmp_path / "model")
    assert normal_interval(np.array([8.0]), np.array([9.0]))[0] > 0


def test_crps_known_uniform_limits_and_independent_quadrature():
    p = np.array([[1.0], [1.0], [1.0]])
    scores = grid_scores([0, 0.5, 1], p, [0, 1])
    np.testing.assert_allclose(scores["crps"], [1 / 3, 1 / 12, 1 / 3], atol=1e-14)
    edges = np.array([0.001, 0.2, 0.8, 1.5])
    prob = np.array([[0.2, 0, 0.8]])
    y = 0.6
    c = np.r_[0, np.cumsum(prob[0])]

    def integrand(t):
        j = min(np.searchsorted(edges, t, side="right") - 1, 2)
        f = c[j] + prob[0, j] * (t - edges[j]) / (edges[j + 1] - edges[j])
        return (f - (t >= y)) ** 2

    actual = grid_scores([y], prob, edges)
    assert actual["crps"][0] == pytest.approx(
        quad(integrand, edges[0], edges[-1], points=[0.2, 0.6, 0.8])[0], abs=1e-12
    )
    assert nll_summary(actual["common_density_nll"]) == {
        "mean": None,
        "status": "infinite_zero_mass",
        "infinite_rows": 1,
    }
    with pytest.raises(RedshiftLabError, match="support"):
        grid_scores([1.6], prob, edges)
    with pytest.raises(RedshiftLabError, match="normalized"):
        validate_masses([[0.2, 0.3]], [0, 0.5, 1])
    np.testing.assert_allclose(
        grid_quantiles([[0.5, 0, 0.5]], [0, 0.2, 0.8, 1], [0.25, 0.75]), [[0.1, 0.9]]
    )


def test_determinism_conditional_bimodal_learning_and_closed_fit_role():
    rng = np.random.default_rng(81)
    x = rng.uniform(-1, 1, size=(600, 1)).astype(np.float32)
    y = np.where(rng.random(600) < 0.5, 0.3 + 0.06 * x[:, 0], 1.0 + 0.06 * x[:, 0]) + rng.normal(
        0, 0.025, 600
    )
    xt, xv = x[:500], x[500:]
    yt, yv = y[:500], y[500:]
    model = MixtureDensity(components=2, hidden=(16, 16), seed=43)
    model.initialize(xt, yt)
    initial = model.loss_gradient(xv, yv, gradient=False)
    kwargs = {
        "fit_ids": list(range(500)),
        "role": "train",
        "validation": (xv, yv),
        "max_epochs": 60,
        "patience": 10,
        "learning_rate": 0.003,
    }
    model.fit(xt, yt, **kwargs)
    assert model.metadata["best_validation_native_nll"] < initial - 0.2
    grid = np.linspace(0.001, 1.5, 151)
    p = model.predict_distribution(np.array([[0.0]], dtype=np.float32), grid)[0]
    assert p[30] > p[65] and p[100] > p[65]
    a = MixtureDensity(components=2, hidden=(4, 4), seed=17)
    b = MixtureDensity(components=2, hidden=(4, 4), seed=17)
    kwargs.update(max_epochs=2, patience=1)
    a.fit(xt, yt, **kwargs)
    b.fit(xt, yt, **kwargs)
    for key in a.arrays:
        np.testing.assert_array_equal(a.arrays[key], b.arrays[key])
    with pytest.raises(RedshiftLabError, match="train role"):
        a.fit(xt, yt, fit_ids=list(range(500)), role="test", validation=(xv, yv))
    summary, _ = density_diagnostics(
        yv, model.predict_distribution(xv, grid), grid, [0.025, 0.05, 0.16, 0.5, 0.84, 0.95, 0.975]
    )
    assert summary["raw_crossing_fraction"] == 0


def test_roundoff_saturated_cdf_keeps_every_histogram_observation():
    p = np.array([[0.2, 0.8 + 4e-16, 0.0]])
    summary, arrays = density_diagnostics(
        [2.5], p, [0, 1, 2, 3], [0.025, 0.05, 0.16, 0.5, 0.84, 0.95, 0.975]
    )
    assert arrays["pit_continuous_grid"][0] == 1
    assert summary["pit_grid_roundoff_repairs"] == 1
    assert sum(summary["pit_continuous_grid_counts"]) == 1
    assert summary["common_density_nll"]["status"] == "infinite_zero_mass"
    values, mask = unit_probability([-1e-16, 1 + 4e-16])
    np.testing.assert_array_equal(values, [0, 1])
    assert mask.all()
    with pytest.raises(RedshiftLabError, match="beyond roundoff"):
        unit_probability([1.001])
