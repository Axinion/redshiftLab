"""Immutable bounded HTTPS ranges and scalar FITS tables for the official DR1 route."""

import gzip
import http.client
import io
import json
import math
import os
import re
import shutil
import subprocess
import time
from collections import OrderedDict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
from astropy.io import fits

from redshiftlab.errors import RedshiftLabError
from redshiftlab.provenance import (
    create_bundle,
    digest,
    json_bytes,
    read_bounded,
    runtime_context,
    utc_now,
    verify_bundle,
)


def columns(header):
    result, offset = {}, 0
    sizes = {
        "A": 1,
        "L": 1,
        "B": 1,
        "I": 2,
        "J": 4,
        "K": 8,
        "E": 4,
        "D": 8,
        "C": 8,
        "M": 16,
        "P": 8,
        "Q": 16,
    }
    for i in range(1, header["TFIELDS"] + 1):
        fmt = header[f"TFORM{i}"]
        m = re.fullmatch(r"(\d*)([ALXBIJKEDCMPQ])(?:.*)?", fmt)
        if not m:
            raise RedshiftLabError("Unsupported FITS storage format")
        count, code = int(m[1] or "1"), m[2]
        width = (count + 7) // 8 if code == "X" else count * sizes[code]
        name = header[f"TTYPE{i}"].lower()
        if name in result:
            raise RedshiftLabError("Duplicate FITS column")
        result[name] = {
            "offset": offset,
            "bytes": width,
            "code": code,
            "count": count,
            "format": fmt,
            "scale": header.get(f"TSCAL{i}", 1),
            "zero": header.get(f"TZERO{i}", 0),
            "null": header.get(f"TNULL{i}"),
            "unit": header.get(f"TUNIT{i}"),
        }
        offset += width
    if offset != header["NAXIS1"]:
        raise RedshiftLabError("FITS row width mismatch")
    return result


def decode(body, layout, width, names):
    """Project scalar fields using original record offsets; preserve integer IDs."""
    if len(body) % width:
        raise RedshiftLabError("Incomplete FITS record range")
    formats, offsets = [], []
    for name in names:
        f = layout[name]
        code = f["code"]
        if code == "A":
            fmt = f"S{f['count']}"
        elif code == "L":
            fmt = "S1"
        elif f["count"] == 1 and code in "BIJKED":
            fmt = {"B": "u1", "I": ">i2", "J": ">i4", "K": ">i8", "E": ">f4", "D": ">f8"}[code]
        else:
            raise RedshiftLabError("Only declared scalar acquisition fields may be decoded")
        formats.append(fmt)
        offsets.append(f["offset"])
    dtype = np.dtype({"names": names, "formats": formats, "offsets": offsets, "itemsize": width})
    data = np.frombuffer(body, dtype=dtype)
    result = {}
    for name in names:
        f, values = layout[name], data[name]
        if f["code"] == "A":
            result[name] = np.asarray([bytes(x).decode("ascii").rstrip("\x00 ") for x in values])
        elif f["code"] == "L":
            if not np.all(np.isin(values, [b"T", b"F"])):
                raise RedshiftLabError("Invalid required FITS logical value")
            result[name] = values == b"T"
        elif f["scale"] != 1 or f["zero"] != 0:
            if name in {"targetid", "ls_id"}:
                raise RedshiftLabError("Scaled identity fields are unsupported")
            result[name] = values * f["scale"] + f["zero"]
        else:
            result[name] = values
    return result


def scalar_value(value, field):
    x = value.item() if hasattr(value, "item") else value
    if field["null"] is not None and x == field["null"]:
        return None
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


