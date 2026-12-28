"""Official DR1/DR9 range acquisition, exact source sampling and offline replay."""

import csv
import io
import json
import time
from pathlib import Path

import numpy as np
from astropy.io import fits

from redshiftlab.config import load_config
from redshiftlab.data.fits_io import RangeClient, columns, decode, fetch_headers, scalar_value
from redshiftlab.data.frame import load_frame_plan
from redshiftlab.data.pilot import parse_batch, selected_fields
from redshiftlab.errors import RedshiftLabError
from redshiftlab.provenance import (
    create_bundle,
    digest,
    json_bytes,
    read_bounded,
    runtime_context,
    verify_bundle,
)

SOURCE_NAMES = ["targetid", "survey", "program", "healpix"]
ALIASES = {"morphtype": "type", "brick_objid": "objid"}


def load_plan(path, root):
    p = json.loads(read_bounded(Path(path), 65536))
    if (p.get("version"), p.get("run_id")) not in {
        (1, "phase03-fits-frame-v1"),
        (2, "phase03-fits-frame-v2"),
        (3, "phase03-fits-frame-v3"),
    }:
        raise RedshiftLabError("Unexpected official frame plan identity")
    if p["version"] == 2 and (
        p.get("require_target_object") is not True
        or p.get("budget_start_bundle") != "phase03-fits-frame-v1-start"
        or p.get("parent_halt") != "phase03-fits-frame-v1-halt00"
    ):
        raise RedshiftLabError("Science-target correction must preserve original budgets/lineage")
    if p["version"] == 3 and (
        p.get("require_target_object") is not True
        or p.get("budget_start_bundle") != "phase03-fits-frame-v1-start"
        or p.get("parent_halt") != "phase03-fits-frame-v2-checkpoint"
        or p.get("archive_encoding") != "gzip"
        or p.get("transport") != "https_keepalive"
        or p.get("max_archive_response_bytes") != 3 * 1024**3
    ):
        raise RedshiftLabError("Compressed continuation must preserve science and original clock")
    cfg = load_config(Path(root) / "configs/core.yaml")
    sampling, _ = load_frame_plan(Path(root) / "configs/phase03_acquisition.json", cfg, Path(root))
    if (
        p["sampling_plan"] != sampling
        or digest((Path(root) / "configs/phase03_acquisition.json").read_bytes())
        != p["sampling_plan_file_sha256"]
    ):
        raise RedshiftLabError("Official source sampling differs from the frozen protocol")
    if (
        p["workers"] != 1
        or p["retries"] != 0
        or p["timeout_seconds"] != 20
        or not 1 <= p["max_http_requests"] <= (24000 if p["version"] == 3 else 12000)
        or not 1 <= p["max_wall_seconds"] <= 7200
        or p["max_response_bytes"] != 1048576
        or p["max_physical_response_bytes"] > (8 if p["version"] == 3 else 3) * 1024**3
        or p["max_canonical_csv_bytes"] != 134217728
        or p["source_chunk_rows"] != 1024
        or p["photometry_page_rows"] != 256
        or p["working_budget_bytes"] != 5000000000
        or p["max_failed_http"] != 20
        or p["max_consecutive_failures"] != 3
        or p["memory_cache_pages"] != 64
        or p["max_partition_rows"] != 200000
        or p["source_url"]
        != "https://desidata.s3.amazonaws.com/dr1/spectro/redux/iron/zcatalog/v1/zall-pix-iron.fits"
        or p["photometry_base"]
        != "https://desidata.s3.amazonaws.com/dr1/vac/dr1/lsdr9-photometry/iron/v1.1/observed-targets/tractorphot/"
    ):
        raise RedshiftLabError("Official acquisition exceeds frozen transport bounds")
    if digest((Path(root) / p["canonical_schema"]).read_bytes()) != p["canonical_schema_sha256"]:
        raise RedshiftLabError("Canonical schema pin mismatch")
    for parent in p["parent_outcomes"]:
        d = Path(root) / "data/raw" / parent["bundle"]
        verify_bundle(d)
        if digest((d / "manifest.json").read_bytes()) != parent["manifest_sha256"]:
            raise RedshiftLabError("Historical acquisition outcome changed")
    return p, cfg


