"""Bounded official NOIRLab schema/query adapters; no bulk query executor."""

import csv
import io
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from redshiftlab.config import QUERY_ENDPOINT, SCHEMA_ENDPOINT, Config
from redshiftlab.data.schema import FIELDS, read_csv, validate_csv
from redshiftlab.errors import InvalidResponseError, PhaseBoundaryError, RedshiftLabError
from redshiftlab.provenance import (
    create_bundle,
    digest,
    json_bytes,
    runtime_context,
    utc_now,
    verify_bundle,
)

TABLES = ("desi_dr1.zpix", "desi_dr1.photometry", "desi_dr1.target")


def require_probe(cfg: Config) -> None:
    if cfg.profile != "probe" or cfg.sample_cap > 100:
        raise PhaseBoundaryError(
            "Phase 01 supports only the <=100-row probe profile; no pilot/core fetch"
        )


def metadata_query(cfg: Config) -> str:
    names = ",".join(f"'{name}'" for name in TABLES)
    return (
        f"SELECT TOP {cfg.metadata_cap} table_name,column_name,datatype,unit "
        f"FROM TAP_SCHEMA.columns WHERE table_name IN ({names})"
    )


def metadata_plan(cfg: Config) -> dict:
    if cfg.endpoint == QUERY_ENDPOINT:
        return {
            "protocol": "official_schema_json",
            "source_url": SCHEMA_ENDPOINT,
            "tables": list(TABLES[:2]),
            "row_cap_combined": cfg.metadata_cap,
            "byte_cap_per_request": cfg.resources.max_response_bytes,
            "note": "Exact two-table schema inspection, no catalog rows or target-table join",
        }
    return {"protocol": "tap_adql", "source_url": cfg.endpoint, "query": metadata_query(cfg)}


@dataclass(frozen=True)
class Response:
    body: bytes
    retrieved_utc: str
    content_type: str
    attempts: int
    elapsed_seconds: float


def _request(url: str, data: bytes | None, cfg: Config, endpoint: str, headers: dict) -> Response:
    if cfg.profile == "core":
        from redshiftlab.data.frame import require_core

        require_core(cfg)
    elif not (cfg.profile == "probe" and cfg.sample_cap <= 100):
        from redshiftlab.data.pilot import require_pilot

        require_pilot(cfg)
    if os.environ.get("REDSHIFTLAB_OFFLINE") == "1":
        raise RedshiftLabError("Network disabled by REDSHIFTLAB_OFFLINE=1")
    start = time.monotonic()
    last_error = None
    for attempt in range(cfg.resources.retries + 1):
        try:
            request = urllib.request.Request(
                url,
                data=data,
                headers={
                    "User-Agent": "RedshiftLab/0.1 bounded anonymous research request",
                    **headers,
                },
            )
            with urllib.request.urlopen(request, timeout=cfg.resources.timeout_seconds) as response:
                final = urllib.parse.urlsplit(response.geturl())
                if (
                    urllib.parse.urlunsplit((final.scheme, final.netloc, final.path, "", ""))
                    != endpoint
                ):
                    raise RedshiftLabError("Unexpected redirect; inspect the official source")
                body = response.read(cfg.resources.max_response_bytes + 1)
                if len(body) > cfg.resources.max_response_bytes:
                    raise RedshiftLabError("Service response exceeded byte cap")
                content_type = response.headers.get("Content-Type", "")
                prefix = body.lstrip()[:512].upper()
                if b"<VOTABLE" in prefix or prefix.startswith((b"<HTML", b"<!DOCTYPE HTML")):
                    raise InvalidResponseError(
                        "Service returned an error/document instead of requested data",
                        body,
                        content_type,
                    )
                return Response(
                    body, utc_now(), content_type, attempt + 1, time.monotonic() - start
                )
        except urllib.error.HTTPError as exc:
            detail = exc.read(4096).decode("utf-8", errors="replace")[:512]
            last_error = f"HTTP {exc.code} from official query service: {detail}"
            exc.close()
            if exc.code not in {429, 500, 502, 503, 504}:
                break
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
        if attempt < cfg.resources.retries:
            time.sleep(1)
    raise RedshiftLabError(f"Bounded service request failed: {last_error}")