class RangeClient:
    """A reservation counts before HTTP; cached ranges replay without a new clock."""

    def __init__(self, root, plan, *, execute=False, offline=False, transport=None):
        self.root, self.plan, self.offline = Path(root), plan, offline
        self.run = plan["run_id"]
        self.transport = transport
        self.cache = OrderedDict()
        self.entries, self.history = {}, []
        self.bytes = self.archive_bytes = self.failed = self.streak = 0
        self.connection = None
        start = self.root / "data/raw" / f"{self.run}-start"
        if not start.exists():
            if not execute:
                raise RedshiftLabError("Official acquisition start is missing")
            used = sum(
                p.stat().st_size
                for base in ("data", "artifacts")
                for p in (self.root / base).rglob("*")
                if p.is_file()
            )
            storage_cap = plan.get(
                "max_archive_response_bytes", plan["max_physical_response_bytes"]
            )
            if (
                used + storage_cap + 512 * 1024**2 > plan["working_budget_bytes"]
                or shutil.disk_usage(self.root).free < storage_cap + 1e9
            ):
                raise RedshiftLabError("Insufficient acquisition storage headroom")
            create_bundle(
                self.root,
                start.name,
                {"plan.json": json_bytes(plan)},
                {"kind": "official_fits_start", "runtime": runtime_context(self.root)},
            )
        verify_bundle(start)
        if (start / "plan.json").read_bytes() != json_bytes(plan):
            raise RedshiftLabError("Immutable official acquisition plan differs")
        budget_start = verify_bundle(
            self.root / "data/raw" / plan.get("budget_start_bundle", start.name)
        )
        self.deadline = (
            datetime.fromisoformat(budget_start["created_utc"]).timestamp()
            + plan["max_wall_seconds"]
        )
        parent_count = 0
        if plan.get("parent_halt"):
            parent = self.root / "data/raw" / plan["parent_halt"]
            verify_bundle(parent)
            if (
                digest((parent / "manifest.json").read_bytes())
                != plan["parent_halt_manifest_sha256"]
            ):
                raise RedshiftLabError("Parent range history changed")
            for ref in json.loads((parent / "ranges.json").read_text()):
                path = self.root / "data/raw" / ref["bundle"]
                if digest((path / "manifest.json").read_bytes()) != ref["manifest_sha256"]:
                    raise RedshiftLabError("Inherited physical range changed")
                self._register(path, verify_bundle(path))
                parent_count += 1
        reservations = sorted((self.root / "data/raw").glob(f"{self.run}-q*/manifest.json"))
        self.sequence = parent_count + len(reservations)
        for i, reserve in enumerate(reservations, start=parent_count):
            if reserve.parent.name != f"{self.run}-q{i:05d}":
                raise RedshiftLabError("Non-contiguous HTTP reservation history")
            verify_bundle(reserve.parent)
            p = self.root / "data/raw" / f"{self.run}-r{i:05d}"
            if not p.exists():
                raise RedshiftLabError("Interrupted reservation requires explicit failure record")
            item = verify_bundle(p)
            if item["reservation_sha256"] != digest(reserve.read_bytes()):
                raise RedshiftLabError("HTTP reservation lineage mismatch")
            self._register(p, item)

    def _register(self, path, m):
        self.history.append(
            {"bundle": path.name, "manifest_sha256": digest((path / "manifest.json").read_bytes())}
        )
        self.bytes += m["body_bytes"]
        self.archive_bytes += m.get("archive_bytes", m["body_bytes"])
        if m["status"] != "success":
            self.failed += 1
            self.streak += 1
        else:
            self.streak = 0
            self.entries[(m["url"], m["lo"], m["hi"])] = (path, m)

    def get(self, url, lo, hi, *, etag=None):
        if not (
            url.startswith("https://desidata.s3.amazonaws.com/dr1/")
            and type(lo) is int
            and type(hi) is int
            and 0 <= lo <= hi
        ):
            raise RedshiftLabError("Unsafe official range")
        key = (url, lo, hi)
        if key in self.entries:
            p, m = self.entries[key]
            if etag is not None and m["etag"] != etag:
                raise RedshiftLabError("Cached object identity mismatch")
            if key in self.cache:
                self.cache.move_to_end(key)
                return self.cache[key], m
            if m.get("archive_encoding") == "gzip":
                archived = read_bounded(
                    p / "response.bin.gz", self.plan["max_response_bytes"] + 1024
                )
                with gzip.GzipFile(fileobj=io.BytesIO(archived)) as stream:
                    body = stream.read(self.plan["max_response_bytes"] + 1)
                if len(body) > self.plan["max_response_bytes"]:
                    raise RedshiftLabError("Expanded cached range exceeds bound")
            else:
                body = read_bounded(p / "response.bin", self.plan["max_response_bytes"])
            if digest(body) != m["body_sha256"]:
                raise RedshiftLabError("Cached range integrity mismatch")
            self._cache(key, body)
            return body, m
        if self.offline or os.environ.get("REDSHIFTLAB_OFFLINE") == "1":
            raise RedshiftLabError("Offline replay requires a missing saved range")
        if (
            self.sequence >= self.plan["max_http_requests"]
            or self.failed >= self.plan["max_failed_http"]
            or self.streak >= self.plan["max_consecutive_failures"]
            or time.time() + self.plan["timeout_seconds"] + 2 >= self.deadline
        ):
            raise RedshiftLabError("Official acquisition request/failure/deadline budget reached")
        cap = hi - lo + 1
        if (
            cap > self.plan["max_response_bytes"]
            or self.bytes + cap + self.plan.get("unrecorded_transfer_allowance_bytes", 0)
            > self.plan["max_physical_response_bytes"]
            or self.archive_bytes + cap + 1024
            > self.plan.get("max_archive_response_bytes", float("inf"))
        ):
            raise RedshiftLabError("Official acquisition byte budget reached")
        i = self.sequence
        request = {
            "url": url,
            "lo": lo,
            "hi": hi,
            "if_match": etag,
            "timeout_seconds": self.plan["timeout_seconds"],
            "max_bytes": cap,
        }
        reservation = create_bundle(
            self.root,
            f"{self.run}-q{i:05d}",
            {"request.json": json_bytes(request)},
            {"kind": "official_range_reservation"},
        )
        self.sequence += 1
        t = time.monotonic()
        body, headers, status, code, error = b"", b"", "000", -1, ""
        interrupted = None
        try:
            if self.transport is not None:
                body, headers, status, code, error = self.transport(url, lo, hi, etag)
            elif self.plan.get("transport") == "https_keepalive":
                if self.connection is None:
                    self.connection = http.client.HTTPSConnection(
                        "desidata.s3.amazonaws.com", timeout=self.plan["timeout_seconds"]
                    )
                request_headers = {
                    "Range": f"bytes={lo}-{hi}",
                    "User-Agent": "RedshiftLab/0.1 bounded official DR1 acquisition",
                    "Accept-Encoding": "identity",
                }
                if etag:
                    request_headers["If-Match"] = etag
                self.connection.request("GET", urlsplit(url).path, headers=request_headers)
                response = self.connection.getresponse()
                status = str(response.status)
                headers = (
                    "\r\n".join(f"{k}: {v}" for k, v in response.getheaders()) + "\r\n"
                ).encode()
                if (
                    status != "206"
                    or response.getheader("Content-Range", "").split("/")[0] != f"bytes {lo}-{hi}"
                    or response.getheader("Content-Length") != str(cap)
                    or (etag is not None and response.getheader("ETag") != etag)
                ):
                    raise RedshiftLabError("Unexpected bounded HTTP response headers")
                while len(body) < cap:
                    remaining = self.plan["timeout_seconds"] - (time.monotonic() - t)
                    if remaining <= 0:
                        raise TimeoutError("Range wall timeout")
                    if self.connection.sock is not None:
                        self.connection.sock.settimeout(remaining)
                    part = response.read(min(65536, cap - len(body)))
                    if not part:
                        break
                    body += part
                code = 0
            else:
                directory = self.root / "artifacts" / self.run
                directory.mkdir(exist_ok=True, parents=True)
                prefix = directory / f"request-{i:05d}"
                cmd = [
                    "curl",
                    "--silent",
                    "--show-error",
                    "--connect-timeout",
                    "5",
                    "--max-time",
                    str(self.plan["timeout_seconds"]),
                    "--max-filesize",
                    str(cap),
                    "--range",
                    f"{lo}-{hi}",
                    "--output",
                    str(prefix) + ".body",
                    "--dump-header",
                    str(prefix) + ".headers",
                    "--write-out",
                    "%{http_code}",
                    "--user-agent",
                    "RedshiftLab/0.1 bounded official DR1 acquisition",
                ]
                if etag:
                    cmd.extend(["--header", "If-Match: " + etag])
                cmd.append(url)
                result = subprocess.run(
                    cmd, capture_output=True, timeout=self.plan["timeout_seconds"] + 3
                )
                status, code = result.stdout.decode(errors="replace"), result.returncode
                error = result.stderr.decode(errors="replace")[:512]
                bp, hp = Path(str(prefix) + ".body"), Path(str(prefix) + ".headers")
                if bp.exists():
                    body = read_bounded(bp, cap)
                if hp.exists():
                    headers = read_bounded(hp, 65536)
                bp.unlink(missing_ok=True)
                hp.unlink(missing_ok=True)
        except BaseException as exc:
            interrupted = exc
            error = type(exc).__name__
            if self.connection is not None:
                self.connection.close()
                self.connection = None
        h = {
            line.split(":", 1)[0].lower(): line.split(":", 1)[1].strip()
            for line in headers.decode(errors="replace").splitlines()
            if ":" in line
        }
        match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", h.get("content-range", ""))
        ok = (
            code == 0
            and status == "206"
            and len(body) == cap
            and match is not None
            and (int(match[1]), int(match[2])) == (lo, hi)
            and (etag is None or h.get("etag") == etag)
        )
        m = {
            "kind": "official_fits_range",
            "status": "success" if ok else "failed",
            "url": url,
            "lo": lo,
            "hi": hi,
            "etag": h.get("etag"),
            "object_bytes": int(match[3]) if match else None,
            "body_bytes": len(body),
            "body_sha256": digest(body),
            "http_status": status,
            "curl_exit_code": code,
            "error": error,
            "retrieved_utc": utc_now(),
            "elapsed_seconds": time.monotonic() - t,
            "reservation_sha256": digest((reservation / "manifest.json").read_bytes()),
        }
        archived = (
            gzip.compress(body, compresslevel=1, mtime=0)
            if self.plan.get("archive_encoding") == "gzip"
            else body
        )
        filename = (
            "response.bin.gz" if self.plan.get("archive_encoding") == "gzip" else "response.bin"
        )
        m.update(
            archive_encoding=self.plan.get("archive_encoding", "identity"),
            archive_bytes=len(archived),
            client=self.plan.get("transport", "curl"),
        )
        p = create_bundle(
            self.root,
            f"{self.run}-r{i:05d}",
            {"request.json": json_bytes(request), filename: archived, "headers.txt": headers},
            m,
        )
        self._register(p, m)
        if interrupted is not None and not isinstance(interrupted, Exception):
            raise interrupted
        if not ok:
            raise RedshiftLabError(
                f"Official range request failed: invocation {i}, HTTP {status}, curl {code}"
            )
        self._cache(key, body)
        if self.sequence % 100 == 0:
            print(
                json.dumps(
                    {"event": "official_http", "attempts": self.sequence, "body_bytes": self.bytes}
                ),
                flush=True,
            )
        return body, m

    def _cache(self, key, body):
        self.cache[key] = body
        self.cache.move_to_end(key)
        while len(self.cache) > self.plan["memory_cache_pages"]:
            self.cache.popitem(last=False)


def fetch_headers(client, url):
    headers, parts, offset, etag, total = [], [], 0, None, None
    while len(headers) < 2:
        b, m = client.get(url, offset, offset + 2879, etag=etag)
        if etag is None:
            etag, total = m["etag"], m["object_bytes"]
            if not etag or not total:
                raise RedshiftLabError("FITS object identity metadata missing")
        if m["etag"] != etag or m["object_bytes"] != total or not all(32 <= x < 127 for x in b):
            raise RedshiftLabError("Inconsistent FITS header object")
        parts.append(b)
        offset += 2880
        if any(b[i : i + 8] == b"END     " for i in range(0, 2880, 80)):
            h = fits.Header.fromstring(b"".join(parts).decode("ascii"))
            headers.append(h)
            parts = []
            if len(headers) == 1 and h["NAXIS"] != 0:
                raise RedshiftLabError("Nonempty primary HDU unsupported")
        if offset > 262144:
            raise RedshiftLabError("FITS header bound exceeded")
    if headers[1]["XTENSION"] != "BINTABLE" or headers[1]["PCOUNT"] != 0:
        raise RedshiftLabError("Unsupported FITS table/heap")
    return headers[0], headers[1], offset, etag, total
