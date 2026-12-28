"""Synthetic native FITS fixtures; never astronomical counts or gate evidence."""

import io
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from astropy.io import fits

from redshiftlab.config import load_config
from redshiftlab.data.fits_frame import Extractor, PhotometryCatalog, fetch_official_frame
from redshiftlab.data.fits_io import RangeClient
from redshiftlab.data.frame import load_frame
from redshiftlab.data.pilot import EXTRA_FIELDS, parse_batch, selected_fields
from redshiftlab.data.schema import FIELDS
from redshiftlab.errors import RedshiftLabError
from redshiftlab.provenance import digest

ROOT = Path(__file__).resolve().parents[2]
BASE = 2**53 + 1


def native_fixture(tmp_path, *, duplicate=False):
    tables = {"desi_dr1.zpix": {}, "desi_dr1.photometry": {}}
    for f in (*FIELDS, *EXTRA_FIELDS):
        if f.name != "photsys":
            tables[f"desi_dr1.{f.table}"][f.source] = {}
    mapping = [f.__dict__ for f in selected_fields({"tables": tables})]
    source_names = ["targetid", "survey", "program", "healpix"]
    source_names += ["objtype"]
    source_names += sorted(
        {f["source"] for f in mapping if f["table"] == "zpix"} - set(source_names)
    )
    source_fields = {f["source"]: f for f in mapping if f["table"] == "zpix"}
    source_fields["objtype"] = {"dtype": "string"}
    tids = [-123, BASE + 100, BASE + 200, BASE - 5, BASE + 1, BASE + 2, BASE + 3]
    pix = [6400, 6400, 6400, 6401, 6401, 6401, 6401]
    specs = ["GALAXY", "GALAXY", "GALAXY", "GALAXY", "GALAXY", "GALAXY", "STAR"]
    prim = [True, True, False, True, True, True, True]

    def fmt(name, field):
        if name == "survey":
            return "7A"
        if name == "program":
            return "6A"
        if name == "healpix":
            return "J"
        return {"int64": "K", "float64": "D", "boolean": "L", "string": "8A"}[field["dtype"]]

    source_columns = []
    for name in source_names:
        f = source_fields[name]
        values = {
            "int64": [1] * 7,
            "float64": [0.3] * 7,
            "boolean": [True] * 7,
            "string": ["unused"] * 7,
        }[f["dtype"]]
        values = {
            "targetid": tids,
            "survey": ["main"] * 7,
            "program": ["bright"] * 7,
            "healpix": pix,
            "spectype": specs,
            "zcat_primary": prim,
            "zwarn": [0, 0, 0, 0, 9, 0, 0],
            "objtype": ["SKY"] + ["TGT"] * 6,
        }.get(name, values)
        source_columns.append(fits.Column(name=name.upper(), format=fmt(name, f), array=values))
    source_table = fits.BinTableHDU.from_columns(source_columns, name="ZCATALOG")
    source_primary = fits.PrimaryHDU()
    stream = io.BytesIO()
    fits.HDUList([source_primary, source_table]).writeto(stream)
    source_body = stream.getvalue()
    first = source_primary.header.tostring().encode()
    second = source_table.header.tostring().encode()
    (tmp_path / "primary.hdr").write_bytes(first)
    (tmp_path / "table.hdr").write_bytes(second)
    phot_fields = {f["source"]: f for f in mapping if f["table"] == "photometry"}
    phot_columns = []
    for name, f in phot_fields.items():
        alias = {"morphtype": "type", "brick_objid": "objid"}.get(name, name)
        values = {
            "int64": np.ones(2000, dtype=np.int64),
            "float64": np.ones(2000),
            "boolean": np.ones(2000, dtype=bool),
            "string": ["PSF"] * 2000,
        }[f["dtype"]]
        if name == "targetid":
            values = BASE + np.arange(2000, dtype=np.int64)
            if duplicate:
                values[256] = values[255]
        elif name == "ls_id":
            values = BASE + 10000 + np.arange(2000, dtype=np.int64)
        elif name == "release":
            values = np.full(2000, 9010)
        phot_columns.append(fits.Column(name=alias.upper(), format=fmt(name, f), array=values))
    phot = fits.BinTableHDU.from_columns(phot_columns, name="TRACTORPHOT")
    phot.header["FILENSID"] = 4
    phot.header["FILENEST"] = True
    phot.header["FILEHPIX"] = 25
    stream = io.BytesIO()
    fits.HDUList([fits.PrimaryHDU(), phot]).writeto(stream)
    source_url = "https://desidata.s3.amazonaws.com/dr1/synthetic-source.fits"
    phot_base = "https://desidata.s3.amazonaws.com/dr1/synthetic-phot/"
    objects = {
        source_url: source_body,
        phot_base + "tractorphot-nside4-hp025-iron.fits": stream.getvalue(),
    }
    calls = []

    def transport(url, lo, hi, etag):
        body = objects[url]
        calls.append((url, lo, hi))
        assert etag in {None, '"synthetic-v1"'}
        headers = f'Content-Range: bytes {lo}-{hi}/{len(body)}\r\nETag: "synthetic-v1"\r\n'.encode()
        return body[lo : hi + 1], headers, "206", 0, ""

    plan = {
        "run_id": "native-synthetic",
        "require_target_object": True,
        "max_wall_seconds": 7200,
        "max_physical_response_bytes": 10000000,
        "working_budget_bytes": 5000000000,
        "max_response_bytes": 1048576,
        "max_http_requests": 500,
        "max_failed_http": 3,
        "max_consecutive_failures": 2,
        "timeout_seconds": 20,
        "memory_cache_pages": 2,
        "source_url": source_url,
        "source_etag": '"synthetic-v1"',
        "source_object_bytes": len(source_body),
        "source_primary_header": "primary.hdr",
        "source_table_header": "table.hdr",
        "source_headers_sha256": digest(first + second),
        "source_chunk_rows": 2,
        "max_partition_rows": 1000,
        "photometry_base": phot_base,
        "photometry_page_rows": 256,
        "max_canonical_csv_bytes": 134217728,
        "sampling_plan": {
            "pixels": [100],
            "programs": ["bright", "dark"],
            "max_requests": 2,
            "batch_rows": 3,
        },
    }
    return plan, mapping, transport, calls, tables


