import csv
import io
import json
from dataclasses import replace
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from redshiftlab.config import load_config
from redshiftlab.data.pilot import (
    EXTRA_FIELDS,
    fetch_pilot,
    load_pilot,
    seal_partial_pilot,
    selected_fields,
)
from redshiftlab.data.probe import Response
from redshiftlab.data.schema import FIELDS
from redshiftlab.errors import RedshiftLabError
from redshiftlab.pipeline import prepare, reproduce
from redshiftlab.provenance import create_bundle, digest, json_bytes

ROOT = Path(__file__).resolve().parents[2]


def test_complete_synthetic_pilot_reproduction_and_tamper_detection(tmp_path, monkeypatch):
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "mpl"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    tables = {"desi_dr1.zpix": {}, "desi_dr1.photometry": {}}
    for f in (*FIELDS, *EXTRA_FIELDS):
        if f.name == "photsys":
            continue
        tables[f"desi_dr1.{f.table}"][f.source] = {"datatype": f.dtype, "unit": f.unit}
    cfg = replace(load_config(ROOT / "configs/pilot.yaml"), sample_cap=2)
    snapshot = {
        "tables": tables,
        "endpoint": cfg.endpoint,
        "spectroscopy_release": cfg.spectroscopy_release,
        "photometry_release": cfg.photometry_release,
    }
    schema = (
        create_bundle(
            tmp_path,
            "synthetic-schema",
            {"schema.json": json_bytes(snapshot)},
            {"kind": "schema_probe", "status": "success", "evidence_kind": "synthetic_test_only"},
        )
        / "schema.json"
    )
    plan = {
        "plan_version": 1,
        "seed": cfg.seed,
        "source_row_cap": 2,
        "batch_rows": 1,
        "source_nside": 64,
        "development_nside": 8,
        "order": "nested",
        "programs": ["bright", "dark"],
        "development_pixels": [100],
        "max_response_bytes_total": 2097152,
        "max_requests": 2,
        "sampling_design": "Synthetic engineering test; no astronomical findings",
    }
    plan_path = tmp_path / "plan.json"
    plan_path.write_bytes(json_bytes(plan))
    calls = []

    def request(query, config, count):
        i = len(calls)
        program = "bright" if i == 0 else "dark"
        values = {}
        for f in selected_fields(snapshot):
            values[f.name] = {"int64": "1", "float64": "1", "boolean": "t", "string": "unused"}[
                f.dtype
            ]
        target = 9007199254740993 + i
        values.update(
            target_id=str(target),
            matched_photometry_id=str(target),
            ls_id=str(9007199254741000 + i),
            brick_objid=str(i),
            survey="main",
            program=program,
            spectype="GALAXY",
            zwarn="0",
            coadd_fiberstatus="0",
            healpix64="6400",
            z_spec="0.3",
            deltachi2="50",
            release="9010",
            maskbits="0",
            ra_deg="120",
            dec_deg="20",
            wisemask_w1="0",
            wisemask_w2="0",
        )
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=list(values))
        writer.writeheader()
        writer.writerow(values)
        calls.append(query)
        return Response(stream.getvalue().encode(), "2026-12-25T00:00:00Z", "text/csv", 1, 0.01)

    monkeypatch.setattr("redshiftlab.data.pilot.request_batch", request)
    result = fetch_pilot(cfg, plan_path, schema, tmp_path, "synthetic-pilot", execute=True)
    assert result["row_count"] == 2 and len(calls) == 2
    raw = Path(result["bundle"])
    rows, _ = load_pilot(raw)
    assert rows[0]["target_id"] == 9007199254740993
    out = prepare(raw, tmp_path, "synthetic-physics", execute=True)
    assert out["reference_rows"] == 2
    bundle = Path(out["bundle"])
    assert reproduce(bundle)["status"] == "verified"
    features = pq.read_table(bundle / "features_F1.parquet")
    assert "target_id" not in features.column_names and "z_spec" not in features.column_names
    assert pq.read_table(bundle / "reference_ids.parquet")["target_id"].to_pylist() == [
        9007199254740993,
        9007199254740994,
    ]
    exposure = json.loads((bundle / "development_exposure.json").read_text())
    assert 100 in exposure["excluded_from_future_final_test_pixels"]
    with pytest.raises(FileExistsError):
        prepare(raw, tmp_path, "synthetic-physics", execute=True)
    # A failed campaign can be sealed without pretending its planned sample completed.
    with pytest.raises(RedshiftLabError, match="failed-request cap"):
        seal_partial_pilot(cfg, plan_path, schema, tmp_path, "too-early", execute=True)
    original = raw.parent / "synthetic-pilot-b000"
    original_manifest = json.loads((original / "manifest.json").read_text())
    create_bundle(
        tmp_path,
        "synthetic-partial-b000",
        {name: (original / name).read_bytes() for name in original_manifest["files"]},
        original_manifest,
    )
    for i in range(20):
        create_bundle(
            tmp_path,
            f"synthetic-partial-e{i:03d}",
            {"config.json": json_bytes(cfg.snapshot()), "plan.json": json_bytes(plan)},
            {"kind": "pilot_request_failure", "status": "failed", "pixel": 100},
        )
    partial = seal_partial_pilot(
        cfg, plan_path, schema, tmp_path, "synthetic-partial", execute=True
    )
    assert partial["status"] == "partial" and partial["row_count"] == 1
    partial_raw = Path(partial["bundle"])
    assert load_pilot(partial_raw)[1]["complete_cap"] is False
    partial_output = prepare(partial_raw, tmp_path, "partial-physics", execute=True)
    assert partial_output["raw_pilot_status"] == "partial"
    assert reproduce(Path(partial_output["bundle"]))["row_count"] == 1
    # A new bounded campaign must reuse the sealed prefix and verify its failure ancestry.
    from redshiftlab.data.campaign import run_campaign

    campaign = {
        "campaign_version": 1,
        "campaign_id": "continued-pilot",
        "parent_bundle": partial_raw.name,
        "parent_manifest_sha256": digest((partial_raw / "manifest.json").read_bytes()),
        "sampling_plan_sha256": digest(json_bytes(plan)),
        "target_source_rows": 2,
        "max_new_source_rows": 1,
        "max_failed_invocations": 2,
        "max_elapsed_seconds": 120,
        "pause_after_failure_seconds": 0,
        "max_new_logical_strata": 1,
        "max_transport_attempts_upper_bound": 6,
        "authorization": "Synthetic continuation test only",
    }
    campaign_path = tmp_path / "campaign.json"
    campaign_path.write_bytes(json_bytes(campaign))
    transport_calls = []

    def intermittent_request(query, config, count):
        transport_calls.append(query)
        if len(transport_calls) == 1:
            raise RedshiftLabError("Bounded service request failed: synthetic timeout")
        return request(query, config, count)

    monkeypatch.setattr("redshiftlab.data.pilot.request_batch", intermittent_request)
    continued = run_campaign(cfg, plan_path, schema, campaign_path, tmp_path, execute=True)
    assert continued["status"] == "success" and continued["row_count"] == 2
    assert continued["new_source_rows"] == 1 and continued["new_failed_invocations"] == 1
    assert len(transport_calls) == 2  # No request for the inherited source row.
    child_rows, child_manifest = load_pilot(Path(continued["bundle"]))
    assert child_rows[0] == rows[0]
    assert child_manifest["parent_pilot"]["reused_batch_count"] == 1
    continued_output = prepare(
        Path(continued["bundle"]), tmp_path, "continued-physics", execute=True
    )
    assert reproduce(Path(continued_output["bundle"]))["row_count"] == 2
    assert run_campaign(cfg, plan_path, schema, campaign_path, tmp_path, execute=True) == continued
    assert len(transport_calls) == 2  # A completed campaign never restarts network work.
    altered = {**campaign, "max_elapsed_seconds": 121}
    campaign_path.write_bytes(json_bytes(altered))
    with pytest.raises(RedshiftLabError, match="deadline cannot be reset"):
        run_campaign(cfg, plan_path, schema, campaign_path, tmp_path, execute=True)
    parent_failure = partial_raw.parent / "synthetic-partial-e000" / "plan.json"
    saved = parent_failure.read_bytes()
    parent_failure.write_bytes(saved + b" ")
    with pytest.raises(RedshiftLabError, match="integrity mismatch"):
        load_pilot(Path(continued["bundle"]))
    parent_failure.write_bytes(saved)
    with (bundle / "audit.json").open("ab") as f:
        f.write(b" ")
    with pytest.raises(RedshiftLabError, match="hash mismatch"):
        reproduce(bundle)
