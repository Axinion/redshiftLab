import csv
import io
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from astropy import units as u
from astropy_healpix import HEALPix

from redshiftlab.config import load_config
from redshiftlab.data.frame import fetch_frame, frame_query, load_frame
from redshiftlab.data.pilot import EXTRA_FIELDS
from redshiftlab.data.probe import Response
from redshiftlab.data.schema import BANDS, FIELDS
from redshiftlab.errors import PhaseBoundaryError, RedshiftLabError
from redshiftlab.provenance import create_bundle, digest, json_bytes
from redshiftlab.splits.bundle import (
    create_benchmark,
    load_covariates,
    load_labels,
    partition_rows,
    verify_benchmark,
)

ROOT = Path(__file__).resolve().parents[2]


def test_offline_spatial_selection_blinding_and_reproduction(tmp_path, monkeypatch):
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "mpl"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    pilot = tmp_path / "data/processed/synthetic-pilot"
    pilot.mkdir(parents=True)
    ex = {
        "excluded_from_future_final_test_pixels": [700],
        "earlier_probe_target_ids": [123],
        "earlier_probe_imaging_ids": [456],
    }
    (pilot / "development_exposure.json").write_bytes(json_bytes(ex))
    pq.write_table(
        pa.table(
            {
                "target_id": pa.array([123], type=pa.int64()),
                "ls_id": pa.array([456], type=pa.int64()),
                "release": [9010],
                "brickid": [1],
                "brick_objid": [1],
            }
        ),
        pilot / "exposed_identity_keys.parquet",
    )
    manifest = {
        "kind": "physics_pilot",
        "status": "success",
        "files": {
            p.name: {"bytes": p.stat().st_size, "sha256": digest(p.read_bytes())}
            for p in pilot.iterdir()
        },
    }
    (pilot / "manifest.json").write_bytes(json_bytes(manifest))
    cfg = replace(load_config(ROOT / "configs/core.yaml"), sample_cap=2000)
    plan = json.loads((ROOT / "configs/phase03_acquisition.json").read_text())
    plan.update(
        run_id="synthetic-frame",
        source_row_cap=2000,
        batch_rows=50,
        pixels=list(range(100, 120)),
        max_requests=40,
        exposure_bundle=pilot.name,
        exposure_manifest_sha256=digest((pilot / "manifest.json").read_bytes()),
        exposure_file_sha256=digest((pilot / "development_exposure.json").read_bytes()),
    )
    plan["sampling_design"] = "Synthetic engineering fixture; no astronomical data or findings"
    pp = tmp_path / "plan.json"
    pp.write_bytes(json_bytes(plan))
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
            "synthetic-schema",
            {"schema.json": json_bytes(snapshot)},
            {"kind": "schema_probe", "status": "success"},
        )
        / "schema.json"
    )
    calls = []
    hp8 = HEALPix(nside=8, order="nested")
    hp64 = HEALPix(nside=64, order="nested")

    def request(query, config):
        batch = len(calls)
        pixel = 100 + batch // 2
        program = "bright" if batch % 2 == 0 else "dark"
        _, mapping = frame_query(snapshot, pixel, program, 50)
        lon, lat = hp8.healpix_to_lonlat(pixel)
        fine = int(hp64.lonlat_to_healpix(lon, lat))
        values = []
        for j in range(50):
            i = batch * 50 + j
            tid = 9007199254740993 + i
            row = {
                f["name"]: {"int64": "1", "float64": "1", "boolean": "t", "string": "unused"}[
                    f["dtype"]
                ]
                for f in mapping
            }
            row.update(
                target_id=str(tid),
                matched_photometry_id=str(tid),
                ls_id=str(tid + 100000),
                release="9010" if pixel % 2 else "9011",
                brickid=str(pixel + 1),
                brick_objid=str(batch % 2 * 50 + j),
                ra_deg=str(lon.to_value(u.deg)),
                dec_deg=str(lat.to_value(u.deg)),
                healpix64=str(fine),
                survey="main",
                program=program,
                spectype="GALAXY",
                zwarn="0",
                coadd_fiberstatus="0",
                z_spec=str(0.2 + 0.001 * j),
                zerr=".0001",
                deltachi2="100",
                maskbits="0",
                bgs_target="1",
                desi_target=str(1 << 60),
                wisemask_w1="0",
                wisemask_w2="1" if j % 29 == 0 else "0",
            )
            for b in BANDS:
                row.update({f"flux_{b}": "10", f"ivar_{b}": "4", f"mw_transmission_{b}": "1"})
            row["flux_r"] = str(-0.1 if j % 23 == 0 else 10 ** ((22.5 - (17 + 6 * j / 49)) / 2.5))
            values.append(row)
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=list(values[0]))
        writer.writeheader()
        writer.writerows(values)
        calls.append(query)
        return Response(stream.getvalue().encode(), "2026-12-25T00:00:00Z", "text/csv", 1, 0.001)

    monkeypatch.setattr("redshiftlab.data.frame.frame_request", request)
    frame = Path(fetch_frame(cfg, pp, schema, tmp_path, execute=True)["bundle"])
    sc = json.loads((ROOT / "configs/phase03_split.json").read_text())
    sc.update(
        run_id="synthetic-benchmark",
        pilot_exposure_manifest_sha256=digest((pilot / "manifest.json").read_bytes()),
    )
    sp = tmp_path / "split.json"
    sp.write_bytes(json_bytes(sc))
    result = create_benchmark(frame, sp, pilot, tmp_path, execute=True)
    bundle = Path(result["bundle"])
    assert result["reference_rows"] == 2000 and result["final_test_state"] == "closed"
    assert verify_benchmark(bundle)["status"] == "verified"
    source_rows, _ = load_frame(frame, tmp_path)
    original_partition = partition_rows(source_rows, pilot, sc)
    changed_rows = [dict(r) for r in source_rows]
    for i, r in enumerate(changed_rows):
        if original_partition[6][i] in {"test", "adaptation", "calibration"}:
            r["z_spec"] = 1.2  # Still eligible, but deliberately different closed outcomes.
    changed_partition = partition_rows(changed_rows, pilot, sc)
    np.testing.assert_array_equal(original_partition[6], changed_partition[6])
    assert original_partition[7] == changed_partition[7]
    # Pilot exact/photometric/spatial keys and cross-block repeated imaging are all rejected.
    blocked = [dict(r) for r in source_rows]
    blocked[0].update(target_id=123, matched_photometry_id=123)
    blocked[1]["ls_id"] = 456
    blocked[2].update(release=9010, brickid=1, brick_objid=1)
    lon, lat = hp8.healpix_to_lonlat(700)
    blocked[3].update(ra_deg=lon.to_value(u.deg), dec_deg=lat.to_value(u.deg))
    blocked[200]["ls_id"] = blocked[300]["ls_id"]
    rejected = partition_rows(blocked, pilot, sc)
    assert all(rejected[6][i] == "excluded" for i in (0, 1, 2, 3, 200, 300))
    assert set(pq.read_table(bundle / "identities.parquet")["sky_group"].to_pylist()).isdisjoint(
        {700}
    )
    assert load_covariates(bundle, "train").num_rows == result["role_counts"]["train"]
    assert load_labels(bundle, "train").column_names == ["target_id", "z_spec"]
    for role in ("test", "calibration", "adaptation"):
        with pytest.raises(PhaseBoundaryError):
            load_labels(bundle, role)
    with pytest.raises(PhaseBoundaryError):
        load_covariates(bundle, "test")
    # Verification may read identity columns from closed files; never label values.
    original = pq.read_table
    reads = []

    def spy(path, *args, **kwargs):
        if "/private/labels_" in str(path):
            reads.append((str(path), kwargs.get("columns")))
        return original(path, *args, **kwargs)

    monkeypatch.setattr(pq, "read_table", spy)
    verify_benchmark(bundle)
    assert reads and all(cols == ["target_id"] for _, cols in reads)
    # A second deterministic build preserves exact role IDs and selection draws.
    sc["run_id"] = "synthetic-replay"
    sp.write_bytes(json_bytes(sc))
    replay = Path(create_benchmark(frame, sp, pilot, tmp_path, execute=True)["bundle"])
    for name in (
        "groups.parquet",
        "selection_design.json",
        "selection_summary.json",
        "overlap.json",
    ):
        assert (bundle / name).read_bytes() == (replay / name).read_bytes()
    path = bundle / "selections/train_moderate_17.parquet"
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(RedshiftLabError, match="integrity"):
        verify_benchmark(bundle)
