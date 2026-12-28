"""Independent decoder check on the immutable checkpoint; automatic QA only."""

import json
import os
import runpy
from pathlib import Path

from astropy.io import fits

from redshiftlab.data.fits_frame import SourceCatalog, load_plan
from redshiftlab.data.fits_io import RangeClient, fetch_headers
from redshiftlab.data.pilot import selected_fields
from redshiftlab.provenance import json_bytes

root = Path(__file__).resolve().parents[3]
here = Path(__file__).resolve().parent
os.environ["REDSHIFTLAB_OFFLINE"] = "1"
check = runpy.run_path(str(here / "validate.py"))["independent_decode"]
plan, _ = load_plan(root / "configs/phase03_fits05_science.json", root)
client = RangeClient(root, plan, offline=True)
source = SourceCatalog(client)
mapping = [
    f.__dict__ for f in selected_fields(json.loads((root / plan["canonical_schema"]).read_text()))
]
results, used = [], set()
for (url, lo, hi), (path, manifest) in client.entries.items():
    if url in used:
        continue
    if url == source.url:
        header, start = source.header, source.start
        primary = fits.Header.fromstring((root / plan["source_primary_header"]).read_text())
        names = sorted({f["source"] for f in mapping if f["table"] == "zpix"} | {"objtype"})
    else:
        if len(used - {source.url}) >= 2:
            continue
        primary, header, start, _, _ = fetch_headers(client, url)
        names = sorted(
            {
                {"morphtype": "type", "brick_objid": "objid"}.get(f["source"], f["source"])
                for f in mapping
                if f["table"] == "photometry"
            }
        )
    width = header["NAXIS1"]
    if lo < start or (lo - start) % width or (hi - lo + 1) % width or hi - lo < width:
        continue
    body, _ = client.get(url, lo, hi, etag=manifest["etag"])
    results.append({"bundle": path.name, **check(body, primary, header, names)})
    used.add(url)
assert len(results) == 3
report = {
    "status": "passed",
    "scope": "Independent automatic decoding on sealed checkpoint; no outcome values exported",
    "comparisons": results,
}
(here / "decoder_preflight.json").write_bytes(json_bytes(report))
print(json.dumps(report))
