"""Aggregate export access/integrity boundaries, independent of any survey archive."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from redshiftlab.errors import RedshiftLabError
from redshiftlab.provenance import json_bytes
from redshiftlab.reporting.export import (
    INPUTS,
    FrozenInputs,
    compact,
    execute_export,
    load_plan,
    public_safe,
    verify_export,
)

ROOT = Path(__file__).resolve().parents[2]


def test_export_dry_run_never_opens_inputs(tmp_path, monkeypatch):
    def closed(*args, **kwargs):
        raise AssertionError("Dry run must not open result inputs")

    monkeypatch.setattr("redshiftlab.reporting.export.FrozenInputs", closed)
    q = execute_export(ROOT / "configs/phase09.json", tmp_path)
    assert q["status"] == "dry_run" and not q["scientific_computation"]
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "change",
    [
        {"object_examples": True},
        {"allow_scientific_fitting": True},
        {"public_directory": "web/public/research/../../private"},
        {"source_run": "../escape"},
        {"evidence_kind": "synthetic_fixture"},
        {
            "resources": {
                **json.loads((ROOT / "configs/phase09.json").read_text())["resources"],
                "max_export_bytes": 24_000_001,
            }
        },
    ],
)
def test_export_scope_expansion_rejected(tmp_path, change):
    c = json.loads((ROOT / "configs/phase09.json").read_text())
    c.update(change)
    p = tmp_path / "plan.json"
    p.write_bytes(json_bytes(c))
    with pytest.raises(RedshiftLabError):
        load_plan(p)


def test_public_boundary_rejects_nested_objects_and_preserves_extended_status():
    for field in [
        "target_id",
        "z_spec",
        "raw_quantiles",
        "native_quantiles",
        "failure_examples",
        "fit_ids",
    ]:
        with pytest.raises(RedshiftLabError):
            public_safe({"nested": [{"metadata": {field: [1]}}]})
    for value in [np.nan, np.inf, -np.inf]:
        with pytest.raises(RedshiftLabError):
            public_safe({"metric": value})
    q = {
        "metric": {"value": None, "status": "positive_infinity"},
        "empty": {"rows": 0, "metrics": None},
        "weight_summary": {"raw_ratio_quantiles": [0.1, 0.5, 1, 2, 3]},
    }
    public_safe(q)
    assert json.loads(compact(q)) == q


def frozen_fixture(root):
    c = json.loads((ROOT / "configs/phase09.json").read_text())
    for key in INPUTS:
        p = root / "inputs" / key
        p.mkdir(parents=True)
        meta = {
            "phase": "07" if key == "numerical_freeze" else "08",
            "status": "success",
            "files": {},
        }
        if key == "source_run":
            meta.update(kind="phase08_final_run", profile_only=False, labels_used=["test"])
        if key == "comparison_freeze":
            meta["kind"] = "phase06_comparison_freeze"
        if key == "acceptance":
            body = b'{"status":"passed"}\n'
            (p / "final_validation.json").write_bytes(body)
            meta.update(status="passed", run_manifest_sha256=c["source_run_manifest_sha256"])
            meta["files"]["final_validation.json"] = {
                "bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
            }
        (p / "manifest.json").write_bytes(json_bytes(meta))
        c[key] = str(p.relative_to(root))
        c[key + "_manifest_sha256"] = hashlib.sha256((p / "manifest.json").read_bytes()).hexdigest()
    # Acceptance follows the fixture's exact final-run manifest, not the real release.
    p = root / c["acceptance"] / "manifest.json"
    m = json.loads(p.read_text())
    m["run_manifest_sha256"] = c["source_run_manifest_sha256"]
    p.write_bytes(json_bytes(m))
    c["acceptance_manifest_sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
    return c


def test_frozen_reader_denies_catalogs_and_object_arrays_before_open(tmp_path):
    c = frozen_fixture(tmp_path)
    reader = FrozenInputs(tmp_path, c)
    for key, name in [
        ("benchmark", "private/labels_test.parquet"),
        ("benchmark", "covariates/test.parquet"),
        ("benchmark", "identities.parquet"),
        ("source_run", "observations.npz"),
        ("source_run", "predictions/F1_17_random_control_P1.npz"),
        ("predictors", "F1_17/ratio_outputs.npz"),
        ("source_run", "analysis/unknown.npz"),
    ]:
        with pytest.raises(RedshiftLabError):
            reader.bytes(key, name)
    with pytest.raises(RedshiftLabError):
        reader.arrays("analysis/arbitrary.npz")
    path = tmp_path / c["source_run"] / "manifest.json"
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(RedshiftLabError, match="Frozen input changed"):
        FrozenInputs(tmp_path, c)


def public_fixture(root):
    data = {
        "schema_version": 1,
        "export_id": "fixture",
        "evidence_kind": "synthetic_fixture",
        "provenance": {"source_run": "test-only"},
        "data": {
            "coverage": {"value": 0.0, "status": "finite"},
            "likelihood": {"value": None, "status": "positive_infinity"},
        },
    }
    p = root / "overview.json"
    p.write_bytes(compact(data))
    m = {
        "kind": "phase09_aggregate_export",
        "phase": "09",
        "schema_version": 1,
        "export_id": "fixture",
        "evidence_kind": "synthetic_fixture",
        "input_manifests": {"source_run": "test-only"},
        "object_examples_exported": 0,
        "catalog_value_reads": 0,
        "files": {
            "overview.json": {
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                "bytes": p.stat().st_size,
            }
        },
    }
    (root / "manifest.json").write_bytes(compact(m))
    return m, data


def test_public_integrity_kind_enforcement_and_no_undeclared_payload(tmp_path):
    m, data = public_fixture(tmp_path)
    assert verify_export(tmp_path)["evidence_kind"] == "synthetic_fixture"
    p = tmp_path / "overview.json"
    p.write_bytes(p.read_bytes() + b" ")
    with pytest.raises(RedshiftLabError, match="integrity"):
        verify_export(tmp_path)
    data["evidence_kind"] = "measured_locked"
    p.write_bytes(compact(data))
    m["files"]["overview.json"] = {
        "bytes": p.stat().st_size,
        "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
    }
    (tmp_path / "manifest.json").write_bytes(compact(m))
    with pytest.raises(RedshiftLabError, match="Mixed evidence"):
        verify_export(tmp_path)
    public_fixture(tmp_path)
    (tmp_path / "unexpected.npz").write_bytes(b"not a permitted output")
    with pytest.raises(RedshiftLabError, match="Undeclared"):
        verify_export(tmp_path)