def request_csv(query: str, cfg: Config, *, max_rows: int) -> Response:
    require_probe(cfg)
    if type(max_rows) is not int or not 1 <= max_rows <= max(cfg.sample_cap, cfg.metadata_cap):
        raise RedshiftLabError("Request row bound exceeds the configured probe/metadata cap")
    if cfg.endpoint == QUERY_ENDPOINT:
        match = re.search(r"\bLIMIT\s+([0-9]+)\s*$", query, re.I)
        if not match or int(match[1]) != max_rows or max_rows > min(cfg.sample_cap, 100):
            raise RedshiftLabError(
                "Official SQL catalog probe requires its explicit <=100-row LIMIT"
            )
        params = {
            "sql": query,
            "ofmt": "csv",
            "out": "None",
            "async": "False",
            "drop": "False",
            "profile": "default",
        }
        # This is the publicly documented anonymous protocol identifier, not a personal credential.
        headers = {
            "X-DL-AuthToken": "anonymous.0.0.anon_access",
            "X-DL-TimeoutRequest": str(cfg.resources.timeout_seconds),
            "Content-Type": "text/ascii",
        }
        return _request(
            cfg.endpoint + "?" + urllib.parse.urlencode(params), None, cfg, cfg.endpoint, headers
        )
    params = {
        "REQUEST": "doQuery",
        "LANG": "ADQL",
        "FORMAT": "csv",
        "MAXREC": str(max_rows),
        "QUERY": query,
    }
    return _request(cfg.endpoint, urllib.parse.urlencode(params).encode(), cfg, cfg.endpoint, {})


def parse_metadata(payload: bytes, cfg: Config) -> dict:
    headers, rows = read_csv(
        payload, max_bytes=cfg.resources.max_response_bytes, max_rows=cfg.metadata_cap
    )
    if not {"table_name", "column_name", "datatype", "unit"} <= set(headers):
        raise RedshiftLabError("Unexpected metadata columns; do not construct a catalog query")
    if not rows or len(rows) >= cfg.metadata_cap:
        raise RedshiftLabError("Metadata empty or potentially truncated; catalog probe is blocked")
    tables = {name: {} for name in TABLES}
    for row in rows:
        table, column = row["table_name"].lower(), row["column_name"].lower()
        if table not in tables or column in tables[table]:
            raise RedshiftLabError("Unexpected or duplicate metadata identity")
        tables[table][column] = {"datatype": row["datatype"], "unit": row["unit"]}
    missing = [
        f"{f.table}.{f.source}"
        for f in FIELDS
        if f.required and f.source not in tables[f"desi_dr1.{f.table}"]
    ]
    if missing:
        raise RedshiftLabError(f"Required source columns absent from live metadata: {missing}")
    compatible = {
        "int64": {"short", "int", "long", "smallint", "integer", "bigint", "int2", "int4", "int8"},
        "float64": {
            "float",
            "double",
            "real",
            "float4",
            "float8",
            "double precision",
            "numeric",
            "decimal",
        },
        "boolean": {"boolean", "bool", "bit", "char", "varchar", "text"},
        "string": {"char", "varchar", "text", "unicodechar", "character", "character varying"},
    }
    for field in FIELDS:
        source = tables[f"desi_dr1.{field.table}"].get(field.source)
        if source is None:
            continue
        source_type = source["datatype"].strip().lower().split(":")[-1].split("(")[0].strip()
        allowed = compatible[field.dtype]
        if field.role == "identity":
            allowed = allowed | compatible["string"]
        if source_type not in allowed:
            raise RedshiftLabError(
                f"Incompatible live metadata type for {field.name}: {source['datatype']}"
            )
    return {
        "schema_version": 1,
        "status": "live_metadata_verified_not_catalog_data",
        "endpoint": cfg.endpoint,
        "tables": tables,
        "spectroscopy_release": cfg.spectroscopy_release,
        "photometry_release": cfg.photometry_release,
        "metadata_row_count": len(rows),
        "response_sha256": digest(payload),
    }