@pytest.mark.parametrize("compressed", [False, True])
def test_native_sampling_left_join_offline_replay_and_exact_ids(tmp_path, monkeypatch, compressed):
    monkeypatch.delenv("REDSHIFTLAB_OFFLINE", raising=False)
    plan, mapping, transport, calls, _ = native_fixture(tmp_path)
    if compressed:
        plan.update(archive_encoding="gzip", max_archive_response_bytes=10000000)
    client = RangeClient(tmp_path, plan, execute=True, transport=transport)
    extractor = Extractor(client, mapping)
    body, audit = extractor.batch(100, "bright", 3)
    cfg = replace(load_config(ROOT / "configs/core.yaml"), sample_cap=3)
    rows, counts = parse_batch(body, mapping, cfg, 3, 100, "bright")
    assert [r["target_id"] for r in rows] == [BASE - 5, BASE + 1, BASE + 2]
    assert rows[1]["zwarn"] == 9  # Preserve raw bad QA before role allocation.
    assert rows[0]["matched_photometry_id"] is None
    assert counts["matched_rows"] == 2 and counts["unmatched_rows"] == 1
    assert audit["raw_partition_rows"] == 7 and audit["source_candidates_before_cap"] == 4
    n = len(calls)
    offline = RangeClient(tmp_path, plan, offline=True)
    offline.deadline = 0  # Expired network clock must not prevent immutable offline replay.
    assert Extractor(offline, mapping).batch(100, "bright", 3) == (body, audit)
    assert len(calls) == n
    with pytest.raises(RedshiftLabError, match="Offline"):
        offline.get(plan["source_url"], 70000, 70007)


