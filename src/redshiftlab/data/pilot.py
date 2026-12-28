"""Phase 02 bounded, resumable, spatial/program-stratified development extraction."""

import json
import re
import shutil
import time
import urllib.parse
from dataclasses import asdict, replace
from pathlib import Path

import yaml

from redshiftlab.config import QUERY_ENDPOINT, Config
from redshiftlab.data.probe import _request, load_snapshot
from redshiftlab.data.schema import FIELDS, Field, _typed, read_csv
from redshiftlab.errors import PhaseBoundaryError, RedshiftLabError
from redshiftlab.provenance import (
    create_bundle,
    digest,
    json_bytes,
    read_bounded,
    runtime_context,
    utc_now,
    verify_bundle,
)

EXTRA_FIELDS = (
    Field("healpix64", "zpix", "healpix", "int64", "position"),
    Field("zerr", "zpix", "zerr", "float64", "quality", nullable=True),
    Field("coadd_fiberstatus", "zpix", "coadd_fiberstatus", "int64", "quality"),
    Field("matched_photometry_id", "photometry", "targetid", "int64", "identity"),
    Field("brickid", "photometry", "brickid", "int64", "identity"),
    Field("brick_objid", "photometry", "brick_objid", "int64", "identity"),
    *(
        Field(f"psfdepth_{b}", "photometry", f"psfdepth_{b}", "float64", "imaging", nullable=True)
        for b in ("g", "r", "z")
    ),
    *(
        Field(f"wisemask_{b}", "photometry", f"wisemask_{b}", "int64", "imaging")
        for b in ("w1", "w2")
    ),
)


def require_pilot(cfg: Config) -> None:
    if cfg.profile != "pilot" or not 1 <= cfg.sample_cap <= 50000:
        raise PhaseBoundaryError("Phase 02 requires pilot profile and <=50,000 source rows")
    if cfg.endpoint != QUERY_ENDPOINT or cfg.resources.workers != 1:
        raise RedshiftLabError("Pilot requires verified SQL endpoint and one sequential worker")


def load_plan(path: Path, cfg: Config) -> dict:
    require_pilot(cfg)
    plan = yaml.safe_load(read_bounded(path, 65536))
    expected = {
        "plan_version",
        "seed",
        "source_row_cap",
        "batch_rows",
        "source_nside",
        "development_nside",
        "order",
        "programs",
        "development_pixels",
        "max_response_bytes_total",
        "max_requests",
        "sampling_design",
    }
    if not isinstance(plan, dict) or set(plan) != expected:
        raise RedshiftLabError("Unexpected pilot plan fields")
    for key in (
        "plan_version",
        "seed",
        "source_row_cap",
        "batch_rows",
        "source_nside",
        "development_nside",
        "max_response_bytes_total",
        "max_requests",
    ):
        if type(plan[key]) is not int:
            raise RedshiftLabError(f"Plan {key} must be integer")
    pixels = plan["development_pixels"]
    if (
        plan["plan_version"] != 1
        or plan["seed"] != cfg.seed
        or plan["source_row_cap"] != cfg.sample_cap
        or not 1 <= plan["batch_rows"] <= 250
        or (plan["source_nside"], plan["development_nside"], plan["order"]) != (64, 8, "nested")
        or plan["programs"] != ["bright", "dark"]
        or not isinstance(pixels, list)
        or not pixels
        or len(pixels) > 96
        or any(type(x) is not int or not 0 <= x < 768 for x in pixels)
        or len(set(pixels)) != len(pixels)
        or plan["max_requests"] != len(pixels) * 2
        or not 1 <= plan["max_response_bytes_total"] <= 67108864
        or not isinstance(plan["sampling_design"], str)
    ):
        raise RedshiftLabError("Pilot plan exceeds Phase 02 bounds or has invalid strata")
    return plan


def selected_fields(snapshot: dict) -> tuple[Field, ...]:
    fields = tuple(
        f for f in (*FIELDS, *EXTRA_FIELDS) if f.source in snapshot["tables"][f"desi_dr1.{f.table}"]
    )
    required = {f.name for f in (*FIELDS, *EXTRA_FIELDS) if f.required}
    if not required <= {f.name for f in fields}:
        raise RedshiftLabError("Pilot requires all quality/identity fields in verified schema")
    # Photometry is nullable because the raw extraction uses a LEFT JOIN.
    return tuple(replace(f, nullable=True) if f.table == "photometry" else f for f in fields)


