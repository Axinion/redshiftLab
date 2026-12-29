import numpy as np
import pyarrow.parquet as pq
import pytest
from astropy.constants import c
from scipy.integrate import quad

from redshiftlab.cosmology.access import PopulationAccess
from redshiftlab.cosmology.diagnostics import assess
from redshiftlab.cosmology.geometry import Geometry, efficiency, geometric_metrics
from redshiftlab.cosmology.inputs import load_plan, point_masses
from redshiftlab.cosmology.population import (
    absolute_linear_integral,
    aggregate,
    bootstrap_multiplicities,
    histogram,
    mass_metrics,
    refined_uniform,
    stack,
    sufficient_statistics,
)
from redshiftlab.errors import PhaseBoundaryError, RedshiftLabError


def test_population_normalization_weights_and_exact_w1_crossings():
    e = np.arange(4.0)
    p, q = np.array([0.05, 0.9, 0.05]), np.array([0.35, 0.3, 0.35])
    m = mass_metrics(p, q, e, reference_mean=np.asarray(1.5))
    assert m["wasserstein_1"] == pytest.approx(0.45)
    assert m["integrated_absolute_density_difference"] == pytest.approx(1.2)
    assert m["signed_mean_z_bias"] == pytest.approx(0)
    assert absolute_linear_integral(np.array([1.0]), np.array([-1.0]), 1)[0] == 0.5
    z = np.array([0.1, 1.2, 3.0])
    w = np.array([2.0, 1.0, 3.0])
    ref = histogram(z, e, w)
    onehot = point_masses(z, e)
    np.testing.assert_allclose(stack(onehot, e, w), ref)
    assert ref.sum() == pytest.approx(1)
    perfect = mass_metrics(ref, ref, e, reference_mean=np.asarray(np.average(z, weights=w)))
    assert perfect["wasserstein_1"] == 0 and perfect["integrated_absolute_density_difference"] == 0
    # Grid quantization differs from actual means even with perfect reference bins.
    assert perfect["signed_mean_z_bias"] == pytest.approx(
        ref @ np.array([0.5, 1.5, 2.5]) - np.average(z, weights=w)
    )
    unequal = np.array([0.0, 0.3, 1.2, 3.0])
    fine, fe = refined_uniform(p, unequal, 4)
    fm = mass_metrics(
        fine,
        refined_uniform(q, unequal, 4)[0],
        fe,
        reference_mean=np.asarray(q @ ((unequal[:-1] + unequal[1:]) / 2)),
    )
    coarse = mass_metrics(p, q, unequal, reference_mean=np.asarray(1.5))
    assert fm["wasserstein_1"] == pytest.approx(coarse["wasserstein_1"])
    assert fm["integrated_absolute_density_difference"] == pytest.approx(
        coarse["integrated_absolute_density_difference"]
    )
    for invalid in ([0.0, 3.01], [np.nan], [0.2, np.inf]):
        with pytest.raises(RedshiftLabError):
            histogram(invalid, e)
    with pytest.raises(RedshiftLabError):
        stack(np.array([[0.1, 0.1, 0.1]]), e)
    with pytest.raises(RedshiftLabError):
        histogram(z, e, [-1, 1, 1])


def test_geometric_delta_foreground_units_radiation_and_independent_distance():
    g = Geometry()
    zl = np.array([0.0, 0.1, 0.3, 0.5, 0.8, 1.0])
    zs = np.array([0.0, 0.5])
    k = g.kernel(zs, zl)
    assert np.all(k[:, 0] == 0) and k[0, 1] == 1 and np.all(k[zl >= 0.5, 1] == 0)
    assert np.all(np.diff(k[:, 1]) <= 0)
    chi_s = g.cosmology.comoving_distance(0.5).value
    chi_l = g.cosmology.comoving_distance(0.1).value
    assert k[1, 1] == pytest.approx((chi_s - chi_l) / chi_s)
    da = g.cosmology.angular_diameter_distance(0.1, 0.5) / g.cosmology.angular_diameter_distance(
        0.5
    )
    assert da.value == pytest.approx(k[1, 1], abs=1e-13)
    integral = quad(lambda z: 1 / np.sqrt(0.3 * (1 + z) ** 3 + 0.7), 0, 0.5, epsabs=1e-13)[0]
    assert chi_s == pytest.approx(c.to_value("km/s") / 70 * integral, rel=1e-12)
    np.testing.assert_allclose(Geometry(90).kernel(zs, zl), k, rtol=0, atol=2e-15)
    meta = g.metadata()
    assert meta["Tcmb0_K"] == meta["Ogamma0"] == meta["Onu0"] == meta["Ok0"] == 0
    assert meta["Ode0"] == pytest.approx(0.7) and meta["m_nu"] is None
    assert meta["distance_unit"] == "Mpc" and meta["efficiency_unit"] == "dimensionless"


