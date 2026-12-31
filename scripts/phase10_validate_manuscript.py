"""Independently check claim pointers and exact CSV round trips against frozen packets."""

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def at(doc, pointer):
    for key in pointer.lstrip("/").split("/"):
        key = key.replace("~1", "/").replace("~0", "~")
        doc = doc[int(key)] if isinstance(doc, list) else doc[key]
    return doc


def raw(v):
    if isinstance(v, dict):
        return v.get("value"), v["status"]
    return (v, "finite") if v is not None else (None, "not_applicable")


def equal_csv(text, value):
    assert text == "" if value is None else float(text) == value


def check(root, manuscript, receipt):
    root, manuscript, receipt = Path(root), Path(manuscript), Path(receipt)
    c = json.loads((root / "configs/phase10.json").read_text())
    export = root / c["aggregate_export"]
    assert digest(export / "manifest.json") == c["aggregate_manifest_sha256"]
    manifest = json.loads((export / "manifest.json").read_text())
    ledger = json.loads((manuscript / "claim_ledger.json").read_text())
    documents = {}

    def document(path):
        if path not in documents:
            documents[path] = json.loads(path.read_text())
        return documents[path]

    for name, value in ledger["claims"].items():
        path = root / value["source"]
        assert digest(path) == value["source_sha256"], name
        saved = at(document(path), value["json_pointer"])
        assert saved == value["original"], name
        n, status = raw(saved)
        assert n == value["value"] and status == value["status"], name
        assert format(n, value["format"]) == value["display"], name
    text = (manuscript / "manuscript.md").read_text()
    assert "{{" not in text and "turn" + "67view" not in text
    references = json.loads((root / "paper/references.json").read_text())
    assert len(references) == 18
    for citation in re.findall(r"\[([0-9,]+)\]", text):
        assert all(1 <= int(n) <= len(references) for n in citation.split(","))
    count = {}
    for table in sorted((manuscript / "tables").glob("*_all_*.csv")):
        paired = table.name.endswith("_paired.csv")
        rows = list(csv.DictReader(table.open()))
        for row in rows:
            path = export / row["source_file"]
            assert digest(path) == manifest["files"][row["source_file"]]["sha256"]
            q = at(document(path), row["json_pointer"])
            assert int(row["rows"]) == q["rows"] and int(row["blocks"]) == q["blocks"]
            assert row["cohort"] == q["cohort"]
            v = q["difference"] if paired else (q.get("metrics") or {}).get(row["metric"])
            value, status = raw(v)
            equal_csv(row["difference" if paired else "value"], value)
            assert row["status" if paired else "value_status"] == status
            ci = q.get("uncertainty") or {}
            if not paired:
                assert row["record_status"] == q["status"]
                ci = ci.get(row["metric"], {})
            bounds = ci.get("interval")
            for j, side in enumerate(["low", "high"]):
                value, status = raw(bounds[j]) if bounds else (None, "not_available")
                equal_csv(row["ci_" + side], value)
                assert row["ci_" + side + "_status"] == status
            assert row["ci_status"] == ci.get("status", "not_available")
        count[table.name] = len(rows)
    assert count == {
        "benchmark_all_metrics.csv": 13622,
        "benchmark_all_paired.csv": 4795,
        "population_all_metrics.csv": 12100,
        "population_all_paired.csv": 560,
    }
    for figure in ledger["figures"]:
        assert digest(root / figure["source"]) == figure["sha256"]
        assert digest(manuscript / "figures" / (figure["figure"] + ".png")) == figure["sha256"]
    result = {
        "phase": "10",
        "status": "passed",
        "evidence_kind": "measured_locked",
        "claim_count": len(ledger["claims"]),
        "exact_csv_rows": count,
        "figures_byte_identical": len(ledger["figures"]),
        "references": len(references),
        "manuscript_sha256": digest(manuscript / "manuscript.md"),
        "claim_ledger_sha256": digest(manuscript / "claim_ledger.json"),
        "aggregate_manifest_sha256": c["aggregate_manifest_sha256"],
        "csv_values_and_intervals_exact": True,
        "empty_and_infinite_statuses_preserved": True,
        "scientific_fits": 0,
        "catalog_value_reads": 0,
        "full_official_acknowledgments_inserted": False,
        "human_scientific_validation_recorded": False,
        "publication_ready": False,
    }
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.open("x").write(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument("--manuscript", type=Path, required=True)
    p.add_argument("--receipt", type=Path, required=True)
    args = p.parse_args()
    check(args.root, args.manuscript, args.receipt)
