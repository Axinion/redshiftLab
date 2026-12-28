"""Bounded fresh Phase 03 frame; automated QA only, never test-outcome EDA."""

import json
import re
import shutil
import time
import urllib.parse
from datetime import datetime
from pathlib import Path

from redshiftlab.config import QUERY_ENDPOINT, Config, load_config
from redshiftlab.data.pilot import parse_batch, spatial_query
from redshiftlab.data.probe import _request, load_snapshot
from redshiftlab.errors import RedshiftLabError
from redshiftlab.provenance import (
    create_bundle,
    digest,
    json_bytes,
    read_bounded,
    runtime_context,
    verify_bundle,
)


def require_core(cfg: Config):
    if (
        cfg.profile != "core"
        or not 1 <= cfg.sample_cap <= 100000
        or cfg.endpoint != QUERY_ENDPOINT
        or cfg.resources.workers != 1
    ):
        raise RedshiftLabError("Phase 03 frame requires core profile <=100,000, SQL and one worker")


def load_frame_plan(path: Path, cfg: Config, root: Path):
    require_core(cfg)
    p = json.loads(read_bounded(path, 65536))
    expected = {
        "plan_version",
        "run_id",
        "seed",
        "source_row_cap",
        "batch_rows",
        "source_nside",
        "group_nside",
        "order",
        "programs",
        "pixels",
        "max_requests",
        "max_failed_invocations",
        "max_elapsed_seconds",
        "max_response_bytes_total",
        "exposure_bundle",
        "exposure_manifest_sha256",
        "exposure_file_sha256",
        "sampling_design",
    }
    if not isinstance(p, dict) or set(p) != expected:
        raise RedshiftLabError("Unexpected fresh-frame plan")
    for k in (
        "plan_version",
        "seed",
        "source_row_cap",
        "batch_rows",
        "source_nside",
        "group_nside",
        "max_requests",
        "max_failed_invocations",
        "max_elapsed_seconds",
        "max_response_bytes_total",
    ):
        if type(p[k]) is not int:
            raise RedshiftLabError("Frame bounds must be exact integers")
    for k in ("run_id", "exposure_bundle"):
        if not isinstance(p[k], str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", p[k]):
            raise RedshiftLabError("Unsafe frame/exposure identity")
    exposure_path = root / "data/processed" / p["exposure_bundle"]
    if (
        digest((exposure_path / "manifest.json").read_bytes()) != p["exposure_manifest_sha256"]
        or digest((exposure_path / "development_exposure.json").read_bytes())
        != p["exposure_file_sha256"]
    ):
        raise RedshiftLabError("Pilot exposure provenance mismatch")
    exposure = json.loads((exposure_path / "development_exposure.json").read_text())
    cells = p["pixels"]
    if (
        p["plan_version"] != 1
        or p["seed"] != cfg.seed
        or p["source_row_cap"] != cfg.sample_cap
        or not 1 <= p["batch_rows"] <= 1000
        or (p["source_nside"], p["group_nside"], p["order"]) != (64, 8, "nested")
        or p["programs"] != ["bright", "dark"]
        or not isinstance(cells, list)
        or not cells
        or len(cells) > 256
        or len(set(cells)) != len(cells)
        or any(type(x) is not int or not 0 <= x < 768 for x in cells)
        or set(cells) & set(exposure["excluded_from_future_final_test_pixels"])
        or p["max_requests"] != len(cells) * 2
        or not 1 <= p["max_failed_invocations"] <= 40
        or not 1 <= p["max_elapsed_seconds"] <= 3600
        or not 1 <= p["max_response_bytes_total"] <= 134217728
    ):
        raise RedshiftLabError("Frame bounds invalid or pilot sky exclusion violated")
    return p, exposure_path


def frame_query(snapshot, pixel, program, count, *, compact=True, lateral=True):
    query, mapping = spatial_query(
        snapshot, pixel, program, count, strategy="materialized_sky", batch_cap=1000
    )
    if compact:
        columns = sorted({f["source"] for f in mapping if f["table"] == "zpix"})
        before = "WITH bounded_sky AS MATERIALIZED (SELECT * FROM desi_dr1.zpix "
        after = (
            "WITH bounded_sky AS MATERIALIZED (SELECT " + ",".join(columns) + " FROM desi_dr1.zpix "
        )
        if not query.startswith(before):
            raise RedshiftLabError("Unexpected source projection factory")
        query = query.replace(before, after, 1)
    if lateral:
        query = query.replace(
            "LEFT JOIN desi_dr1.photometry AS p ON z.targetid = p.targetid",
            "LEFT JOIN LATERAL (SELECT * FROM desi_dr1.photometry "
            "WHERE targetid = z.targetid LIMIT 2) AS p ON TRUE",
            1,
        )
    return query, mapping


def frame_request(query, cfg):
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


def fetch_frame(cfg: Config, plan_path: Path, schema_path: Path, root: Path, *, execute=False):
    p, _ = load_frame_plan(plan_path, cfg, root)
    snapshot = load_snapshot(schema_path, cfg)
    if not execute:
        return {
            "status": "dry_run",
            "plan": p,
            "scope": "Fresh unexposed split frame; no outcome EDA",
        }
    run_id = p["run_id"]
    final = root / "data/raw" / run_id
    if final.exists():
        rows, m = load_frame(final, root)
        return {"status": m["status"], "bundle": str(final), "source_rows": len(rows)}
    start_path = root / "data/raw" / f"{run_id}-start"
    if not start_path.exists():
        start_path = create_bundle(
            root,
            f"{run_id}-start",
            {
                "config.json": json_bytes(cfg.snapshot()),
                "plan.json": json_bytes(p),
                "schema.json": json_bytes(snapshot),
            },
            {"kind": "frame_start", "status": "started", "runtime": runtime_context(root)},
        )
    start = verify_bundle(start_path)
    for name, value in (
        ("config.json", cfg.snapshot()),
        ("plan.json", p),
        ("schema.json", snapshot),
    ):
        if (start_path / name).read_bytes() != json_bytes(value):
            raise RedshiftLabError("Frame start differs; immutable budget cannot reset")
    deadline = datetime.fromisoformat(start["created_utc"]).timestamp() + p["max_elapsed_seconds"]
    used = sum(
        q.stat().st_size
        for d in (root / "data", root / "artifacts")
        for q in d.rglob("*")
        if q.is_file()
    )
    if (
        shutil.disk_usage(root).free < 6e9
        or used + p["max_response_bytes_total"] + 512 * 1024**2
        > cfg.resources.working_disk_gb * 1e9
    ):
        raise RedshiftLabError("Insufficient configured frame disk headroom")
    records, ids, total, byte_total = [], set(), 0, 0
    started = time.monotonic()
    for pixel in p["pixels"]:
        for program in p["programs"]:
            if total >= cfg.sample_cap:
                break
            count = min(p["batch_rows"], cfg.sample_cap - total)
            query, mapping = frame_query(snapshot, pixel, program, count)
            bid = f"{run_id}-b{len(records):03d}"
            batch = root / "data/raw" / bid
            if batch.exists():
                m = verify_bundle(batch)
                query, mapping = frame_query(
                    snapshot,
                    pixel,
                    program,
                    count,
                    compact=m.get("query_variant", "wide") in {"compact", "lateral"},
                    lateral=m.get("query_variant", "wide") == "lateral",
                )
                if (
                    m.get("kind"),
                    m.get("status"),
                    m.get("plan_sha256"),
                    m.get("query_sha256"),
                ) != ("frame_batch", "success", digest(json_bytes(p)), digest(query.encode())):
                    raise RedshiftLabError("Existing frame batch mismatch")
                body = read_bounded(batch / "response.csv", cfg.resources.max_response_bytes)
            else:
                while True:
                    errors = len(list((root / "data/raw").glob(f"{run_id}-e*/manifest.json")))
                    if (
                        errors >= p["max_failed_invocations"]
                        or time.time() + 2 * cfg.resources.timeout_seconds + 2 >= deadline
                    ):
                        raise RedshiftLabError(
                            "Frame failure/deadline budget exhausted; verified prefix preserved"
                        )
                    if (
                        byte_total + cfg.resources.max_response_bytes
                        > p["max_response_bytes_total"]
                    ):
                        raise RedshiftLabError("Frame aggregate byte budget exhausted")
                    try:
                        response = frame_request(query, cfg)
                        break
                    except RedshiftLabError as exc:
                        create_bundle(
                            root,
                            f"{run_id}-e{errors:03d}",
                            {
                                "query.sql": query.encode(),
                                "config.json": json_bytes(cfg.snapshot()),
                                "plan.json": json_bytes(p),
                            },
                            {
                                "kind": "frame_request_failure",
                                "status": "failed",
                                "pixel": pixel,
                                "program": program,
                                "error": str(exc),
                                "source_rows_retained": total,
                            },
                        )
                        if not str(exc).startswith("Bounded service request failed:"):
                            raise
                        print(
                            json.dumps(
                                {
                                    "event": "frame_transport_failure",
                                    "number": errors + 1,
                                    "source_rows_retained": total,
                                }
                            ),
                            flush=True,
                        )
                        time.sleep(5)
                body = response.body
                try:
                    _, audit = parse_batch(body, mapping, cfg, count, pixel, program)
                except RedshiftLabError as exc:
                    create_bundle(
                        root,
                        bid + "-failed",
                        {
                            "response.csv": body,
                            "query.sql": query.encode(),
                            "mapping.json": json_bytes(mapping),
                        },
                        {
                            "kind": "frame_batch",
                            "status": "failed",
                            "error": str(exc),
                            "retrieved_utc": response.retrieved_utc,
                        },
                    )
                    raise
                batch = create_bundle(
                    root,
                    bid,
                    {
                        "response.csv": body,
                        "query.sql": query.encode(),
                        "mapping.json": json_bytes(mapping),
                    },
                    {
                        "kind": "frame_batch",
                        "status": "success",
                        "plan_sha256": digest(json_bytes(p)),
                        "query_sha256": digest(query.encode()),
                        "query_variant": "lateral",
                        "retrieved_utc": response.retrieved_utc,
                        "pixel": pixel,
                        "program": program,
                        "source_cap": count,
                        "audit": audit,
                        "response": {
                            "attempts": response.attempts,
                            "elapsed_seconds": response.elapsed_seconds,
                        },
                    },
                )
            rows, audit = parse_batch(body, mapping, cfg, count, pixel, program)
            batch_ids = {r["target_id"] for r in rows}
            if batch_ids & ids:
                raise RedshiftLabError("Target repeated across fresh source strata")
            ids.update(batch_ids)
            total += len(rows)
            byte_total += len(body)
            if byte_total > p["max_response_bytes_total"]:
                raise RedshiftLabError("Frame logical bytes exceed cap")
            records.append(
                {
                    "bundle": bid,
                    "manifest_sha256": digest((batch / "manifest.json").read_bytes()),
                    "pixel": pixel,
                    "program": program,
                    "source_cap": count,
                    "audit": audit,
                }
            )
            print(
                json.dumps({"event": "frame_batch", "batch": len(records), "source_rows": total}),
                flush=True,
            )
    failures = [
        {"bundle": q.parent.name, "manifest_sha256": digest(q.read_bytes())}
        for q in sorted((root / "data/raw").glob(f"{run_id}-e*/manifest.json"))
    ]
    final = create_bundle(
        root,
        run_id,
        {
            "config.json": json_bytes(cfg.snapshot()),
            "plan.json": json_bytes(p),
            "schema.json": json_bytes(snapshot),
            "batches.json": json_bytes(records),
            "failures.json": json_bytes(failures),
        },
        {
            "kind": "frame_index",
            "status": "success" if total == cfg.sample_cap else "partial",
            "source_rows": total,
            "complete_cap": total == cfg.sample_cap,
            "response_bytes": byte_total,
            "elapsed_seconds": time.monotonic() - started,
            "runtime": runtime_context(root),
            "schema_bundle": str(schema_path.parent),
            "sampling_design": p["sampling_design"],
        },
    )
    return {
        "status": "success" if total == cfg.sample_cap else "partial",
        "bundle": str(final),
        "source_rows": total,
    }


def load_frame(bundle: Path, root: Path):
    index = verify_bundle(bundle)
    if index.get("transport") == "official_fits":
        from redshiftlab.data.fits_frame import load_official_frame

        return load_official_frame(bundle, root)
    if index.get("kind") != "frame_index" or index.get("status") not in {"success", "partial"}:
        raise RedshiftLabError("Not a completed fresh-frame index")
    cfg = load_config(bundle / "config.json")
    p, _ = load_frame_plan(bundle / "plan.json", cfg, root)
    snapshot = json.loads((bundle / "schema.json").read_text())
    records = json.loads((bundle / "batches.json").read_text())
    if not 1 <= len(records) <= p["max_requests"]:
        raise RedshiftLabError("Invalid frame inventory")
    rows = []
    ids = set()
    byte_total = 0
    for i, r in enumerate(records):
        if r["bundle"] != f"{p['run_id']}-b{i:03d}":
            raise RedshiftLabError("Unsafe frame path/order")
        b = bundle.parent / r["bundle"]
        if digest((b / "manifest.json").read_bytes()) != r["manifest_sha256"]:
            raise RedshiftLabError("Frame manifest hash mismatch")
        m = verify_bundle(b)
        pixel = p["pixels"][i // 2]
        program = p["programs"][i % 2]
        count = min(p["batch_rows"], cfg.sample_cap - len(rows))
        query, mapping = frame_query(
            snapshot,
            pixel,
            program,
            count,
            compact=m.get("query_variant", "wide") in {"compact", "lateral"},
            lateral=m.get("query_variant", "wide") == "lateral",
        )
        if (b / "query.sql").read_text() != query or json.loads(
            (b / "mapping.json").read_text()
        ) != mapping:
            raise RedshiftLabError("Frame query/mapping reproduction mismatch")
        if m.get("plan_sha256") != digest(json_bytes(p)) or m.get("query_sha256") != digest(
            query.encode()
        ):
            raise RedshiftLabError("Frame plan/query provenance mismatch")
        body = read_bounded(b / "response.csv", cfg.resources.max_response_bytes)
        part, audit = parse_batch(body, mapping, cfg, count, pixel, program)
        if audit != m["audit"] or audit != r["audit"]:
            raise RedshiftLabError("Frame join audit mismatch")
        for x in part:
            if x["target_id"] in ids:
                raise RedshiftLabError("Duplicate fresh target")
            ids.add(x["target_id"])
        rows.extend(part)
        byte_total += len(body)
    for i, r in enumerate(json.loads((bundle / "failures.json").read_text())):
        if r["bundle"] != f"{p['run_id']}-e{i:03d}":
            raise RedshiftLabError("Unsafe failure path")
        b = bundle.parent / r["bundle"]
        if digest((b / "manifest.json").read_bytes()) != r["manifest_sha256"]:
            raise RedshiftLabError("Failure hash mismatch")
        m = verify_bundle(b)
        if (
            m.get("kind") != "frame_request_failure"
            or json.loads((b / "plan.json").read_text()) != p
        ):
            raise RedshiftLabError("Frame failure lineage mismatch")
    if (
        len(rows) != index["source_rows"]
        or byte_total != index["response_bytes"]
        or len(rows) > cfg.sample_cap
    ):
        raise RedshiftLabError("Frame count/byte mismatch")
    return rows, index