def _json_metadata(cfg: Config) -> tuple[bytes, dict[str, bytes], list[dict]]:
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(["table_name", "column_name", "datatype", "unit"])
    raw_files, requests = {}, []
    total = 0
    for table in TABLES[:2]:
        params = {"value": table, "format": "json", "profile": "default"}
        response = _request(
            SCHEMA_ENDPOINT + "?" + urllib.parse.urlencode(params), None, cfg, SCHEMA_ENDPOINT, {}
        )
        try:
            rows = json.loads(response.body)["data"]
            if not isinstance(rows, list) or not rows:
                raise ValueError("empty/malformed table schema")
            total += len(rows)
            if total >= cfg.metadata_cap:
                raise RedshiftLabError("Metadata exceeds combined row cap")
            for row in rows:
                if row["table_name"].lower() != table:
                    raise RedshiftLabError("Schema endpoint returned the wrong table")
                writer.writerow([table, row["column_name"], row["datatype"], row.get("unit") or ""])
        except (ValueError, KeyError, TypeError) as exc:
            raise RedshiftLabError("Malformed official schema JSON") from exc
        raw_files[f"schema_{table.split('.')[-1]}.json"] = response.body
        requests.append(
            {
                "table": table,
                "retrieved_utc": response.retrieved_utc,
                "attempts": response.attempts,
                "elapsed_seconds": response.elapsed_seconds,
                "response_bytes": len(response.body),
                "content_type": response.content_type,
            }
        )
    return stream.getvalue().encode(), raw_files, requests


def load_snapshot(path: Path, cfg: Config) -> dict:
    manifest = verify_bundle(path.parent)
    if manifest.get("status") != "success" or manifest.get("kind") != "schema_probe":
        raise RedshiftLabError("A successful live schema bundle is required")
    if path.name != "schema.json" or "schema.json" not in manifest["files"]:
        raise RedshiftLabError("Use the verified bundle's schema.json")
    snapshot = json.loads(path.read_text())
    if (
        snapshot.get("endpoint"),
        snapshot.get("spectroscopy_release"),
        snapshot.get("photometry_release"),
    ) != (cfg.endpoint, cfg.spectroscopy_release, cfg.photometry_release):
        raise RedshiftLabError("Schema snapshot source/release mismatch")
    return snapshot


def catalog_query(cfg: Config, snapshot: dict) -> tuple[str, dict]:
    require_probe(cfg)
    tables = snapshot["tables"]
    selected = [f for f in FIELDS if f.source in tables[f"desi_dr1.{f.table}"]]
    missing = [f.name for f in FIELDS if f.required and f not in selected]
    if missing:
        raise RedshiftLabError(f"Incomplete source schema: {missing}")
    projection = ",\n       ".join(
        f"{'z' if f.table == 'zpix' else 'p'}.{f.source} AS {f.name}" for f in selected
    )
    filters = (
        "z.survey = 'main' AND z.spectype = 'GALAXY' AND z.zwarn = 0 "
        "AND z.zcat_primary = 't' "
        f"AND z.z > {cfg.z_min} AND z.z <= {cfg.z_max}"
    )
    if "objtype" in tables["desi_dr1.zpix"]:
        filters += " AND z.objtype = 'TGT'"
    prefix = "SELECT " if cfg.endpoint == QUERY_ENDPOINT else f"SELECT TOP {cfg.sample_cap} "
    query = (
        f"{prefix}{projection}\nFROM desi_dr1.zpix AS z\n"
        "JOIN desi_dr1.photometry AS p ON z.targetid = p.targetid\n"
        f"WHERE {filters}"
    )
    if cfg.endpoint == QUERY_ENDPOINT:
        query += f"\nLIMIT {cfg.sample_cap}"
    mapping = {
        f.name: {
            "table": f"desi_dr1.{f.table}",
            "column": f.source,
            **tables[f"desi_dr1.{f.table}"][f.source],
        }
        for f in selected
    }
    return query, mapping


