import json
from dataclasses import replace
from pathlib import Path

import pytest

from redshiftlab.config import load_config
from redshiftlab.data.frame import frame_query, load_frame_plan, require_core
from redshiftlab.data.pilot import EXTRA_FIELDS, pilot_query
from redshiftlab.data.schema import FIELDS
from redshiftlab.errors import RedshiftLabError
from redshiftlab.provenance import digest, json_bytes

ROOT = Path(__file__).resolve().parents[2]


def test_core_query_bounds_and_pilot_guard():
    tables = {"desi_dr1.zpix": {}, "desi_dr1.photometry": {}}
    for f in (*FIELDS, *EXTRA_FIELDS):
        tables[f"desi_dr1.{f.table}"][f.source] = {}
    query, mapping = frame_query({"tables": tables}, 100, "bright", 1000)
    assert "MATERIALIZED" in query and "LIMIT 1000) AS z" in query and query.endswith("LIMIT 2001")
    assert "zwarn = 0" not in query
    assert "target_id" in {f["name"] for f in mapping}
    with pytest.raises(RedshiftLabError):
        frame_query({"tables": tables}, 100, "bright", 1001)
    with pytest.raises(RedshiftLabError):
        pilot_query({"tables": tables}, 100, "bright", 1000)
    cfg = load_config(ROOT / "configs/core.yaml")
    require_core(cfg)
    with pytest.raises(RedshiftLabError):
        require_core(replace(cfg, sample_cap=100001))


def test_plan_rejects_exposed_cells_and_scope_expansion(tmp_path):
    cfg = load_config(ROOT / "configs/core.yaml")
    p = json.loads((ROOT / "configs/phase03_acquisition.json").read_text())
    exposure = tmp_path / "data/processed" / p["exposure_bundle"]
    exposure.mkdir(parents=True)
    (exposure / "manifest.json").write_bytes(b"{}")
    (exposure / "development_exposure.json").write_bytes(
        json_bytes({"excluded_from_future_final_test_pixels": [100]})
    )
    p.update(
        exposure_manifest_sha256=digest(b"{}"),
        exposure_file_sha256=digest((exposure / "development_exposure.json").read_bytes()),
        pixels=[101],
        max_requests=2,
    )
    path = tmp_path / "plan.json"
    path.write_bytes(json_bytes(p))
    assert load_frame_plan(path, cfg, tmp_path)[0]["pixels"] == [101]
    for changes in (
        {"pixels": [100]},
        {"batch_rows": 1001},
        {"max_failed_invocations": 41},
        {"max_elapsed_seconds": 3601},
        {"source_row_cap": 100001},
        {"pixels": [101, 101], "max_requests": 4},
    ):
        path.write_bytes(json_bytes({**p, **changes}))
        with pytest.raises(RedshiftLabError):
            load_frame_plan(path, cfg, tmp_path)


def test_frame_offline_acquisition_and_reproduction(tmp_path, monkeypatch):
    import csv
    import io

    from redshiftlab.data.frame import fetch_frame, load_frame
    from redshiftlab.data.probe import Response
    from redshiftlab.provenance import create_bundle

    cfg = replace(load_config(ROOT / "configs/core.yaml"), sample_cap=2)
    p = json.loads((ROOT / "configs/phase03_acquisition.json").read_text())
    exposure = tmp_path / "data/processed" / p["exposure_bundle"]
    exposure.mkdir(parents=True)
    (exposure / "manifest.json").write_bytes(b"{}")
    (exposure / "development_exposure.json").write_bytes(
        json_bytes({"excluded_from_future_final_test_pixels": [101]})
    )
    p.update(
        source_row_cap=2,
        batch_rows=1,
        pixels=[100],
        max_requests=2,
        exposure_manifest_sha256=digest(b"{}"),
        exposure_file_sha256=digest((exposure / "development_exposure.json").read_bytes()),
    )
    p["sampling_design"] = "Synthetic engineering fixture; no astronomical data or findings"
    plan = tmp_path / "plan.json"
    plan.write_bytes(json_bytes(p))
    tables = {"desi_dr1.zpix": {}, "desi_dr1.photometry": {}}
    for f in (*FIELDS, *EXTRA_FIELDS):
        tables[f"desi_dr1.{f.table}"][f.source] = {}
    snapshot = {
        "tables": tables,
        "endpoint": cfg.endpoint,
        "spectroscopy_release": cfg.spectroscopy_release,
        "photometry_release": cfg.photometry_release,
    }
    schema = (
        create_bundle(
            tmp_path,
            "schema",
            {"schema.json": json_bytes(snapshot)},
            {"kind": "schema_probe", "status": "success"},
        )
        / "schema.json"
    )
    calls = []

    def request(query, config):
        i = len(calls)
        _, fields = frame_query(snapshot, 100, "bright" if i == 0 else "dark", 1)
        values = {
            f["name"]: {"int64": "1", "float64": "1", "boolean": "t", "string": "unused"}[
                f["dtype"]
            ]
            for f in fields
        }
        values.update(
            target_id=str(9007199254740993 + i),
            matched_photometry_id=str(9007199254740993 + i),
            ls_id=str(9007199254741993 + i),
            survey="main",
            spectype="GALAXY",
            program="bright" if i == 0 else "dark",
            healpix64="6400",
        )
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=list(values))
        writer.writeheader()
        writer.writerow(values)
        calls.append(query)
        return Response(stream.getvalue().encode(), "2026-12-25T00:00:00Z", "text/csv", 1, 0.01)

    monkeypatch.setattr("redshiftlab.data.frame.frame_request", request)
    result = fetch_frame(cfg, plan, schema, tmp_path, execute=True)
    assert result["source_rows"] == 2 and len(calls) == 2
    rows, _ = load_frame(Path(result["bundle"]), tmp_path)
    assert rows[0]["target_id"] == 9007199254740993
    assert "SELECT * FROM desi_dr1.zpix" not in calls[0]
    assert fetch_frame(cfg, plan, schema, tmp_path, execute=True)["source_rows"] == 2
    assert len(calls) == 2
