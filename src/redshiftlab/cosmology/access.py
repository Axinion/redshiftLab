"""Phase07 reads validation values only; frozen-role identity verification remains permitted."""

from pathlib import Path

import pyarrow.parquet as pq

from redshiftlab.errors import PhaseBoundaryError
from redshiftlab.provenance import utc_now


class PopulationAccess:
    def __init__(self):
        self.events = []

    def __enter__(self):
        self.original = pq.read_table

        def read(path, *args, **kwargs):
            path = Path(path)
            columns = kwargs.get("columns")
            if path.parent.name == "private" and path.stem.startswith("labels_"):
                role = path.stem.removeprefix("labels_")
                if role != "validation" and columns != ["target_id"]:
                    raise PhaseBoundaryError(
                        "Phase07 population diagnostics use validation labels only"
                    )
                self.events.append(
                    {"utc": utc_now(), "role": role, "columns": columns, "file": str(path.name)}
                )
            if path.parent.name == "covariates":
                role = path.stem
                if role != "validation" and columns != ["target_id"]:
                    raise PhaseBoundaryError("Phase07 population diagnostics use validation X only")
            return self.original(path, *args, **kwargs)

        pq.read_table = read
        return self

    def __exit__(self, *args):
        pq.read_table = self.original