def common_metadata(cfg: Config, root: Path, kind: str, query: str) -> dict:
    return {
        "kind": kind,
        "status": "success",
        "source_url": cfg.endpoint,
        "spectroscopy_release": cfg.spectroscopy_release,
        "photometry_release": cfg.photometry_release,
        "query_sha256": digest(query.encode()),
        "seed": cfg.seed,
        "sampling_design": "bounded probe; LIMIT/TOP rows are not a scientific sampling design",
        "runtime": runtime_context(root),
        "attribution_urls": [
            "https://data.desi.lbl.gov/doc/acknowledgments/",
            "https://www.legacysurvey.org/acknowledgment/",
        ],
    }


def live_schema(cfg: Config, root: Path, run_id: str) -> Path:
    require_probe(cfg)
    plan = metadata_plan(cfg)
    if cfg.endpoint == QUERY_ENDPOINT:
        payload, raw_files, requests = _json_metadata(cfg)
        query = json_bytes(plan).decode()
        source_url = SCHEMA_ENDPOINT
    else:
        query = metadata_query(cfg)
        response = request_csv(query, cfg, max_rows=cfg.metadata_cap)
        payload, raw_files = response.body, {}
        requests = [
            {
                "retrieved_utc": response.retrieved_utc,
                "attempts": response.attempts,
                "elapsed_seconds": response.elapsed_seconds,
                "response_bytes": len(payload),
                "content_type": response.content_type,
            }
        ]
        source_url = cfg.endpoint
    snapshot = parse_metadata(payload, cfg)
    metadata = {
        **common_metadata(cfg, root, "schema_probe", query),
        "source_url": source_url,
        "retrieved_utc": requests[-1]["retrieved_utc"],
        "row_count": snapshot["metadata_row_count"],
        "requests": requests,
        "metadata_derivation": "JSON projection to table_name/column_name/datatype/unit CSV"
        if cfg.endpoint == QUERY_ENDPOINT
        else "original TAP CSV",
    }
    return create_bundle(
        root,
        run_id,
        {
            **raw_files,
            "response.csv": payload,
            "schema.json": json_bytes(snapshot),
            "request.json": json_bytes(plan),
            "config.json": json_bytes(cfg.snapshot()),
        },
        metadata,
    )


def live_catalog(cfg: Config, root: Path, run_id: str, schema_path: Path) -> Path:
    snapshot = load_snapshot(schema_path, cfg)
    query, mapping = catalog_query(cfg, snapshot)
    response = request_csv(query, cfg, max_rows=cfg.sample_cap)
    metadata = {
        **common_metadata(cfg, root, "catalog_probe", query),
        "retrieved_utc": response.retrieved_utc,
        "schema_snapshot_sha256": digest(schema_path.read_bytes()),
        "schema_bundle": str(schema_path.parent),
        "request": {
            "attempts": response.attempts,
            "elapsed_seconds": response.elapsed_seconds,
            "content_type": response.content_type,
        },
        "query_language": "SQL" if cfg.endpoint == QUERY_ENDPOINT else "ADQL",
        "join_audit_scope": (
            "duplicates checked in returned probe only; global cardinality unverified"
        ),
    }
    files = {
        "response.csv": response.body,
        "query.sql": query.encode(),
        "mapping.json": json_bytes(mapping),
        "config.json": json_bytes(cfg.snapshot()),
    }
    try:
        validation = validate_csv(response.body, cfg)
    except RedshiftLabError as exc:
        metadata.update(
            status="failed",
            row_count=None,
            validation=None,
            failure={"error_type": type(exc).__name__, "message": str(exc)},
        )
        bundle = create_bundle(root, run_id, files, metadata)
        raise RedshiftLabError(
            f"Catalog validation failed; immutable raw evidence: {bundle}; {exc}"
        ) from exc
    metadata.update(row_count=validation["row_count"], validation=validation)
    return create_bundle(root, run_id, files, metadata)