def spatial_query(
    snapshot: dict,
    pixel: int,
    program: str,
    count: int,
    *,
    strategy: str = "inline",
    batch_cap: int = 250,
) -> tuple[str, list[dict]]:
    if type(pixel) is not int or not 0 <= pixel < 768 or program not in {"bright", "dark"}:
        raise RedshiftLabError("Invalid pilot stratum")
    if (
        type(batch_cap) is not int
        or not 1 <= batch_cap <= 1000
        or type(count) is not int
        or not 1 <= count <= batch_cap
    ):
        raise RedshiftLabError("Invalid source batch cap")
    fields = selected_fields(snapshot)
    projection = ", ".join(
        f"{'z' if f.table == 'zpix' else 'p'}.{f.source} AS {f.name}" for f in fields
    )
    query = (
        f"SELECT {projection} FROM (SELECT * FROM desi_dr1.zpix "
        f"WHERE survey = 'main' AND program = '{program}' AND spectype = 'GALAXY' "
        f"AND zcat_primary = 't' AND healpix >= {pixel * 64} "
        f"AND healpix < {(pixel + 1) * 64} ORDER BY targetid LIMIT {count}) AS z "
        "LEFT JOIN desi_dr1.photometry AS p ON z.targetid = p.targetid "
        f"ORDER BY z.targetid LIMIT {2 * count + 1}"
    )
    if strategy == "materialized_sky":
        start = query.index("(SELECT * FROM desi_dr1.zpix ") + 1
        end = query.index(f" ORDER BY targetid LIMIT {count}) AS z")
        partition = query[start:end]
        query = (
            "WITH bounded_sky AS MATERIALIZED ("
            + partition
            + ") "
            + query[:start]
            + "SELECT * FROM bounded_sky"
            + query[end:]
        )
    elif strategy != "inline":
        raise RedshiftLabError("Unknown verified pilot query strategy")
    return query, [asdict(f) for f in fields]


def pilot_query(snapshot: dict, pixel: int, program: str, count: int, *, strategy="inline"):
    return spatial_query(snapshot, pixel, program, count, strategy=strategy, batch_cap=250)


def parse_batch(
    body: bytes, mapping: list[dict], cfg: Config, count: int, pixel: int, program: str
) -> tuple[list[dict], dict]:
    headers, raw = read_csv(
        body, max_bytes=cfg.resources.max_response_bytes, max_rows=2 * count + 1
    )
    fields = {f["name"]: Field(**f) for f in mapping}
    if set(headers) != set(fields):
        raise RedshiftLabError("Pilot response columns differ from frozen projection")
    rows = [{k: _typed(v, fields[k]) for k, v in row.items()} for row in raw]
    ids = [r["target_id"] for r in rows]
    if len(rows) > count or len(set(ids)) != len(ids):
        raise RedshiftLabError("One-to-many join or duplicate primary target: extraction halted")
    for row in rows:
        if (
            (row["survey"], row["program"], row["spectype"], row["zcat_primary"])
            != ("main", program, "GALAXY", True)
            or row["healpix64"] // 64 != pixel
            or (
                row["matched_photometry_id"] is not None
                and row["matched_photometry_id"] != row["target_id"]
            )
        ):
            raise RedshiftLabError("Pilot source/join/sky contract violated")
    if ids != sorted(ids):
        raise RedshiftLabError("Pilot ordering contract violated")
    return rows, {
        "source_rows": len(rows),
        "joined_rows": len(rows),
        "matched_rows": sum(r["matched_photometry_id"] is not None for r in rows),
        "unmatched_rows": sum(r["matched_photometry_id"] is None for r in rows),
        "duplicate_target_rows": 0,
        "one_to_many_join_rows": 0,
    }


def request_batch(query: str, cfg: Config, count: int):
    require_pilot(cfg)
    if not query.endswith(f"LIMIT {2 * count + 1}") or not 1 <= count <= 250:
        raise RedshiftLabError("Pilot SQL is missing bounded outer LIMIT")
    params = {
        "sql": query,
        "ofmt": "csv",
        "out": "None",
        "async": "False",
        "drop": "False",
        "profile": "default",
    }
    return _request(
        cfg.endpoint + "?" + urllib.parse.urlencode(params),
        None,
        cfg,
        cfg.endpoint,
        {
            "X-DL-AuthToken": "anonymous.0.0.anon_access",
            "X-DL-TimeoutRequest": str(cfg.resources.timeout_seconds),
            "Content-Type": "text/ascii",
        },
    )


