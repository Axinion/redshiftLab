"""Purpose-scoped calibration access; default training loaders remain unchanged."""

import contextlib
from contextvars import ContextVar
from pathlib import Path

import pyarrow.parquet as pq

from redshiftlab.errors import PhaseBoundaryError, RedshiftLabError
from redshiftlab.provenance import utc_now, verify_bundle
from redshiftlab.splits.bundle import file_hash

_CALIBRATION_GRANT = ContextVar("redshiftlab_calibration_grant", default=None)


class Phase06Access:
    def __init__(self, stage):
        if stage not in {"predictors", "calibration"}:
            raise RedshiftLabError("Unknown Phase06 stage")
        self.stage = stage
        self.events = []
        self.calibration_enabled = False
        self.assessment_enabled = False

    def __enter__(self):
        self.original = pq.read_table

        def read(path, *args, **kwargs):
            text = str(path)
            columns = kwargs.get("columns")
            if "/private/labels_" in text:
                role = Path(text).stem.removeprefix("labels_")
                if columns != ["target_id"]:
                    if role in {"test", "adaptation"}:
                        raise PhaseBoundaryError("Test/adaptation redshifts stay closed")
                    if role == "train" and self.stage == "calibration":
                        raise PhaseBoundaryError(
                            "Predictor training is closed in calibration stage"
                        )
                    if role == "calibration" and (
                        self.stage != "calibration" or not self.calibration_enabled
                    ):
                        raise PhaseBoundaryError(
                            "Calibration labels require frozen-predictor fit scope"
                        )
                    if (
                        role == "validation"
                        and self.stage == "calibration"
                        and not self.assessment_enabled
                    ):
                        raise PhaseBoundaryError(
                            "Validation assessment follows frozen calibration thresholds"
                        )
                self.events.append(
                    {
                        "utc": utc_now(),
                        "role": role,
                        "columns": columns,
                        "stage": self.stage,
                        "calibration_fit_scope": self.calibration_enabled,
                        "assessment_scope": self.assessment_enabled,
                    }
                )
            if "/covariates/test.parquet" in text and columns != ["target_id"]:
                raise PhaseBoundaryError("Final-test covariates stay closed")
            return self.original(path, *args, **kwargs)

        pq.read_table = read
        return self

    def __exit__(self, *args):
        pq.read_table = self.original

    @contextlib.contextmanager
    def calibration_fit(self, freeze, stage_path):
        m = verify_bundle(Path(freeze))
        if (
            self.stage != "calibration"
            or m.get("kind") != "phase06_predictor_freeze"
            or m.get("status") != "frozen"
            or m.get("predictor_manifest_sha256") != file_hash(Path(stage_path) / "manifest.json")
        ):
            raise PhaseBoundaryError(
                "Verified immutable predictor freeze required before calibration labels"
            )
        self.events.append(
            {
                "utc": utc_now(),
                "event": "predictor_freeze_verified",
                "manifest": file_hash(Path(freeze) / "manifest.json"),
            }
        )
        self.calibration_enabled = True
        token = _CALIBRATION_GRANT.set(m.get("benchmark_manifest_sha256"))
        try:
            yield
        finally:
            self.calibration_enabled = False
            _CALIBRATION_GRANT.reset(token)

    @contextlib.contextmanager
    def assessment(self, freeze):
        if self.stage != "calibration":
            raise PhaseBoundaryError("Not a calibration assessment stage")
        m = verify_bundle(Path(freeze))
        if m.get("kind") != "phase06_threshold_freeze" or m.get("status") != "frozen":
            raise PhaseBoundaryError("Frozen calibration thresholds required before assessment")
        self.events.append(
            {
                "utc": utc_now(),
                "event": "calibration_thresholds_frozen",
                "manifest": file_hash(Path(freeze) / "manifest.json"),
            }
        )
        self.assessment_enabled = True
        try:
            yield
        finally:
            self.assessment_enabled = False


def calibration_labels(bundle):
    grant = _CALIBRATION_GRANT.get()
    if grant is None or file_hash(Path(bundle) / "manifest.json") != grant:
        raise PhaseBoundaryError("Calibration labels require a verified Phase06 fit grant")
    return pq.read_table(
        Path(bundle) / "private/labels_calibration.parquet", columns=["target_id", "z_spec"]
    )
