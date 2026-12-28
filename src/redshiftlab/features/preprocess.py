"""Serializable asinh/imputation/scaling state, fitted on explicit training IDs only."""

import json
from pathlib import Path

import numpy as np

from redshiftlab.data.schema import BANDS, parse_int64
from redshiftlab.errors import RedshiftLabError
from redshiftlab.features.physics import physical_photometry
from redshiftlab.provenance import digest, json_bytes, read_bounded


def _raw_features(measurements, feature_set: str, softening: dict) -> tuple[np.ndarray, list[str]]:
    physical = physical_photometry(measurements)
    bands = BANDS[:3] if feature_set == "F0" else BANDS
    names, values = [], []
    for band in bands:
        for kind in ("flux", "sigma"):
            names.append(f"asinh_{kind}_{band}")
            values.append(np.arcsinh(physical[f"{kind}_corrected_{band}"] / softening[band]))
        names.append(f"missing_{band}")
        values.append(physical[f"missing_{band}"].astype(float))
    if feature_set == "F2":
        for band in bands:
            names.append(f"asinh_snr_{band}")
            values.append(np.arcsinh(physical[f"snr_{band}"]))
        for a, b in (("g", "r"), ("r", "z"), ("z", "w1"), ("w1", "w2")):
            name = f"color_{a}_{b}"
            names.extend((name, f"missing_{name}"))
            values.extend((physical[name], (~np.isfinite(physical[name])).astype(float)))
    matrix = np.column_stack(values)
    # Finite softening can still yield overflow in extreme flux/softening ratios.
    matrix[~np.isfinite(matrix)] = np.nan
    return matrix, names


class PhotometryPreprocessor:
    """No position, identity, target flags, quality labels, or redshifts become features."""

    def __init__(self, feature_set: str = "F0"):
        if feature_set not in {"F0", "F1", "F2"}:
            raise RedshiftLabError("Unknown feature set")
        self.feature_set = feature_set
        self.state = None

    def fit(self, measurements, *, fit_ids, role: str):
        if role not in {"train", "pilot_development"}:
            raise RedshiftLabError("Preprocessing may fit only train or pilot_development")
        physical = physical_photometry(measurements)
        ids = [parse_int64(str(v), "fit_id", identifier=True) for v in fit_ids]
        n = len(physical["valid_g"])
        if not n or len(ids) != n or len(set(ids)) != n:
            raise RedshiftLabError("Fit requires nonempty, unique, exact IDs aligned with rows")
        softening, fallback = {}, []
        for band in BANDS:
            sigma = physical[f"sigma_corrected_{band}"]
            valid = sigma[np.isfinite(sigma) & (sigma > 0)]
            softening[band] = float(np.median(valid)) if len(valid) else 1.0
            if not len(valid):
                fallback.append(band)
        raw, names = _raw_features(measurements, self.feature_set, softening)
        medians, centers, scales, all_missing = [], [], [], []
        for j, name in enumerate(names):
            col = raw[:, j]
            finite = col[np.isfinite(col)]
            median = float(np.median(finite)) if len(finite) else 0.0
            filled = np.where(np.isfinite(col), col, median)
            q25, center, q75 = np.quantile(filled, [0.25, 0.5, 0.75])
            scale = float(q75 - q25)
            medians.append(median)
            centers.append(float(center))
            scales.append(scale if scale > 0 and np.isfinite(scale) else 1.0)
            if not len(finite):
                all_missing.append(name)
        self.state = {
            "state_version": 1,
            "feature_set": self.feature_set,
            "fit_role": role,
            "scope": "pilot_development_only" if role == "pilot_development" else "training_only",
            "fit_rows": n,
            "fit_ids_sha256": digest(json_bytes(sorted(ids))),
            "softening_nanomaggy": softening,
            "softening_fallback_bands": fallback,
            "feature_names": names,
            "imputation": medians,
            "centers": centers,
            "scales": scales,
            "all_missing_features": all_missing,
            "units": "flux/error AB nanomaggy; colors AB magnitude; SNR dimensionless",
            "scaling": "median and IQR after median imputation; zero IQR -> 1",
        }
        return self

    def transform(self, measurements, *, role: str) -> np.ndarray:
        if self.state is None:
            raise RedshiftLabError("Preprocessing is not fitted")
        if role not in {
            "train",
            "validation",
            "calibration",
            "test",
            "adaptation",
            "pilot_development",
        }:
            raise RedshiftLabError("Unknown partition role")
        if self.state["fit_role"] == "pilot_development" and role != "pilot_development":
            raise RedshiftLabError("Pilot preprocessing cannot be used for core partitions")
        raw, names = _raw_features(
            measurements, self.feature_set, self.state["softening_nanomaggy"]
        )
        if names != self.state["feature_names"]:
            raise RedshiftLabError("Preprocessing feature contract mismatch")
        filled = np.where(np.isfinite(raw), raw, np.asarray(self.state["imputation"]))
        with np.errstate(over="ignore", invalid="ignore"):
            result = (
                (filled - np.asarray(self.state["centers"])) / np.asarray(self.state["scales"])
            ).astype(np.float32)
        if not np.all(np.isfinite(result)):
            raise RedshiftLabError("Nonfinite preprocessed features; no silent clipping")
        return result

    def save(self, path: Path) -> None:
        if self.state is None:
            raise RedshiftLabError("Cannot save an unfitted preprocessor")
        with path.open("xb") as f:
            f.write(json_bytes(self.state))

    @classmethod
    def load(cls, path: Path):
        state = json.loads(read_bounded(path, 65536))
        if not isinstance(state, dict) or state.get("state_version") != 1:
            raise RedshiftLabError("Unsupported preprocessor state")
        obj = cls(state.get("feature_set"))
        if state.get("fit_role") not in {"train", "pilot_development"}:
            raise RedshiftLabError("Invalid preprocessing fit role")
        if state.get("scope") != (
            "pilot_development_only"
            if state["fit_role"] == "pilot_development"
            else "training_only"
        ):
            raise RedshiftLabError("Preprocessing role/scope mismatch")
        softening = state.get("softening_nanomaggy", {})
        if set(softening) != set(BANDS) or any(
            not np.isfinite(x) or x <= 0 for x in softening.values()
        ):
            raise RedshiftLabError("Invalid asinh softening")
        dummy = {f"{p}_{b}": np.ones(1) for b in BANDS for p in ("flux", "ivar", "mw_transmission")}
        _, names = _raw_features(dummy, obj.feature_set, softening)
        if state.get("feature_names") != names:
            raise RedshiftLabError("Invalid feature names")
        for key in ("imputation", "centers", "scales"):
            values = np.asarray(state.get(key), dtype=float)
            if values.shape != (len(names),) or not np.all(np.isfinite(values)):
                raise RedshiftLabError("Invalid numerical preprocessing state")
            if key == "scales" and np.any(values <= 0):
                raise RedshiftLabError("Invalid preprocessing scale")
        if (
            type(state.get("fit_rows")) is not int
            or state["fit_rows"] < 1
            or not isinstance(state.get("fit_ids_sha256"), str)
            or len(state["fit_ids_sha256"]) != 64
        ):
            raise RedshiftLabError("Invalid fit provenance")
        obj.state = state
        return obj