@pytest.mark.parametrize("sample_cap", [3, 4])
def test_native_index_roundtrip_dispatch(tmp_path, monkeypatch, sample_cap):
    import redshiftlab.data.fits_frame as module
    from redshiftlab.provenance import create_bundle, json_bytes

    monkeypatch.delenv("REDSHIFTLAB_OFFLINE", raising=False)
    plan, _, transport, calls, tables = native_fixture(tmp_path)
    cfg = replace(load_config(ROOT / "configs/core.yaml"), sample_cap=sample_cap)
    schema = (
        create_bundle(
            tmp_path,
            "synthetic-schema",
            {"schema.json": json_bytes({"tables": tables})},
            {"kind": "synthetic_schema"},
        )
        / "schema.json"
    )
    plan["canonical_schema"] = str(schema.relative_to(tmp_path))
    monkeypatch.setattr(module, "load_plan", lambda *a: (plan, cfg))
    actual_client = RangeClient
    monkeypatch.setattr(
        module, "RangeClient", lambda *a, **kw: actual_client(*a, transport=transport, **kw)
    )
    result = fetch_official_frame(tmp_path / "plan.json", tmp_path, execute=True)
    n = len(calls)
    rows, manifest = load_frame(Path(result["bundle"]), tmp_path)
    assert len(rows) == 3 and manifest["complete_cap"] == (sample_cap == 3)
    assert manifest["transport"] == "official_fits"
    assert len(calls) == n
    assert fetch_official_frame(tmp_path / "plan.json", tmp_path, execute=True)["source_rows"] == 3
    assert len(calls) == n
    import json

    checkpoint = create_bundle(
        tmp_path,
        "synthetic-checkpoint",
        {
            "plan.json": json_bytes(plan),
            "batches.json": json_bytes(
                json.loads((Path(result["bundle"]) / "batches.json").read_text())[:1]
            ),
            "ranges.json": (Path(result["bundle"]) / "ranges.json").read_bytes(),
        },
        {"kind": "official_frame_checkpoint"},
    )
    original_plan = plan
    plan = {
        **plan,
        "run_id": "native-compressed-child",
        "parent_halt": checkpoint.name,
        "parent_halt_manifest_sha256": digest((checkpoint / "manifest.json").read_bytes()),
        "budget_start_bundle": "native-synthetic-start",
        "archive_encoding": "gzip",
        "max_archive_response_bytes": 10000000,
    }
    child = fetch_official_frame(tmp_path / "plan.json", tmp_path, execute=True)
    child_rows, _ = load_frame(Path(child["bundle"]), tmp_path)
    assert rows == child_rows and len(calls) == n
    refs = json.loads((Path(child["bundle"]) / "batches.json").read_text())
    assert refs[0]["bundle"] == original_plan["run_id"] + "-b000"
    if sample_cap == 4:
        assert refs[1]["bundle"] == "native-compressed-child-b001"


def test_native_photometry_duplicate_across_page_boundary_halts(tmp_path, monkeypatch):
    monkeypatch.delenv("REDSHIFTLAB_OFFLINE", raising=False)
    plan, mapping, transport, _, _ = native_fixture(tmp_path, duplicate=True)
    client = RangeClient(tmp_path, plan, execute=True, transport=transport)
    phot = PhotometryCatalog(client, 25, mapping)
    with pytest.raises(RedshiftLabError, match="duplicate|Nonunique"):
        phot.lookup(BASE + 255)


def test_range_failure_reservation_bounds_and_tamper(tmp_path, monkeypatch):
    monkeypatch.delenv("REDSHIFTLAB_OFFLINE", raising=False)
    plan, _, transport, _, _ = native_fixture(tmp_path)
    plan["max_http_requests"] = 2
    client = RangeClient(tmp_path, plan, execute=True, transport=transport)
    body, _ = client.get(plan["source_url"], 0, 31, etag='"synthetic-v1"')
    with pytest.raises(RedshiftLabError, match="identity"):
        client.get(plan["source_url"], 0, 31, etag='"different"')
    client.transport = lambda *a: (b"x", b"", "200", 0, "")
    with pytest.raises(RedshiftLabError, match="Official range request failed"):
        client.get(plan["source_url"], 32, 32)
    with pytest.raises(RedshiftLabError, match="budget"):
        client.get(plan["source_url"], 33, 33)
    assert client.sequence == 2 and client.failed == 1
    assert RangeClient(tmp_path, plan, offline=True).get(plan["source_url"], 0, 31)[0] == body
    p = tmp_path / "data/raw/native-synthetic-r00000/response.bin"
    p.write_bytes(b"X" * 32)
    with pytest.raises(RedshiftLabError, match="integrity"):
        RangeClient(tmp_path, plan, offline=True)