def fetch_pilot(
    cfg: Config,
    plan_path: Path,
    schema_path: Path,
    root: Path,
    run_id: str,
    *,
    execute: bool = False,
    continue_from: Path | None = None,
    failed_request_cap: int = 20,
    deadline_unix: float | None = None,
) -> dict:
    if type(failed_request_cap) is not int or not 1 <= failed_request_cap <= 40:
        raise RedshiftLabError("Failed-request cap must be 1..40")
    plan = load_plan(plan_path, cfg)
    snapshot = load_snapshot(schema_path, cfg)
    parent_records, parent_index, parent_metadata = [], None, None
    if continue_from is not None:
        if continue_from.resolve().parent != (root / "data/raw").resolve():
            raise RedshiftLabError("Continuation parent must be a sibling raw bundle")
        _, parent_index = load_pilot(continue_from)
        if parent_index["complete_cap"]:
            raise RedshiftLabError("Cannot continue a complete pilot")
        if (
            json_bytes(cfg.snapshot()) != (continue_from / "config.json").read_bytes()
            or digest(json_bytes(plan)) != parent_index["plan_sha256"]
            or digest(schema_path.read_bytes())
            != digest((continue_from / "schema.json").read_bytes())
        ):
            raise RedshiftLabError("Continuation config/plan/schema differs from parent")
        parent_records = json.loads((continue_from / "batches.json").read_text())
        parent_metadata = {
            "bundle": continue_from.name,
            "manifest_sha256": digest((continue_from / "manifest.json").read_bytes()),
            "reused_batch_count": len(parent_records),
            "reused_source_rows": parent_index["row_count"],
        }
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", run_id):
        raise RedshiftLabError("Pilot run-id must be <=48 safe characters")
    query, mapping = pilot_query(
        snapshot, plan["development_pixels"][0], "bright", plan["batch_rows"]
    )
    if not execute:
        return {
            "status": "dry_run",
            "plan": plan,
            "first_query": query,
            "plan_sha256": digest(json_bytes(plan)),
            "projection": mapping,
            "parent_pilot": parent_metadata,
        }
    if (root / "data/raw" / run_id).exists():
        raise RedshiftLabError("Completed pilot exists; use reproduce, never overwrite")
    if len(list((root / "data/raw").glob(f"{run_id}-e*"))) >= failed_request_cap:
        raise RedshiftLabError("Pilot cumulative failed-request budget exhausted")
    if shutil.disk_usage(root).free < 6_000_000_000:
        raise RedshiftLabError("Less than 6 GB free disk; pilot not started")
    used = sum(
        p.stat().st_size
        for d in (root / "data", root / "artifacts")
        if d.exists()
        for p in d.rglob("*")
        if p.is_file()
    )
    if (
        used + plan["max_response_bytes_total"] + 128 * 1024 * 1024
        > cfg.resources.working_disk_gb * 1e9
    ):
        raise RedshiftLabError("Pilot would exceed configured data/artifact disk budget")
    started = time.monotonic()
    total, byte_total, records, all_ids = 0, 0, [], set()
    plan_hash, cfg_hash = digest(json_bytes(plan)), digest(json_bytes(cfg.snapshot()))
    for pixel in plan["development_pixels"]:
        for program in plan["programs"]:
            if total >= cfg.sample_cap:
                break
            count = min(plan["batch_rows"], cfg.sample_cap - total)
            strategy = "materialized_sky"
            query, mapping = pilot_query(snapshot, pixel, program, count, strategy=strategy)
            batch_id = (
                parent_records[len(records)]["bundle"]
                if len(records) < len(parent_records)
                else f"{run_id}-b{len(records):03d}"
            )
            batch_path = root / "data/raw" / batch_id
            if batch_path.exists():
                manifest = verify_bundle(batch_path)
                strategy = manifest.get("query_strategy", "inline")
                query, mapping = pilot_query(snapshot, pixel, program, count, strategy=strategy)
                if (
                    manifest.get("kind") != "pilot_batch"
                    or manifest.get("status") != "success"
                    or manifest.get("plan_sha256") != plan_hash
                    or manifest.get("config_sha256") != cfg_hash
                    or manifest.get("query_sha256") != digest(query.encode())
                    or manifest.get("schema_snapshot_sha256") != digest(schema_path.read_bytes())
                ):
                    raise RedshiftLabError("Existing batch differs; refusing unsafe resume")
                body = read_bounded(batch_path / "response.csv", cfg.resources.max_response_bytes)
            else:
                if (
                    deadline_unix is not None
                    and time.time() + 2 * cfg.resources.timeout_seconds + 2 >= deadline_unix
                ):
                    raise RedshiftLabError("Campaign wall-time budget exhausted")
                if byte_total + cfg.resources.max_response_bytes > plan["max_response_bytes_total"]:
                    raise RedshiftLabError("Pilot total response budget exhausted")
                try:
                    response = request_batch(query, cfg, count)
                except RedshiftLabError as exc:
                    failures = len(list((root / "data/raw").glob(f"{run_id}-e*")))
                    create_bundle(
                        root,
                        f"{run_id}-e{failures:03d}",
                        {
                            "query.sql": query.encode(),
                            "config.json": json_bytes(cfg.snapshot()),
                            "plan.json": json_bytes(plan),
                        },
                        {
                            "kind": "pilot_request_failure",
                            "status": "failed",
                            "error": str(exc),
                            "recorded_utc": utc_now(),
                            "pixel": pixel,
                            "program": program,
                            "completed_batches": len(records),
                            "source_rows_retained": total,
                            "scope": "No replacement sample; resume identical frozen plan",
                        },
                    )
                    raise
                body = response.body
                try:
                    rows, audit = parse_batch(body, mapping, cfg, count, pixel, program)
                except RedshiftLabError as exc:
                    create_bundle(
                        root,
                        batch_id + "-failed",
                        {
                            "response.csv": body,
                            "query.sql": query.encode(),
                            "mapping.json": json_bytes(mapping),
                        },
                        {
                            "kind": "pilot_batch",
                            "status": "failed",
                            "error": str(exc),
                            "retrieved_utc": response.retrieved_utc,
                        },
                    )
                    raise
                batch_path = create_bundle(
                    root,
                    batch_id,
                    {
                        "response.csv": body,
                        "query.sql": query.encode(),
                        "mapping.json": json_bytes(mapping),
                    },
                    {
                        "kind": "pilot_batch",
                        "status": "success",
                        "plan_sha256": plan_hash,
                        "config_sha256": cfg_hash,
                        "query_sha256": digest(query.encode()),
                        "query_strategy": strategy,
                        "schema_snapshot_sha256": digest(schema_path.read_bytes()),
                        "source_url": cfg.endpoint,
                        "retrieved_utc": response.retrieved_utc,
                        "response": {
                            "attempts": response.attempts,
                            "elapsed_seconds": response.elapsed_seconds,
                            "content_type": response.content_type,
                        },
                        "source_cap": count,
                        "pixel": pixel,
                        "program": program,
                        "audit": audit,
                    },
                )
            rows, audit = parse_batch(body, mapping, cfg, count, pixel, program)
            batch_ids = {r["target_id"] for r in rows}
            if all_ids & batch_ids:
                raise RedshiftLabError("Target repeated across pilot strata; extraction halted")
            all_ids.update(batch_ids)
            total += len(rows)
            byte_total += len(body)
            if byte_total > plan["max_response_bytes_total"]:
                raise RedshiftLabError("Pilot aggregate bytes exceed cap")
            records.append(
                {
                    "bundle": batch_id,
                    "manifest_sha256": digest((batch_path / "manifest.json").read_bytes()),
                    "pixel": pixel,
                    "program": program,
                    "source_cap": count,
                    "audit": audit,
                }
            )
            print(
                json.dumps(
                    {
                        "event": "pilot_batch",
                        "batch": batch_id,
                        "rows": len(rows),
                        "cumulative_rows": total,
                    }
                ),
                flush=True,
            )
    if not total:
        raise RedshiftLabError("Pilot has no rows; access/sample gate not satisfied")
    failure_paths = sorted((root / "data/raw").glob(f"{run_id}-e*/manifest.json"))
    failure_records = [
        {"bundle": p.parent.name, "manifest_sha256": digest(p.read_bytes())} for p in failure_paths
    ]
    queried_pixels = {r["pixel"] for r in records}
    if parent_index is not None:
        queried_pixels.update(parent_index["queried_development_pixels"])
    queried_pixels.update(verify_bundle(p.parent)["pixel"] for p in failure_paths)
    bundle = create_bundle(
        root,
        run_id,
        {
            "config.json": json_bytes(cfg.snapshot()),
            "plan.json": json_bytes(plan),
            "batches.json": json_bytes(records),
            "failures.json": json_bytes(failure_records),
            "schema.json": json_bytes(snapshot),
        },
        {
            "kind": "pilot_index",
            "status": "success",
            "row_count": total,
            "requested_row_cap": cfg.sample_cap,
            "complete_cap": total == cfg.sample_cap,
            "source_url": cfg.endpoint,
            "spectroscopy_release": cfg.spectroscopy_release,
            "photometry_release": cfg.photometry_release,
            "schema_bundle": str(schema_path.parent),
            "plan_sha256": plan_hash,
            "sampling_design": plan["sampling_design"],
            "response_bytes": byte_total,
            "queried_development_pixels": sorted(queried_pixels),
            "parent_pilot": parent_metadata,
            "failed_source_requests": len(failure_records),
            "failed_request_cap": failed_request_cap,
            "elapsed_seconds": time.monotonic() - started,
            "runtime": runtime_context(root),
        },
    )
    return {
        "status": "success",
        "bundle": str(bundle),
        "row_count": total,
        "complete_cap": total == cfg.sample_cap,
        "batch_count": len(records),
    }