class SourceCatalog:
    def __init__(self, client):
        self.client, self.plan = client, client.plan
        self.url, self.etag = self.plan["source_url"], self.plan["source_etag"]
        first = (client.root / self.plan["source_primary_header"]).read_bytes()
        second = (client.root / self.plan["source_table_header"]).read_bytes()
        if digest(first + second) != self.plan["source_headers_sha256"]:
            raise RedshiftLabError("Verified source header pin changed")
        self.header = fits.Header.fromstring(second.decode("ascii"))
        self.layout = columns(self.header)
        self.start, self.width, self.n = (
            len(first + second),
            self.header["NAXIS1"],
            self.header["NAXIS2"],
        )
        for lo, expected in ((0, first), (2880, second[:2880])):
            b, m = client.get(self.url, lo, lo + 2879, etag=self.etag)
            if b != expected or m["object_bytes"] != self.plan["source_object_bytes"]:
                raise RedshiftLabError("Live source header does not match pinned v1 schema")
        self.seen = {}

    def key(self, index):
        if index in self.seen:
            return self.seen[index]
        off = self.start + index * self.width
        body, _ = self.client.get(self.url, off, off + 24, etag=self.etag)
        d = decode(body + b"\0" * (self.width - 25), self.layout, self.width, SOURCE_NAMES)
        key = (
            str(d["survey"][0]),
            str(d["program"][0]),
            int(d["healpix"][0]),
            int(d["targetid"][0]),
        )
        # Only identity/partition bytes were requested; padding is an in-memory parsing aid.
        self.seen[index] = key
        ordered = sorted(self.seen.items())
        if any(a[1] > b[1] for a, b in zip(ordered, ordered[1:], strict=False)):
            raise RedshiftLabError("Source composite order contradiction")
        return key

    def lower(self, key):
        lo, hi = 0, self.n
        while lo < hi:
            mid = (lo + hi) // 2
            if self.key(mid) < key:
                lo = mid + 1
            else:
                hi = mid
        return lo

    def partition(self, pixel, program, count, fields):
        lowkey = ("main", program, pixel * 64, -(2**63))
        highkey = ("main", program, (pixel + 1) * 64, -(2**63))
        lo, hi = self.lower(lowkey), self.lower(highkey)
        if hi - lo > self.plan["max_partition_rows"]:
            raise RedshiftLabError("Source partition row cap exceeded; no replacement stratum")
        if lo < hi:
            if (
                self.key(lo) < lowkey
                or self.key(hi - 1) >= highkey
                or (lo and self.key(lo - 1) >= lowkey)
                or (hi < self.n and self.key(hi) < highkey)
            ):
                raise RedshiftLabError("Source partition boundary mismatch")
        names = sorted({f["source"] for f in fields if f["table"] == "zpix"})
        if self.plan.get("require_target_object"):
            names = sorted(set(names) | {"objtype"})
        selected = []
        last = None
        for row in range(lo, hi, self.plan["source_chunk_rows"]):
            end = min(hi, row + self.plan["source_chunk_rows"])
            a, z = self.start + row * self.width, self.start + end * self.width - 1
            b, _ = self.client.get(self.url, a, z, etag=self.etag)
            data = decode(b, self.layout, self.width, names)
            if not (
                np.all(data["survey"] == "main")
                and np.all(data["program"] == program)
                and np.all((data["healpix"] >= pixel * 64) & (data["healpix"] < (pixel + 1) * 64))
            ):
                raise RedshiftLabError("Source range escaped its frozen stratum")
            for i in range(end - row):
                k = ("main", program, int(data["healpix"][i]), int(data["targetid"][i]))
                if last is not None and k < last:
                    raise RedshiftLabError("Source physical order contradiction")
                last = k
            keep = (data["spectype"] == "GALAXY") & data["zcat_primary"]
            if self.plan.get("require_target_object"):
                keep &= data["objtype"] == "TGT"
            for i in np.flatnonzero(keep):
                selected.append(
                    {
                        f["name"]: scalar_value(data[f["source"]][i], self.layout[f["source"]])
                        for f in fields
                        if f["table"] == "zpix"
                    }
                )
        selected.sort(key=lambda r: r["target_id"])
        if len({r["target_id"] for r in selected}) != len(selected):
            raise RedshiftLabError("Ambiguous primary source target before cap")
        audit = {
            "raw_partition_rows": hi - lo,
            "source_candidates_before_cap": len(selected),
            "row_start": lo,
            "row_stop": hi,
        }
        return selected[:count], audit


