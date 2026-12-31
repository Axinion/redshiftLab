"""Release-boundary and empty/status regressions; no real archive needed."""

import json
import shutil
from pathlib import Path

import pytest

from scripts.phase10_manuscript import formatted, metric_rows, pointer, record_index
from scripts.phase10_release import eligible, source_files, validate_citation

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    "path",
    [
        "data/raw/catalog.csv",
        "artifacts/model.json",
        "src/redshiftlab/models/state.npz",
        "web/public/research/phase09-v2/overview.json",
        "web/node_modules/pkg/index.js",
        "research/evidence/phase09/preservation_before.json",
        ".env",
        "docs/secret.pem",
        "../README.md",
        "/private/key",
        "",
    ],
)
def test_private_or_generated_release_inputs_are_excluded(path):
    assert not eligible(path)


def test_legitimate_data_module_and_source_docs_are_included():
    assert eligible("src/redshiftlab/data/schema.py")
    assert eligible("tests/fixtures/canonical.csv")
    assert eligible("tests/fixtures/synthetic_origin.txt")
    assert eligible("paper/manuscript.md")
    assert eligible("CITATION.cff")
    assert eligible("web/public/mark.svg")


def test_external_symlink_cannot_enter_source_candidate(tmp_path):
    (tmp_path / "docs").mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text("private review material")
    (tmp_path / "docs/linked.md").symlink_to(outside)
    with pytest.raises(ValueError, match="must not link"):
        source_files(tmp_path)


def test_empty_cohort_with_null_uncertainty_remains_explicit():
    class Sources:
        manifest = {"cohorts": [{"id": "empty"}], "definitions": {}}

        def data(self, name):
            return {
                "aggregate": [
                    {
                        "family": "F1/random_control/B0/uncalibrated",
                        "cohort": "empty",
                        "rows": 0,
                        "blocks": 0,
                        "status": "empty",
                        "metrics": None,
                        "uncertainty": None,
                    }
                ],
                "per_seed": [],
            }

    rows = metric_rows(Sources(), "benchmark")
    assert len(rows) == 2
    assert all(r["rows"] == 0 and r["value"] is None for r in rows)
    assert all(r["record_status"] == "empty" and r["ci_low"] is None for r in rows)


def test_infinite_missing_and_actual_zero_never_collapse():
    assert formatted({"status": "positive_infinity", "value": None}) == "+inf"
    assert formatted(None) == "NA"
    assert formatted({"status": "finite", "value": 0}) == "0.000000"


def test_ambiguous_claim_selection_is_rejected():
    with pytest.raises(ValueError, match="one frozen record"):
        record_index([{"family": "x"}, {"family": "x"}], family="x")
    with pytest.raises(ValueError):
        record_index([], family="x")


def test_json_pointer_preserves_escaped_metric_names():
    doc = {"a/b~c": [{"value": 0.0003177846868585542}]}
    assert pointer(doc, "/a~1b~0c/0/value") == doc["a/b~c"][0]["value"]


def test_citation_uses_approved_metadata_without_fictitious_release(tmp_path):
    for name in ["CITATION.cff", "LICENSE", "pyproject.toml"]:
        shutil.copyfile(ROOT / name, tmp_path / name)
    assert validate_citation(tmp_path)["doi_assigned"] is False
    p = tmp_path / "CITATION.cff"
    p.write_text(p.read_text() + '\ndoi: "10.0000/fake"\n')
    with pytest.raises(AssertionError):
        validate_citation(tmp_path)


def test_current_release_config_forbids_posting_and_new_science():
    config = json.loads((ROOT / "configs/phase10.json").read_text())
    for key in [
        "scientific_fitting",
        "new_catalog_value_reads",
        "public_publication",
        "doi_reservation",
        "outreach_sending",
    ]:
        assert config[key] is False