def load_pilot(bundle: Path, *, _depth: int = 0) -> tuple[list[dict], dict]:
    from redshiftlab.config import load_config

    if _depth > 4:
        raise RedshiftLabError("Pilot lineage too deep or cyclic")
    index = verify_bundle(bundle)
    if index.get("kind") != "pilot_index" or index.get("status") not in {"success", "partial"}:
        raise RedshiftLabError(
            "A verified successful or explicitly partial pilot index is required"
        )
    cfg = load_config(bundle / "config.json")
    plan = load_plan(bundle / "plan.json", cfg)
    snapshot = json.loads((bundle / "schema.json").read_text())
    records = json.loads((bundle / "batches.json").read_text())
    if not 1 <= len(records) <= plan["max_requests"]:
        raise RedshiftLabError("Unexpected pilot batch inventory")
    failure_pixels, parent_records = set(), []
    parent = index.get("parent_pilot")
    if parent:
        name = parent.get("bundle", "")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", name) or name == bundle.name:
            raise RedshiftLabError("Invalid pilot parent path")
        parent_path = bundle.parent / name
        if digest((parent_path / "manifest.json").read_bytes()) != parent["manifest_sha256"]:
            raise RedshiftLabError("Parent pilot manifest hash mismatch")
        parent_rows, parent_index = load_pilot(parent_path, _depth=_depth + 1)
        parent_records = json.loads((parent_path / "batches.json").read_text())
        if (
            parent["reused_source_rows"] != len(parent_rows)
            or parent["reused_batch_count"] != len(parent_records)
            or records[: len(parent_records)] != parent_records
            or (parent_path / "config.json").read_bytes() != (bundle / "config.json").read_bytes()
            or (parent_path / "plan.json").read_bytes() != (bundle / "plan.json").read_bytes()
            or (parent_path / "schema.json").read_bytes() != (bundle / "schema.json").read_bytes()
        ):
            raise RedshiftLabError("Continuation prefix/config/plan/schema mismatch")
        failure_pixels.update(parent_index["queried_development_pixels"])
    if "failures.json" in index["files"]:
        failure_records = json.loads((bundle / "failures.json").read_text())
        cap = index.get("failed_request_cap", 20)
        if (
            type(cap) is not int
            or not 1 <= cap <= 40
            or len(failure_records) != index["failed_source_requests"]
            or len(failure_records) > cap
            or (index["status"] == "partial" and len(failure_records) != cap)
        ):
            raise RedshiftLabError("Acquisition failure count mismatch")
        for j, record in enumerate(failure_records):
            if record["bundle"] != f"{index['run_id']}-e{j:03d}":
                raise RedshiftLabError("Unsafe partial failure path")
            path = bundle.parent / record["bundle"]
            if digest((path / "manifest.json").read_bytes()) != record["manifest_sha256"]:
                raise RedshiftLabError("Failure manifest integrity mismatch")
            failure = verify_bundle(path)
            if (failure.get("kind"), failure.get("status")) != ("pilot_request_failure", "failed"):
                raise RedshiftLabError("Unexpected failure evidence")
            if (
                json_bytes(json.loads((path / "config.json").read_text()))
                != json_bytes(cfg.snapshot())
                or json.loads((path / "plan.json").read_text()) != plan
            ):
                raise RedshiftLabError("Failure plan/config mismatch")
            failure_pixels.add(failure["pixel"])
    if index.get("plan_sha256") != digest(json_bytes(plan)):
        raise RedshiftLabError("Pilot plan provenance mismatch")
    if index["queried_development_pixels"] != sorted(
        {r["pixel"] for r in records} | failure_pixels
    ):
        raise RedshiftLabError("Pilot exposed block inventory mismatch")
    rows, ids, byte_total = [], set(), 0
    for i, record in enumerate(records):
        name = record["bundle"]
        expected_name = (
            parent_records[i]["bundle"]
            if i < len(parent_records)
            else f"{index['run_id']}-b{i:03d}"
        )
        if name != expected_name:
            raise RedshiftLabError("Unexpected batch path/order")
        batch = bundle.parent / name
        if digest((batch / "manifest.json").read_bytes()) != record["manifest_sha256"]:
            raise RedshiftLabError("Pilot batch manifest hash mismatch")
        manifest = verify_bundle(batch)
        count = min(plan["batch_rows"], cfg.sample_cap - len(rows))
        pixel = plan["development_pixels"][i // 2]
        program = plan["programs"][i % 2]
        query, mapping = pilot_query(
            snapshot, pixel, program, count, strategy=manifest.get("query_strategy", "inline")
        )
        if (
            manifest.get("kind"),
            manifest.get("status"),
            manifest.get("query_sha256"),
            manifest.get("plan_sha256"),
            manifest.get("config_sha256"),
        ) != (
            "pilot_batch",
            "success",
            digest(query.encode()),
            digest(json_bytes(plan)),
            digest(json_bytes(cfg.snapshot())),
        ):
            raise RedshiftLabError("Pilot batch provenance mismatch")
        if (batch / "query.sql").read_text() != query:
            raise RedshiftLabError("Pilot SQL reproduction mismatch")
        if json.loads((batch / "mapping.json").read_text()) != mapping:
            raise RedshiftLabError("Pilot mapping reproduction mismatch")
        if manifest.get("schema_snapshot_sha256") != digest((bundle / "schema.json").read_bytes()):
            raise RedshiftLabError("Pilot schema provenance mismatch")
        body = read_bounded(batch / "response.csv", cfg.resources.max_response_bytes)
        part, audit = parse_batch(body, mapping, cfg, count, pixel, program)
        byte_total += len(body)
        if audit != record["audit"] or audit != manifest["audit"]:
            raise RedshiftLabError("Pilot join audit mismatch")
        for row in part:
            if row["target_id"] in ids:
                raise RedshiftLabError("Duplicate target across batches")
            ids.add(row["target_id"])
        rows.extend(part)
    if len(rows) != index["row_count"] or len(rows) > cfg.sample_cap:
        raise RedshiftLabError("Pilot row count mismatch")
    if byte_total != index["response_bytes"] or byte_total > plan["max_response_bytes_total"]:
        raise RedshiftLabError("Pilot byte count mismatch")
    return rows, index


def seal_partial_pilot(
    cfg: Config, plan_path: Path, schema_path: Path, root: Path, run_id: str, *, execute=False
) -> dict:
    """Seal a verified prefix only after the cumulative failed-request cap is reached."""
    plan = load_plan(plan_path, cfg)
    snapshot = load_snapshot(schema_path, cfg)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", run_id):
        raise RedshiftLabError("Invalid pilot run-id")
    if not execute:
        return {
            "status": "dry_run",
            "scope": "Offline partial-prefix seal after 20 failed requests",
        }
    failure_paths = sorted((root / "data/raw").glob(f"{run_id}-e*/manifest.json"))
    if len(failure_paths) < 20:
        raise RedshiftLabError("Partial seal requires the cumulative failed-request cap (20)")
    failures = [verify_bundle(p.parent) for p in failure_paths]
    if any(
        m.get("kind") != "pilot_request_failure" or m.get("status") != "failed" for m in failures
    ):
        raise RedshiftLabError("Invalid acquisition failure evidence")
    plan_hash, cfg_hash = digest(json_bytes(plan)), digest(json_bytes(cfg.snapshot()))
    rows, records, byte_total, ids = [], [], 0, set()
    for i in range(plan["max_requests"]):
        batch_id = f"{run_id}-b{i:03d}"
        batch = root / "data/raw" / batch_id
        if not batch.exists():
            break
        m = verify_bundle(batch)
        pixel, program = plan["development_pixels"][i // 2], plan["programs"][i % 2]
        count = min(plan["batch_rows"], cfg.sample_cap - len(rows))
        query, mapping = pilot_query(
            snapshot, pixel, program, count, strategy=m.get("query_strategy", "inline")
        )
        if (
            m.get("kind"),
            m.get("status"),
            m.get("plan_sha256"),
            m.get("config_sha256"),
            m.get("query_sha256"),
            m.get("schema_snapshot_sha256"),
        ) != (
            "pilot_batch",
            "success",
            plan_hash,
            cfg_hash,
            digest(query.encode()),
            digest(schema_path.read_bytes()),
        ):
            raise RedshiftLabError("Partial seal provenance mismatch")
        if (batch / "query.sql").read_text() != query or json.loads(
            (batch / "mapping.json").read_text()
        ) != mapping:
            raise RedshiftLabError("Partial seal query/mapping mismatch")
        body = read_bounded(batch / "response.csv", cfg.resources.max_response_bytes)
        part, audit = parse_batch(body, mapping, cfg, count, pixel, program)
        if audit != m["audit"]:
            raise RedshiftLabError("Partial seal join audit mismatch")
        for row in part:
            if row["target_id"] in ids:
                raise RedshiftLabError("Duplicate target in partial pilot")
            ids.add(row["target_id"])
        rows.extend(part)
        byte_total += len(body)
        records.append(
            {
                "bundle": batch_id,
                "manifest_sha256": digest((batch / "manifest.json").read_bytes()),
                "pixel": pixel,
                "program": program,
                "source_cap": count,
                "audit": audit,
            }
        )
        if len(rows) >= cfg.sample_cap:
            raise RedshiftLabError("Pilot reached full cap; partial seal is inappropriate")
    if not rows or byte_total > plan["max_response_bytes_total"]:
        raise RedshiftLabError("Invalid partial pilot size")
    queried = {r["pixel"] for r in records} | {m["pixel"] for m in failures}
    output = create_bundle(
        root,
        run_id,
        {
            "config.json": json_bytes(cfg.snapshot()),
            "plan.json": json_bytes(plan),
            "batches.json": json_bytes(records),
            "failures.json": json_bytes(
                [
                    {"bundle": p.parent.name, "manifest_sha256": digest(p.read_bytes())}
                    for p in failure_paths
                ]
            ),
            "schema.json": json_bytes(snapshot),
        },
        {
            "kind": "pilot_index",
            "status": "partial",
            "row_count": len(rows),
            "requested_row_cap": cfg.sample_cap,
            "complete_cap": False,
            "acquisition_stopped_reason": "Cumulative 20 failed source requests exhausted",
            "failed_source_requests": len(failures),
            "source_url": cfg.endpoint,
            "spectroscopy_release": cfg.spectroscopy_release,
            "photometry_release": cfg.photometry_release,
            "schema_bundle": str(schema_path.parent),
            "plan_sha256": plan_hash,
            "sampling_design": plan["sampling_design"],
            "response_bytes": byte_total,
            "queried_development_pixels": sorted(queried),
            "runtime": runtime_context(root),
            "scope": "Verified observed prefix; planned 10,000-row acquisition incomplete",
        },
    )
    return {
        "status": "partial",
        "bundle": str(output),
        "row_count": len(rows),
        "requested_rows": cfg.sample_cap,
        "failed_source_requests": len(failures),
    }