class PhotometryCatalog:
    def __init__(self, client, pixel, fields):
        self.client, self.pixel = client, pixel
        self.url = client.plan["photometry_base"] + f"tractorphot-nside4-hp{pixel:03d}-iron.fits"
        _, self.header, self.start, self.etag, self.total = fetch_headers(client, self.url)
        h = self.header
        if (
            h.get("EXTNAME") != "TRACTORPHOT"
            or h.get("FILENSID") != 4
            or h.get("FILENEST") is not True
            or h.get("FILEHPIX") != pixel
        ):
            raise RedshiftLabError("Photometry release/partition header mismatch")
        self.layout = columns(h)
        self.width, self.n = h["NAXIS1"], h["NAXIS2"]
        self.page_rows = client.plan["photometry_page_rows"]
        self.pages = (self.n + self.page_rows - 1) // self.page_rows
        self.fields = [f for f in fields if f["table"] == "photometry"]
        self.mapping = {f["name"]: ALIASES.get(f["source"], f["source"]) for f in self.fields}
        if not set(self.mapping.values()) <= set(self.layout):
            raise RedshiftLabError("Required photometry column absent in live shard")
        for name in ("targetid", "ls_id"):
            f = self.layout[name]
            if (f["code"], f["count"], f["scale"], f["zero"]) != ("K", 1, 1, 0):
                raise RedshiftLabError("Photometry identity type changed")
        if self.width * self.page_rows > client.plan["max_response_bytes"]:
            raise RedshiftLabError("Photometry page exceeds response cap")
        if not self.etag:
            raise RedshiftLabError("Photometry object identity missing")
        self.bounds = {}

    def page(self, page):
        first = page * self.page_rows
        end = min(self.n, first + self.page_rows)
        a, z = self.start + first * self.width, self.start + end * self.width - 1
        # A one-page table uses exact scalar lookups instead of a complete-table page.
        if self.pages == 1:
            raise RedshiftLabError("Use sparse lookup for a small photometry shard")
        if page not in self.bounds and len(self.bounds) + 1 >= self.pages:
            raise RedshiftLabError("Photometry lookup would read an entire remote table")
        body, _ = self.client.get(self.url, a, z, etag=self.etag)
        ids = decode(body, self.layout, self.width, ["targetid"])["targetid"]
        if len(ids) > 1 and np.any(ids[1:] <= ids[:-1]):
            raise RedshiftLabError("Nonunique or unsorted photometry page")
        self.bounds[page] = (int(ids[0]), int(ids[-1]))
        ordered = sorted(self.bounds.items())
        if any(a[1][1] >= b[1][0] for a, b in zip(ordered, ordered[1:], strict=False)):
            raise RedshiftLabError("Photometry page ordering/duplicate contradiction")
        return body, ids

    def lookup(self, target):
        if self.pages == 1:

            def key(row):
                off = self.start + row * self.width + self.layout["targetid"]["offset"]
                body, _ = self.client.get(self.url, off, off + 7, etag=self.etag)
                return int(np.frombuffer(body, dtype=">i8")[0])

            lo, hi = 0, self.n
            while lo < hi:
                mid = (lo + hi) // 2
                if key(mid) < target:
                    lo = mid + 1
                else:
                    hi = mid
            if lo == self.n or key(lo) != target:
                return None
            if (lo and key(lo - 1) == target) or (lo + 1 < self.n and key(lo + 1) == target):
                raise RedshiftLabError("Duplicate photometry target")
            off = self.start + lo * self.width
            body, _ = self.client.get(self.url, off, off + self.width - 1, etag=self.etag)
            index = 0
        else:
            lo, hi = 0, self.pages
            while lo < hi:
                mid = (lo + hi) // 2
                if mid not in self.bounds:
                    self.page(mid)
                if self.bounds[mid][1] < target:
                    lo = mid + 1
                else:
                    hi = mid
            if lo == self.pages:
                return None
            body, ids = self.page(lo)
            index = int(np.searchsorted(ids, target))
            if index == len(ids) or int(ids[index]) != target:
                return None
            # Neighbors establish cross-page uniqueness when the selected ID is on an edge.
            if index == 0 and lo:
                self.page(lo - 1)
            if index == len(ids) - 1 and lo + 1 < self.pages:
                self.page(lo + 1)
        names = sorted(set(self.mapping.values()))
        data = decode(body, self.layout, self.width, names)
        result = {
            canonical: scalar_value(data[source][index], self.layout[source])
            for canonical, source in self.mapping.items()
        }
        if result["matched_photometry_id"] != target:
            raise RedshiftLabError("Photometry exact-key lookup mismatch")
        return result