def test_parent_ranges_preserve_cumulative_budget_and_original_deadline(tmp_path, monkeypatch):
    from redshiftlab.provenance import create_bundle, json_bytes

    monkeypatch.delenv("REDSHIFTLAB_OFFLINE", raising=False)
    plan, _, transport, calls, _ = native_fixture(tmp_path)
    parent = RangeClient(tmp_path, plan, execute=True, transport=transport)
    original, _ = parent.get(plan["source_url"], 0, 31)
    halt = create_bundle(
        tmp_path,
        "synthetic-halt",
        {"ranges.json": json_bytes(parent.history)},
        {"kind": "official_frame_halt", "retained_source_rows": 0},
    )
    child_plan = {
        **plan,
        "run_id": "native-child",
        "parent_halt": halt.name,
        "parent_halt_manifest_sha256": digest((halt / "manifest.json").read_bytes()),
        "budget_start_bundle": "native-synthetic-start",
    }
    child = RangeClient(tmp_path, child_plan, execute=True, transport=transport)
    assert child.deadline == parent.deadline
    assert child.sequence == parent.sequence == 1 and child.bytes == parent.bytes == 32
    assert child.history == parent.history
    assert child.get(plan["source_url"], 0, 31)[0] == original and len(calls) == 1
    child.get(plan["source_url"], 32, 39)
    assert child.sequence == 2 and child.bytes == 40
    assert (tmp_path / "data/raw/native-child-q00001/manifest.json").exists()
    reloaded = RangeClient(tmp_path, child_plan, offline=True)
    assert reloaded.sequence == 2 and reloaded.bytes == 40 and reloaded.deadline == parent.deadline


def test_keepalive_rejects_ignored_range_before_read_and_reuses_connection(tmp_path, monkeypatch):
    import redshiftlab.data.fits_io as module

    monkeypatch.delenv("REDSHIFTLAB_OFFLINE", raising=False)
    plan, _, transport, calls, _ = native_fixture(tmp_path)
    plan.update(
        transport="https_keepalive", archive_encoding="gzip", max_archive_response_bytes=10000000
    )
    connections = []

    class Response:
        def __init__(self, body, headers, status):
            self.body, self.headers, self.status = body, headers, status

        def getheaders(self):
            return self.headers.items()

        def getheader(self, key, default=None):
            return self.headers.get(key, default)

        def read(self, count):
            assert self.status == 206  # An ignored Range must never be downloaded.
            result, self.body = self.body[:count], self.body[count:]
            return result

    class Connection:
        sock = None

        def __init__(self, *a, **kw):
            connections.append(self)

        def request(self, method, path, headers):
            lo, hi = map(int, headers["Range"].removeprefix("bytes=").split("-"))
            body, _, _, _, _ = transport(plan["source_url"], lo, hi, None)
            self.response = Response(
                body,
                {
                    "Content-Length": str(len(body)),
                    "Content-Range": f"bytes {lo}-{hi}/100000",
                    "ETag": '"synthetic-v1"',
                },
                206 if len(calls) <= 2 else 200,
            )

        def getresponse(self):
            return self.response

        def close(self):
            pass

    monkeypatch.setattr(module.http.client, "HTTPSConnection", Connection)
    client = RangeClient(tmp_path, plan, execute=True)
    first = client.get(plan["source_url"], 0, 31)[0]
    client.get(plan["source_url"], 32, 63)
    assert len(connections) == 1
    with pytest.raises(RedshiftLabError, match="Official range request failed"):
        client.get(plan["source_url"], 64, 95)
    assert client.failed == 1 and client.connection is None
    assert RangeClient(tmp_path, plan, offline=True).get(plan["source_url"], 0, 31)[0] == first