def test_geometric_bin_quadrature_resolution_bound_and_lens_crossing():
    g = Geometry()
    e = np.array([0.0, 0.2, 0.7, 1.5])
    lens = np.array([0.0, 0.05, 0.15, 0.3, 0.8, 1.5])
    kernel = g.grid_kernel(e, lens, 8)
    fine = g.grid_kernel(e, lens, 16)
    # Deliberately broad bins expose fixed-order error; no universal accuracy is promised.
    assert np.max(np.abs(kernel - fine)) > 1e-10
    np.testing.assert_allclose(fine, g.grid_kernel(e, lens, 32), atol=1e-10, rtol=0)
    production = np.linspace(0.001, 1.5, 151)
    np.testing.assert_allclose(
        g.grid_kernel(production, lens, 8), g.grid_kernel(production, lens, 16), atol=1e-10, rtol=0
    )
    # Independent integration explicitly splits at the lens; verifies density/bin-width factor.
    independent = quad(lambda z: g.kernel([z], [0.15])[0, 0], 0.15, 0.2, epsabs=1e-12)[0] / 0.2
    assert kernel[2, 0] == pytest.approx(independent, abs=1e-11)
    mass = np.array([0.2, 0.3, 0.5])
    curve = efficiency(mass, e, fine)
    assert curve[0] == pytest.approx(1) and curve[-1] == 0 and np.all(np.diff(curve) <= 0)
    fg, fe = refined_uniform(mass, e, 4)
    np.testing.assert_allclose(
        efficiency(fg, fe, g.grid_kernel(fe, lens, 16)), curve, atol=1e-10, rtol=0
    )
    z = np.array([0.01, 0.199, 0.201, 0.69, 1.49])
    ref = histogram(z, e)
    direct = g.kernel(z, lens).mean(axis=1)
    assert np.all(
        np.abs(efficiency(ref, e, kernel) - direct) <= ref @ g.bin_span(e, lens).T + 1e-12
    )
    # Exact integral of a linear signed residual, not trapz(abs(residual)).
    m = geometric_metrics(np.array([0.8, 0.1]), np.array([0.2, 0.7]), np.array([0.0, 1.0]))
    assert m["geometric_integrated_absolute_error"] == pytest.approx(0.3)


def test_spatial_sums_paired_bootstrap_and_finite_population_identity():
    y = np.array([0.1, 0.2, 0.4, 0.9])
    e = np.linspace(0, 1, 11)
    sky = np.array([10, 10, 10, 99])
    geom = Geometry()
    lens = np.linspace(0.05, 0.8, 4)
    p = point_masses(y, e)
    stats = sufficient_statistics(y, p, e, sky, geom, lens, weights=[1, 2, 1, 3], point=y)
    agg = aggregate(stats, np.ones((1, 2)))
    np.testing.assert_allclose(agg["reference"][0], histogram(y, e, [1, 2, 1, 3]))
    assert agg["reference_mean"][0] == pytest.approx(np.average(y, weights=[1, 2, 1, 3]))
    mult = bootstrap_multiplicities(2, 10, 55)
    np.testing.assert_array_equal(mult, bootstrap_multiplicities(2, 10, 55))
    assert np.all(mult.sum(axis=1) == 2) and bootstrap_multiplicities(1, 10, 55) is None
    metrics, curves = assess(stats, mult, e, lens, geom.grid_kernel(e, lens))
    assert np.all(metrics["wasserstein_1"] == 0)
    assert np.all(metrics["geometric_integrated_absolute_error"] == 0)
    assert np.all(curves["signed_g_residual"] == 0)
    assert np.all(metrics["point_actual_mean_z_bias"] == 0)


def test_population_read_guard_and_plan_scope(tmp_path, monkeypatch):
    import json
    from pathlib import Path

    c = json.loads((Path(__file__).resolve().parents[2] / "configs/phase07.json").read_text())
    from redshiftlab.cosmology.workflow import reproduce_population

    monkeypatch.setattr(
        "redshiftlab.cosmology.workflow.verify_artifacts",
        lambda p: {"kind": "phase07_population_run", "phase": "06"},
    )
    with pytest.raises(RedshiftLabError, match="kind/phase"):
        reproduce_population(tmp_path, tmp_path)
    for change in [
        {"role": "test"},
        {"bins": [300]},
        {"population_weights": "fitted_on_labels"},
        {"cosmology": {"H0_km_s_Mpc": 67.0, "Om0": 0.3, "Tcmb0_K": 0.0}},
        {"resources": {**c["resources"], "threads": 2}},
    ]:
        path = tmp_path / "bad.json"
        path.write_text(json.dumps({**c, **change}))
        with pytest.raises(RedshiftLabError):
            load_plan(path)
    with PopulationAccess():
        for role in ["train", "calibration", "test", "adaptation"]:
            with pytest.raises(PhaseBoundaryError):
                pq.read_table(tmp_path / f"private/labels_{role}.parquet")
            with pytest.raises(PhaseBoundaryError):
                pq.read_table(tmp_path / f"covariates/{role}.parquet")
