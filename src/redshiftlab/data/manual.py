"""Bounded manual CSV import with equivalent lineage and explicit evidence status."""

from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from redshiftlab.config import Config
from redshiftlab.data.probe import common_metadata, require_probe
from redshiftlab.data.schema import contract, validate_csv
from redshiftlab.errors import RedshiftLabError
from redshiftlab.provenance import create_bundle, json_bytes, read_bounded


def import_manual(
    cfg: Config,
    root: Path,
    run_id: str,
    input_path: Path,
    query_path: Path,
    source_url: str,
    retrieved_utc: str,
    *,
    synthetic: bool = False,
) -> Path:
    require_probe(cfg)
    source = urlsplit(source_url)
    if source.scheme != "https" or not source.netloc or source.username or source.password:
        raise RedshiftLabError("Supply a public HTTPS source URL without credentials")
    if source.query or source.fragment:
        raise RedshiftLabError("Use a source documentation URL without query parameters/fragments")
    try:
        timestamp = datetime.fromisoformat(retrieved_utc.replace("Z", "+00:00"))
        if timestamp.tzinfo is None:
            raise ValueError("timezone required")
    except ValueError as exc:
        raise RedshiftLabError("retrieved-at requires an ISO-8601 timestamp with timezone") from exc
    payload = read_bounded(input_path, cfg.resources.max_response_bytes)
    query = read_bounded(query_path, 65_536).decode("utf-8")
    if not query.strip():
        raise RedshiftLabError(
            "Manual import requires the original query or a synthetic-origin statement"
        )
    validation = validate_csv(payload, cfg)
    metadata = {
        **common_metadata(cfg, root, "manual_import", query),
        "source_url": source_url,
        "retrieved_utc": retrieved_utc,
        "row_count": validation["row_count"],
        "validation": validation,
        "evidence_kind": "synthetic_fixture" if synthetic else "manual_catalog_probe",
        "source_verification": (
            "synthetic_no_astronomical_findings"
            if synthetic
            else "provenance_supplied_not_independently_verified"
        ),
        "sampling_design": "manual <=100-row import; not a scientific sampling design",
        "request": {"network_requests": 0},
    }
    return create_bundle(
        root,
        run_id,
        {
            "response.csv": payload,
            "query.txt": query.encode(),
            "schema_contract.json": json_bytes(contract()),
            "config.json": json_bytes(cfg.snapshot()),
        },
        metadata,
    )
