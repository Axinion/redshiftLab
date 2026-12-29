"""Purpose-scoped final-test values after immutable campaign and prediction freezes."""

import contextlib
from pathlib import Path

import pyarrow.parquet as pq

from redshiftlab.errors import PhaseBoundaryError
from redshiftlab.models.probabilistic import verify_artifacts
from redshiftlab.provenance import digest, json_bytes, utc_now, verify_bundle
from redshiftlab.splits.bundle import file_hash, verify_benchmark


class FinalAccess:
    def __init__(self, root, c, *, profile=False):
        self.root, self.c, self.profile = Path(root), c, profile
        self.events = []
        self.x_enabled = self.y_enabled = False

    def __enter__(self):
        self.original = pq.read_table

        def read(path, *args, **kwargs):
            p = Path(path)
            cols = kwargs.get("columns")
            if p.parent.name == "private" and p.stem.startswith("labels_"):
                role = p.stem.removeprefix("labels_")
                if cols != ["target_id"] and not (
                    (self.profile and role == "validation")
                    or (not self.profile and role == "test" and self.y_enabled)
                ):
                    raise PhaseBoundaryError(
                        "Final evaluation redshifts require their scoped freeze"
                    )
                self.events.append(
                    {
                        "utc": utc_now(),
                        "role": role,
                        "columns": cols,
                        "kind": "labels",
                        "label_scope": self.y_enabled,
                    }
                )
            if p.parent.name == "covariates" and cols != ["target_id"]:
                role = p.stem
                if not (
                    (self.profile and role == "validation")
                    or (not self.profile and role == "test" and self.x_enabled)
                ):
                    raise PhaseBoundaryError("Final covariates require a verified campaign scope")
                self.events.append(
                    {
                        "utc": utc_now(),
                        "role": role,
                        "columns": cols,
                        "kind": "covariates",
                        "covariate_scope": self.x_enabled,
                    }
                )
            if (
                p.parent.name == "design"
                and p.stem == "test"
                and cols != ["target_id"]
                and not self.x_enabled
            ):
                raise PhaseBoundaryError("Final cohort values require the campaign covariate scope")
            return self.original(path, *args, **kwargs)

        pq.read_table = read
        return self

    def __exit__(self, *args):
        pq.read_table = self.original

    @contextlib.contextmanager
    def covariates(self, opening):
        m = verify_bundle(Path(opening))
        if (
            self.profile
            or m.get("kind") != "phase08_campaign_opening"
            or m.get("status") != "frozen"
            or m.get("phase") != "08"
        ):
            raise PhaseBoundaryError("Final campaign opening marker required")
        if (
            m.get("benchmark_manifest_sha256")
            != self.c["numerical_plan"]["benchmark_manifest_sha256"]
            or m.get("campaign_id") != self.c["campaign_id"]
            or m.get("plan_sha256") != digest(json_bytes(self.c))
            or (Path(opening) / "plan.json").read_bytes() != json_bytes(self.c)
        ):
            raise PhaseBoundaryError("Campaign/benchmark grant mismatch")
        self.events.append(
            {
                "utc": utc_now(),
                "event": "campaign_verified_before_covariates",
                "manifest_sha256": file_hash(Path(opening) / "manifest.json"),
            }
        )
        self.x_enabled = True
        try:
            yield
        finally:
            self.x_enabled = False

    @contextlib.contextmanager
    def labels(self, freeze, prediction):
        m = verify_bundle(Path(freeze))
        pm = verify_artifacts(Path(prediction))
        if (
            self.profile
            or m.get("kind") != "phase08_prediction_freeze"
            or m.get("status") != "frozen"
            or pm.get("phase") != "08"
            or pm.get("kind") != "phase08_predictions"
            or pm.get("labels_state") != "closed"
            or pm.get("profile_only")
            or pm.get("role") != "test"
            or m.get("prediction_manifest_sha256") != file_hash(Path(prediction) / "manifest.json")
            or m.get("phase") != "08"
            or m.get("campaign_id") != self.c["campaign_id"]
            or m.get("plan_sha256") != digest(json_bytes(self.c))
            or pm.get("plan_sha256") != digest(json_bytes(self.c))
            or pm.get("records") != 72
            or pm.get("models") != 57
            or (Path(freeze) / "plan.json").read_bytes() != json_bytes(self.c)
        ):
            raise PhaseBoundaryError("Verified final prediction freeze required before redshifts")
        self.events.append(
            {
                "utc": utc_now(),
                "event": "predictions_verified_before_labels",
                "manifest_sha256": file_hash(Path(freeze) / "manifest.json"),
            }
        )
        self.y_enabled = True
        try:
            yield
        finally:
            self.y_enabled = False

    def load_x(self):
        n = self.c["numerical_plan"]
        bundle = self.root / n["benchmark"]
        if file_hash(bundle / "manifest.json") != n["benchmark_manifest_sha256"]:
            raise PhaseBoundaryError("Frozen benchmark changed")
        verify_benchmark(bundle)
        return pq.read_table(
            bundle / f"covariates/{'validation' if self.profile else 'test'}.parquet"
        )

    def load_y(self):
        n = self.c["numerical_plan"]
        bundle = self.root / n["benchmark"]
        if not self.profile and not self.y_enabled:
            raise PhaseBoundaryError("Final labels stay closed outside scoring/replay grant")
        return pq.read_table(
            bundle / f"private/labels_{'validation' if self.profile else 'test'}.parquet",
            columns=["target_id", "z_spec"],
        )