class Extractor:
    def __init__(self, client, mapping):
        self.client, self.mapping = client, mapping
        self.source = SourceCatalog(client)
        self.phot = {}

    def batch(self, pixel, program, count):
        rows, source_audit = self.source.partition(pixel, program, count, self.mapping)
        if rows:
            p4 = pixel // 4
            if p4 not in self.phot:
                self.phot[p4] = PhotometryCatalog(self.client, p4, self.mapping)
            phot = self.phot[p4]
            for r in rows:
                p = phot.lookup(r["target_id"])
                r.update(
                    p
                    if p is not None
                    else {f["name"]: None for f in self.mapping if f["table"] == "photometry"}
                )
        stream = io.StringIO(newline="")
        writer = csv.DictWriter(
            stream, fieldnames=[f["name"] for f in self.mapping], lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)
        return stream.getvalue().encode(), source_audit


def _inherited_records(root, plan):
    if not plan.get("parent_halt"):
        return [], None
    parent = root / "data/raw" / plan["parent_halt"]
    verify_bundle(parent)
    if digest((parent / "manifest.json").read_bytes()) != plan["parent_halt_manifest_sha256"]:
        raise RedshiftLabError("Parent checkpoint changed")
    records = json.loads((parent / "batches.json").read_text())
    old_plan = json.loads((parent / "plan.json").read_text())
    if records and (
        old_plan["sampling_plan"] != plan["sampling_plan"]
        or old_plan.get("require_target_object") != plan.get("require_target_object")
    ):
        raise RedshiftLabError("Inherited sample predicates differ")
    return records, digest(json_bytes(old_plan))


def _records(root, plan):
    output, _ = _inherited_records(root, plan)
    for i in range(len(output), plan["sampling_plan"]["max_requests"]):
        p = root / "data/raw" / f"{plan['run_id']}-b{i:03d}"
        if not p.exists():
            break
        m = verify_bundle(p)
        output.append(
            {
                "bundle": p.name,
                "manifest_sha256": digest((p / "manifest.json").read_bytes()),
                "pixel": m["pixel"],
                "program": m["program"],
                "source_cap": m["source_cap"],
                "audit": m["audit"],
            }
        )
    return output


