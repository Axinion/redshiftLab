"""Offline Phase03 acceptance checks; no human-facing outcome values are exported."""

import io
import json
import os
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from astropy.io import fits

from redshiftlab.data.fits_frame import SourceCatalog, load_plan
from redshiftlab.data.fits_io import RangeClient, columns, decode, fetch_headers
from redshiftlab.data.frame import load_frame
from redshiftlab.data.pilot import selected_fields
from redshiftlab.data.quality import quality_audit
from redshiftlab.errors import PhaseBoundaryError
from redshiftlab.features.physics import physical_photometry
from redshiftlab.pipeline import _photometry
from redshiftlab.provenance import digest, json_bytes, runtime_context, utc_now, verify_bundle
from redshiftlab.splits.bundle import load_covariates, load_labels, verify_benchmark

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
os.environ["REDSHIFTLAB_OFFLINE"] = "1"


def independent_decode(body, primary, header, names):
    """Reconstitute only a saved bounded range as a local table for Astropy."""
    h = header.copy()
    h["NAXIS2"] = len(body) // h["NAXIS1"]
    payload = primary.tostring().encode() + h.tostring().encode() + body
    payload += b"\0" * (-len(payload) % 2880)
    native = decode(body, columns(header), header["NAXIS1"], names)
    with fits.open(io.BytesIO(payload), memmap=False) as hdus:
        for name in names:
            expected, actual = hdus[1].data[name.upper()], native[name]
            if actual.dtype.kind in "US":
                expected = np.array([str(x).rstrip("\0 ") for x in expected])
                assert np.array_equal(expected, actual), name
            elif actual.dtype.kind == "f":
                assert np.array_equal(expected, actual, equal_nan=True), name
            else:
                assert np.array_equal(expected, actual), name
    return {"rows": h["NAXIS2"], "fields": len(names), "all_equal": True}


