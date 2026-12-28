import csv
import io
import json
from dataclasses import replace
from pathlib import Path

import pytest

from redshiftlab.config import load_config
from redshiftlab.data.pilot import load_plan, parse_batch, pilot_query, require_pilot
from redshiftlab.errors import RedshiftLabError

ROOT = Path(__file__).resolve().parents[2]


def snapshot():
    from redshiftlab.data.pilot import EXTRA_FIELDS
    from redshiftlab.data.schema import FIELDS

    tables = {"desi_dr1.zpix": {}, "desi_dr1.photometry": {}}
    for f in (*FIELDS, *EXTRA_FIELDS):
        tables[f"desi_dr1.{f.table}"][f.source] = {"datatype": f.dtype, "unit": f.unit}
    return {"tables": tables}


def test_plan_bounds_and_deterministic_query(tmp_path):
    cfg = load_config(ROOT / "configs/pilot.yaml")
    plan = load_plan(ROOT / "configs/pilot_plan.yaml", cfg)
    assert plan["source_row_cap"] == 10000
    q, mapping = pilot_query(snapshot(), 144, "dark", 250)
    assert "healpix >= 9216" in q and "healpix < 9280" in q
    assert "LIMIT 250) AS z LEFT JOIN" in q and q.endswith("LIMIT 501")
    assert "zwarn = 0" not in q and "z.z >" not in q
    assert "matched_photometry_id" in {f["name"] for f in mapping}
    p = tmp_path / "plan.json"
    p.write_text(json.dumps({**plan, "source_row_cap": 100000}))
    with pytest.raises(RedshiftLabError):
        load_plan(p, cfg)
    with pytest.raises(RedshiftLabError):
        require_pilot(replace(cfg, profile="core"))
    for pixel, program, count in ((-1, "dark", 5), (1, "other", 5), (1, "dark", 251)):
        with pytest.raises(RedshiftLabError):
            pilot_query(snapshot(), pixel, program, count)


def test_left_join_nulls_and_exact_ids_are_audited():
    cfg = load_config(ROOT / "configs/pilot.yaml")
    _, mapping = pilot_query(snapshot(), 144, "bright", 2)
    row = {}
    for field in mapping:
        row[field["name"]] = (
            ""
            if field["table"] == "photometry"
            else {"int64": "0", "float64": "0", "boolean": "t", "string": "unused"}[field["dtype"]]
        )
    row.update(
        target_id="9007199254740993",
        healpix64="9216",
        survey="main",
        program="bright",
        spectype="GALAXY",
        zwarn="4",
        z_spec="-0.01",
    )

    def encode(rows):
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=list(row))
        writer.writeheader()
        writer.writerows(rows)
        return stream.getvalue().encode()

    rows, audit = parse_batch(encode([row]), mapping, cfg, 2, 144, "bright")
    assert rows[0]["target_id"] == 9007199254740993
    assert rows[0]["ls_id"] is None
    assert rows[0]["z_spec"] == -0.01 and rows[0]["zwarn"] == 4
    assert audit["unmatched_rows"] == 1
    with pytest.raises(RedshiftLabError, match="One-to-many"):
        parse_batch(encode([row, row]), mapping, cfg, 2, 144, "bright")