def _fetch_official_frame(plan_path, root, *, execute=False):
    root = Path(root)
    p, cfg = load_plan(plan_path, root)
    if not execute:
        return {
            "status": "dry_run",
            "run_id": p["run_id"],
            "source_cap": cfg.sample_cap,
            "physical_byte_cap": p["max_physical_response_bytes"],
            "sampling_cells_order_caps_unchanged": True,
            "exact_master_TGT_predicate": bool(p.get("require_target_object")),
        }
    final = root / "data/raw" / p["run_id"]
    if final.exists():
        rows, m = load_official_frame(final, root)
        return {"status": m["status"], "source_rows": len(rows), "bundle": str(final)}
    client = RangeClient(root, p, execute=True)
    snapshot = json.loads((root / p["canonical_schema"]).read_text())
    mapping = [f.__dict__ for f in selected_fields(snapshot)]
    extractor = Extractor(client, mapping)
    records = _records(root, p)
    inherited, parent_plan_sha = _inherited_records(root, p)
    total, byte_total, seen = 0, 0, set()
    started = time.monotonic()
    for i, (pixel, program) in enumerate(
        (x, y) for x in p["sampling_plan"]["pixels"] for y in ["bright", "dark"]
    ):
        if total >= cfg.sample_cap:
            break
        count = min(p["sampling_plan"]["batch_rows"], cfg.sample_cap - total)
        bid = f"{p['run_id']}-b{i:03d}"
        path = root / "data/raw" / bid
        if i < len(records):
            path = root / "data/raw" / records[i]["bundle"]
            m = verify_bundle(path)
            expected_sha = parent_plan_sha if i < len(inherited) else digest(json_bytes(p))
            if (
                m["plan_sha256"] != expected_sha
                or digest((path / "manifest.json").read_bytes()) != records[i]["manifest_sha256"]
            ):
                raise RedshiftLabError("Saved official batch plan changed")
            body = read_bounded(path / "response.csv", cfg.resources.max_response_bytes)
        else:
            while True:
                try:
                    body, native = extractor.batch(pixel, program, count)
                    break
                except RedshiftLabError as exc:
                    if not str(exc).startswith("Official range request failed:"):
                        raise
                    print(
                        json.dumps(
                            {
                                "event": "official_transport_failure",
                                "failures": client.failed,
                                "retained_source_rows": total,
                            }
                        ),
                        flush=True,
                    )
            rows, audit = parse_batch(body, mapping, cfg, count, pixel, program)
            if byte_total + len(body) > p["max_canonical_csv_bytes"]:
                raise RedshiftLabError("Canonical selected CSV cap exceeded")
            path = create_bundle(
                root,
                bid,
                {
                    "response.csv": body,
                    "mapping.json": json_bytes(mapping),
                    "native_recipe.json": json_bytes(native),
                },
                {
                    "kind": "official_fits_batch",
                    "status": "success",
                    "pixel": pixel,
                    "program": program,
                    "source_cap": count,
                    "audit": audit,
                    "plan_sha256": digest(json_bytes(p)),
                },
            )
            records.append(
                {
                    "bundle": bid,
                    "manifest_sha256": digest((path / "manifest.json").read_bytes()),
                    "pixel": pixel,
                    "program": program,
                    "source_cap": count,
                    "audit": audit,
                }
            )
        rows, audit = parse_batch(body, mapping, cfg, count, pixel, program)
        if seen.intersection(r["target_id"] for r in rows):
            raise RedshiftLabError("Target repeated across fresh source strata")
        seen.update(r["target_id"] for r in rows)
        total += len(rows)
        byte_total += len(body)
        resource = runtime_context(root)
        if resource["process_peak_rss_bytes"] > cfg.resources.max_rss_gb * 1e9:
            raise RedshiftLabError("Official acquisition exceeded RSS guard")
        profile = root / "data/raw" / f"{p['run_id']}-profile"
        if rows and not profile.exists():
            create_bundle(
                root,
                profile.name,
                {
                    "profile.json": json_bytes(
                        {
                            "scope": "First nonempty blinded acquisition stratum; no outcome EDA",
                            "source_rows": len(rows),
                            "join_audit": audit,
                            "physical_bytes_so_far": client.bytes,
                            "http_attempts_so_far": client.sequence,
                            "elapsed_seconds": time.monotonic() - started,
                            "runtime": resource,
                        }
                    )
                },
                {"kind": "official_frame_blinded_profile"},
            )
        print(
            json.dumps(
                {
                    "event": "official_frame_batch",
                    "batch": i + 1,
                    "source_rows": total,
                    "physical_bytes": client.bytes,
                    "http_attempts": client.sequence,
                    "elapsed_seconds": time.monotonic() - started,
                    "peak_rss_bytes": resource["process_peak_rss_bytes"],
                }
            ),
            flush=True,
        )
    failures = [
        r
        for r in client.history
        if verify_bundle(root / "data/raw" / r["bundle"])["status"] != "success"
    ]
    final = create_bundle(
        root,
        p["run_id"],
        {
            "plan.json": json_bytes(p),
            "config.json": json_bytes(cfg.snapshot()),
            "schema.json": json_bytes(snapshot),
            "batches.json": json_bytes(records),
            "failures.json": json_bytes(failures),
            "ranges.json": json_bytes(client.history),
        },
        {
            "kind": "frame_index",
            "transport": "official_fits",
            "status": "success" if total == cfg.sample_cap else "partial",
            "source_rows": total,
            "complete_cap": total == cfg.sample_cap,
            "response_bytes": byte_total,
            "physical_response_bytes": client.bytes,
            "http_attempts": client.sequence,
            "runtime": runtime_context(root),
        },
    )
    return {
        "status": "success" if total == cfg.sample_cap else "partial",
        "bundle": str(final),
        "source_rows": total,
    }


def fetch_official_frame(plan_path, root, *, execute=False):
    """Preserve local validation, resource and interruption failures as immutable evidence."""
    try:
        return _fetch_official_frame(plan_path, root, execute=execute)
    except BaseException as exc:
        if execute:
            root = Path(root)
            try:
                p, _ = load_plan(plan_path, root)
                if (root / "data/raw" / f"{p['run_id']}-start").exists():
                    number = len(list((root / "data/raw").glob(f"{p['run_id']}-halt*")))
                    records = _records(root, p)
                    refs = (
                        json.loads(
                            (root / "data/raw" / p["parent_halt"] / "ranges.json").read_text()
                        )
                        if p.get("parent_halt")
                        else []
                    )
                    refs += [
                        {"bundle": q.parent.name, "manifest_sha256": digest(q.read_bytes())}
                        for q in sorted((root / "data/raw").glob(f"{p['run_id']}-r*/manifest.json"))
                    ]
                    create_bundle(
                        root,
                        f"{p['run_id']}-halt{number:02d}",
                        {
                            "plan.json": json_bytes(p),
                            "batches.json": json_bytes(records),
                            "ranges.json": json_bytes(refs),
                        },
                        {
                            "kind": "official_frame_halt",
                            "status": "failed",
                            "error_type": type(exc).__name__,
                            "error": str(exc)[:512],
                            "retained_source_rows": sum(x["audit"]["source_rows"] for x in records),
                            "runtime": runtime_context(root),
                        },
                    )
            except (OSError, ValueError, RedshiftLabError):
                pass  # Never alter a raw prefix merely to record a second error.
        raise


