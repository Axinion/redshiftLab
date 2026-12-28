import copy
import json

import numpy as np
import pytest

from redshiftlab.data.schema import BANDS
from redshiftlab.errors import RedshiftLabError
from redshiftlab.features.physics import physical_photometry
from redshiftlab.features.preprocess import PhotometryPreprocessor


def measurements(n=4):
    return {
        f"{p}_{b}": np.full(n, {"flux": 10.0, "ivar": 4.0, "mw_transmission": 0.5}[p])
        for b in BANDS
        for p in ("flux", "ivar", "mw_transmission")
    }


def test_extinction_units_errors_and_signed_snr():
    data = measurements()
    p = physical_photometry(data)
    np.testing.assert_array_equal(p["flux_corrected_g"], 20.0)
    np.testing.assert_array_equal(p["ivar_corrected_g"], 1.0)
    np.testing.assert_array_equal(p["sigma_corrected_g"], 1.0)
    np.testing.assert_array_equal(p["snr_g"], 20.0)
    np.testing.assert_allclose(p["snr_g"], p["flux_corrected_g"] * np.sqrt(p["ivar_corrected_g"]))
    np.testing.assert_allclose(p["mag_g"], 22.5 - 2.5 * np.log10(20))
    np.testing.assert_array_equal(p["color_g_r"], 0.0)
    data["flux_g"] = np.array([-1.0, 0.0, 1.0, 10**9])
    data["mw_transmission_g"][:] = 1
    p = physical_photometry(data)
    assert p["valid_g"].all()
    assert p["flux_corrected_g"][0] == -1 and p["snr_g"][0] == -2
    assert np.isnan(p["mag_g"][:2]).all()
    assert p["mag_g"][2] == 22.5 and p["mag_g"][3] == 0
    assert np.isnan(p["color_g_r"][:2]).all()


@pytest.mark.parametrize(
    "key,value",
    [
        ("ivar_g", 0),
        ("ivar_g", -1),
        ("ivar_g", np.inf),
        ("flux_g", np.nan),
        ("flux_g", np.inf),
        ("mw_transmission_g", 0),
        ("mw_transmission_g", -1),
        ("mw_transmission_g", 1.01),
        ("mw_transmission_g", np.nan),
    ],
)
def test_invalid_measurement_is_flagged_not_fake_precision(key, value):
    data = measurements(1)
    data[key][:] = value
    p = physical_photometry(data)
    assert not p["valid_g"][0] and p["missing_g"][0]
    assert all(
        np.isnan(p[f"{k}_g"][0])
        for k in ("flux_corrected", "ivar_corrected", "sigma_corrected", "snr", "mag")
    )
    assert p["valid_r"][0]


def test_underflow_overflow_and_shape_guard():
    data = measurements(2)
    data["mw_transmission_g"] = np.array([1e-300, 1e-300])
    data["flux_g"][:] = 1e300
    assert not physical_photometry(data)["valid_g"].any()
    data["flux_r"] = np.ones(3)
    with pytest.raises(RedshiftLabError, match="equal-length"):
        physical_photometry(data)


@pytest.mark.parametrize("feature_set,columns", [("F0", 9), ("F1", 15), ("F2", 28)])
def test_train_only_state_missing_wise_and_safe_serialization(tmp_path, feature_set, columns):
    train = measurements()
    train["flux_g"] = np.array([-2.0, 0.0, 1.0, 20.0])
    train["ivar_w2"][:] = 0
    # Metadata and labels are ignored, including maliciously large values.
    train["z_spec"] = np.full(4, 1e99)
    train["ra_deg"] = np.full(4, -1e99)
    ids = [9007199254740993 + i for i in range(4)]
    pre = PhotometryPreprocessor(feature_set).fit(train, fit_ids=ids, role="train")
    state = copy.deepcopy(pre.state)
    output = pre.transform(train, role="train")
    assert output.shape == (4, columns) and output.dtype == np.float32
    assert np.isfinite(output).all()
    assert "w2" in state["softening_fallback_bands"]
    assert not any(n in state["feature_names"] for n in ("ra_deg", "target_id", "z_spec"))
    future = measurements(1)
    future["flux_g"][:] = 1e8
    pre.transform(future, role="test")
    assert pre.state == state  # Future covariates never alter learned state.
    path = tmp_path / "pre.json"
    pre.save(path)
    saved = PhotometryPreprocessor.load(path)
    np.testing.assert_array_equal(saved.transform(train, role="validation"), output)
    altered = json.loads(path.read_text())
    altered["scales"][0] = 0
    path.write_text(json.dumps(altered))
    with pytest.raises(RedshiftLabError):
        PhotometryPreprocessor.load(path)


@pytest.mark.parametrize("role", ["test", "validation", "calibration", "adaptation"])
def test_forbidden_fit_roles(role):
    with pytest.raises(RedshiftLabError, match="fit only"):
        PhotometryPreprocessor().fit(measurements(1), fit_ids=[1], role=role)


def test_pilot_fit_cannot_be_reused_for_core_or_lose_identity():
    pre = PhotometryPreprocessor().fit(measurements(2), fit_ids=[1, 2], role="pilot_development")
    with pytest.raises(RedshiftLabError, match="Pilot preprocessing"):
        pre.transform(measurements(2), role="test")
    for ids in ([1, 1], [1.5, 2], [1]):
        with pytest.raises(RedshiftLabError):
            PhotometryPreprocessor().fit(measurements(2), fit_ids=ids, role="train")