def main():
    began = time.monotonic()
    plan, cfg = load_plan(ROOT / "configs/phase03_fits05_compressed.json", ROOT)
    frame = ROOT / "data/raw" / plan["run_id"]
    benchmark = ROOT / "data/benchmarks/phase03-benchmark-v1"
    rows, frame_manifest = load_frame(frame, ROOT)
    assert len(rows) == cfg.sample_cap == 100000 and frame_manifest["complete_cap"]
    qa_flags, qa_report = quality_audit(
        rows, physical_photometry(_photometry(rows)), z_min=cfg.z_min, z_max=cfg.z_max
    )
    raw_ids = [r["target_id"] for r in rows]
    qa_report["quality_scope"] = (
        "Predeclared fresh-frame row-quality counts before metadata/spatial exclusions; "
        "no outcome EDA"
    )
    qa_report["objtype_limitation"] = (
        "Exact OBJTYPE=TGT applied in official source before unchanged cap; "
        "historical pilot proxy remains separately preserved"
    )
    # Raw values are used only inside automated replay/QA; do not export outcomes.
    del rows
    original_read = pq.read_table
    private_identity_reads = []

    def guarded_read(path, *args, **kwargs):
        if "/private/labels_" in str(path):
            assert kwargs.get("columns") == ["target_id"]
            private_identity_reads.append(str(Path(path).name))
        return original_read(path, *args, **kwargs)

    pq.read_table = guarded_read
    try:
        result = verify_benchmark(benchmark)
        rejected = []
        for role in ("calibration", "test", "adaptation"):
            try:
                load_labels(benchmark, role)
            except PhaseBoundaryError:
                rejected.append(role)
            else:
                raise AssertionError("Closed label loader unexpectedly opened")
        try:
            load_covariates(benchmark, "test")
        except PhaseBoundaryError:
            pass
        else:
            raise AssertionError("Test covariates unexpectedly opened")
    finally:
        pq.read_table = original_read
    assert set(private_identity_reads) == {
        f"labels_{r}.parquet" for r in ("train", "validation", "calibration", "test", "adaptation")
    }
    assert all(
        (benchmark / "private" / name).stat().st_mode & 0o777 == 0o600
        for name in set(private_identity_reads)
    )
    client = RangeClient(ROOT, plan, offline=True)
    source = SourceCatalog(client)
    schema = json.loads((ROOT / plan["canonical_schema"]).read_text())
    mapping = [f.__dict__ for f in selected_fields(schema)]
    comparisons, phot_urls = [], set()
    for (url, lo, hi), (path, m) in client.entries.items():
        if url == source.url:
            if any(x.get("table") == "source" for x in comparisons):
                continue
            width, start = source.width, source.start
            if lo < start or (lo - start) % width or (hi - lo + 1) % width or hi - lo < width:
                continue
            h = source.header
            primary = fits.Header.fromstring((ROOT / plan["source_primary_header"]).read_text())
            names = sorted({f["source"] for f in mapping if f["table"] == "zpix"} | {"objtype"})
            table = "source"
        else:
            if url in phot_urls or len(phot_urls) == 3:
                continue
            primary, h, start, etag, total = fetch_headers(client, url)
            width = h["NAXIS1"]
            if lo < start or (lo - start) % width or (hi - lo + 1) % width or hi - lo < width:
                continue
            phot_urls.add(url)
            names = sorted(
                {
                    {"morphtype": "type", "brick_objid": "objid"}.get(f["source"], f["source"])
                    for f in mapping
                    if f["table"] == "photometry"
                }
            )
            table = "photometry"
        body, _ = client.get(url, lo, hi, etag=m["etag"])
        comparisons.append(
            {"table": table, "bundle": path.name, **independent_decode(body, primary, h, names)}
        )
    assert len(comparisons) == 4
    previous = json.loads((HERE / "preservation_before.json").read_text())
    mismatches = [
        name
        for name, expected in previous["files"].items()
        if digest((ROOT / name).read_bytes()) != expected
    ]
    assert not mismatches
    master = (ROOT / "RedshiftLab_Master_Project_Plan.md").read_bytes()
    supplied_original = Path("/Users/mihirpandya/Downloads/RedshiftLab_Master_Project_Plan.md")
    original_available = supplied_original.is_file()
    if original_available:
        assert master == supplied_original.read_bytes()
    assert digest(master) == "e210ebc023637359504fa2de8342072ea3583e9867154350319799d89ac8ef88"
    all_ranges = [verify_bundle(ROOT / "data/raw" / x["bundle"]) for x in client.history]
    coverage = []
    for url in sorted({m["url"] for m in all_ranges if m["status"] == "success"}):
        if url == source.url:
            start, width, count = source.start, source.width, source.n
        else:
            _, h, start, _, _ = fetch_headers(client, url)
            width, count = h["NAXIS1"], h["NAXIS2"]
        intervals = sorted(
            (max(start, m["lo"]), min(start + width * count, m["hi"] + 1))
            for m in all_ranges
            if m["url"] == url and m["status"] == "success" and m["hi"] >= start
        )
        merged = []
        for lo, hi in intervals:
            if lo >= hi:
                continue
            if merged and lo <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], hi)
            else:
                merged.append([lo, hi])
        used = sum(hi - lo for lo, hi in merged)
        assert used < width * count, "Entire remote table was accessed"
        coverage.append(
            {
                "url": url,
                "table_bytes": width * count,
                "unique_table_bytes_read": used,
                "fraction_read": used / (width * count),
            }
        )
    assert (
        client.bytes + plan["unrecorded_transfer_allowance_bytes"]
        <= plan["max_physical_response_bytes"]
    )
    assert (
        client.archive_bytes <= plan["max_archive_response_bytes"]
        and client.sequence <= plan["max_http_requests"]
    )
    natural_ids = json.loads((benchmark / "natural_shift_ids.json").read_text())
    ledger = pq.read_table(
        benchmark / "identities.parquet", columns=["target_id", "sky_group", "candidate", "role"]
    ).to_pydict()
    assert ledger["target_id"] == raw_ids
    expected_reference = qa_flags["reference_selected"] & np.asarray(ledger["candidate"])
    assert np.array_equal(expected_reference, np.asarray(ledger["role"]) != "excluded")
    qa_report["reference_rows_after_metadata_spatial_exclusions"] = int(expected_reference.sum())
    qa_report["strict_mask_reference_rows_after_metadata_spatial_exclusions"] = int(
        (qa_flags["strict_reference_selected"] & np.asarray(ledger["candidate"])).sum()
    )
    (HERE / "fresh_quality_audit.json").write_bytes(json_bytes(qa_report))
    id_group = dict(zip(ledger["target_id"], ledger["sky_group"], strict=True))
    natural_counts = {
        role: {
            key: {"rows": len(ids), "groups": len({id_group[x] for x in ids})}
            for key, ids in entries.items()
        }
        for role, entries in natural_ids.items()
    }
    design = json.loads((benchmark / "selection_design.json").read_text())
    mechanism_checks = []
    for role in ("train", "calibration"):
        covariates = pq.read_table(benchmark / f"design/{role}.parquet")
        magnitudes = covariates["r_mag"].to_numpy()
        parent_ids = covariates["target_id"].to_pylist()
        for seed in (17, 43, 101):
            for condition in ("moderate", "severe", "support_gap"):
                table = pq.read_table(benchmark / f"selections/{role}_{condition}_{seed}.parquet")
                assert table["target_id"].to_pylist() == parent_ids
                selected = table["selected"].to_numpy()
                control = table["matched_control"].to_numpy()
                probability = table["acceptance_probability"].to_numpy()
                valid = np.isfinite(magnitudes)
                assert selected.sum() == control.sum()
                assert np.all(probability[~valid] == 1)
                if condition == "support_gap":
                    assert np.all(~selected[valid & (magnitudes > design["q75"])])
                    assert np.all(probability[valid] == (magnitudes[valid] <= design["q75"]))
                else:
                    floor = {"moderate": 0.25, "severe": 0.05}[condition]
                    assert np.all(probability >= floor) and np.all(probability <= 1)
                    order = np.argsort(magnitudes[valid])
                    assert np.all(np.diff(probability[valid][order]) <= 0)
                mechanism_checks.append(
                    {
                        "role": role,
                        "condition": condition,
                        "seed": seed,
                        "selected_rows": int(selected.sum()),
                        "matched_control_rows": int(control.sum()),
                        "zero_probability_rows": int((probability == 0).sum()),
                        "selected_finite_r_median": float(np.median(magnitudes[selected & valid]))
                        if np.any(selected & valid)
                        else None,
                        "control_finite_r_median": float(np.median(magnitudes[control & valid]))
                        if np.any(control & valid)
                        else None,
                        "checks_passed": True,
                    }
                )
    manifests = json.loads((frame / "batches.json").read_text())
    joins = Counter()
    for record in manifests:
        joins.update(record["audit"])
    started = verify_bundle(ROOT / "data/raw" / plan["budget_start_bundle"])
    acquisition_wall = (
        datetime.fromisoformat(frame_manifest["created_utc"])
        - datetime.fromisoformat(started["created_utc"])
    ).total_seconds()
    assert acquisition_wall <= plan["max_wall_seconds"]
    assert frame_manifest["runtime"]["process_peak_rss_bytes"] <= cfg.resources.max_rss_gb * 1e9
    benchmark_resources = json.loads((benchmark / "resources.json").read_text())
    assert (
        benchmark_resources["runtime"]["process_peak_rss_bytes"] <= cfg.resources.max_rss_gb * 1e9
    )
    working_files = [
        p for base in ("data", "artifacts") for p in (ROOT / base).rglob("*") if p.is_file()
    ]
    working_bytes = sum(p.stat().st_size for p in working_files)
    allocated_bytes = sum(p.stat().st_blocks * 512 for p in working_files)
    assert (
        working_bytes <= plan["working_budget_bytes"]
        and allocated_bytes <= plan["working_budget_bytes"]
    )
    context = runtime_context(ROOT)
    assert context["process_peak_rss_bytes"] <= cfg.resources.max_rss_gb * 1e9
    report = {
        "verified_utc": utc_now(),
        "status": "passed",
        "frame_rows": 100000,
        "benchmark": result,
        "closed_label_loader_rejections": rejected,
        "test_covariates_closed": True,
        "private_verification_reads": "target_id column only",
        "independent_astropy_comparisons": comparisons,
        "previous_files_preserved": len(previous["files"]),
        "preservation_mismatches": mismatches,
        "master_unchanged": True,
        "supplied_master_equality_checked": original_available,
        "dependency_lock_sha256": digest((ROOT / "uv.lock").read_bytes()),
        "http_attempts": client.sequence,
        "http_failures": client.failed,
        "physical_body_bytes_recorded": client.bytes,
        "archive_response_bytes": client.archive_bytes,
        "unknown_interrupted_transfer_allowance_bytes": plan["unrecorded_transfer_allowance_bytes"],
        "http_status_counts": dict(Counter(x["http_status"] for x in all_ranges)),
        "request_elapsed_max_seconds": max(x["elapsed_seconds"] for x in all_ranges),
        "acquisition_wall_seconds_from_original_start": acquisition_wall,
        "working_data_artifact_file_bytes": working_bytes,
        "working_data_artifact_allocated_bytes": allocated_bytes,
        "benchmark_resources": benchmark_resources,
        "remote_table_coverage": coverage,
        "natural_shift_membership_counts": natural_counts,
        "selection_mechanism_checks": mechanism_checks,
        "canonical_batches": len(manifests),
        "aggregate_join_audit": dict(joins),
        "elapsed_seconds": time.monotonic() - began,
        "runtime": context,
        "scope": (
            "Automated source/join/QA replay and identity/design acceptance; "
            "no outcome EDA, predictions or model metrics"
        ),
    }
    (HERE / "validation.json").write_bytes(json_bytes(report))
    (HERE / "preservation_after.json").write_bytes(
        json_bytes(
            {
                "checked_files": len(previous["files"]),
                "mismatches": mismatches,
                "master_unchanged": True,
            }
        )
    )
    print(
        json.dumps(
            {
                "status": "passed",
                "source_rows": 100000,
                "benchmark": result,
                "preserved_files": len(previous["files"]),
            }
        )
    )


if __name__ == "__main__":
    main()