def verify_official_lineage(bundle, root):
    m = verify_bundle(bundle)
    if m.get("kind") != "frame_index" or m.get("status") not in {"success", "partial"}:
        raise RedshiftLabError("Not a completed official frame index")
    p, _ = load_plan(bundle / "plan.json", root)
    inherited = []
    if p.get("parent_halt"):
        inherited = json.loads((root / "data/raw" / p["parent_halt"] / "ranges.json").read_text())
    for i, item in enumerate(json.loads((bundle / "ranges.json").read_text())):
        if i < len(inherited):
            if item != inherited[i]:
                raise RedshiftLabError("Inherited range prefix changed")
        elif item["bundle"] != f"{p['run_id']}-r{i:05d}":
            raise RedshiftLabError("Official physical range order/path mismatch")
        d = root / "data/raw" / item["bundle"]
        if digest((d / "manifest.json").read_bytes()) != item["manifest_sha256"]:
            raise RedshiftLabError("Official physical range lineage changed")
        rm = verify_bundle(d)
        reserve = root / "data/raw" / d.name.replace("-r", "-q")
        verify_bundle(reserve)
        if digest((reserve / "manifest.json").read_bytes()) != rm["reservation_sha256"]:
            raise RedshiftLabError("Official request reservation changed")
    return m, p


def load_official_frame(bundle, root):
    bundle, root = Path(bundle), Path(root)
    m, p = verify_official_lineage(bundle, root)
    cfg = load_config(bundle / "config.json")
    snapshot = json.loads((bundle / "schema.json").read_text())
    mapping = [f.__dict__ for f in selected_fields(snapshot)]
    records = json.loads((bundle / "batches.json").read_text())
    inherited, parent_plan_sha = _inherited_records(root, p)
    client = RangeClient(root, p, offline=True)
    extractor = Extractor(client, mapping)
    rows, seen, size = [], set(), 0
    for i, item in enumerate(records):
        pixel = p["sampling_plan"]["pixels"][i // 2]
        program = ["bright", "dark"][i % 2]
        count = min(p["sampling_plan"]["batch_rows"], cfg.sample_cap - len(rows))
        if (i < len(inherited) and item != inherited[i]) or (
            i >= len(inherited) and item["bundle"] != f"{p['run_id']}-b{i:03d}"
        ):
            raise RedshiftLabError("Official batch order changed")
        path = root / "data/raw" / item["bundle"]
        bm = verify_bundle(path)
        if digest((path / "manifest.json").read_bytes()) != item["manifest_sha256"]:
            raise RedshiftLabError("Official batch manifest changed")
        if json.loads((path / "mapping.json").read_text()) != mapping:
            raise RedshiftLabError("Official canonical mapping changed")
        body, native = extractor.batch(pixel, program, count)
        if body != (path / "response.csv").read_bytes() or native != json.loads(
            (path / "native_recipe.json").read_text()
        ):
            raise RedshiftLabError("Official native sampling/join replay mismatch")
        part, audit = parse_batch(body, mapping, cfg, count, pixel, program)
        if (
            audit != item["audit"]
            or audit != bm["audit"]
            or bm["plan_sha256"]
            != (parent_plan_sha if i < len(inherited) else digest(json_bytes(p)))
        ):
            raise RedshiftLabError("Official source/join audit changed")
        if seen.intersection(r["target_id"] for r in part):
            raise RedshiftLabError("Duplicate official target on replay")
        seen.update(r["target_id"] for r in part)
        rows.extend(part)
        size += len(body)
    if len(rows) != m["source_rows"] or size != m["response_bytes"]:
        raise RedshiftLabError("Official frame row/byte count changed")
    return rows, m
