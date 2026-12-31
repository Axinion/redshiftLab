"""Seal a local Phase10 author-review candidate, without claiming publication readiness."""

import hashlib
import json
import subprocess
import tomllib
import zipfile
from pathlib import Path

from redshiftlab.models.experiment import storage
from redshiftlab.provenance import (
    create_bundle,
    json_bytes,
    runtime_context,
    utc_now,
    verify_bundle,
)

ROOT = Path(__file__).resolve().parents[3]


def read(path):
    return json.loads(path.read_text())


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1_048_576), b""):
            h.update(chunk)
    return h.hexdigest()


def entry(path):
    return {"sha256": sha(path), "bytes": path.stat().st_size}


def main():
    r = ROOT
    a = r / "artifacts/phase10"
    e = r / "research/evidence/phase10"
    c = read(r / "configs/phase10.json")
    before = read(e / "preservation_before.json")
    final = read(a / "candidate-v4/result.json")
    assert final["status"] == "passed" and final["raw_catalog_or_model_files"] == 0
    assert read(a / "final-wheel-smoke.json")["source_files_byte_matched"] == 55
    assert read(a / "clean-export-verify.json")["status"] == "verified"
    assert "167 passed, 21 warnings" in (a / "clean-source-tests-v3.log").read_text()
    assert "pass 4" in (a / "clean-frontend-tests.log").read_text()
    assert (a / "lint-final.log").read_text().strip() == "All checks passed!"
    reproduction = read(e / "reproduction.json")
    manuscript = read(e / "manuscript_validation.json")
    pdf = read(e / "pdf_validation.json")
    citation = read(e / "citation_validation.json")
    assert all(v["status"] == "passed" for v in [reproduction, manuscript, pdf, citation])
    assert manuscript["claim_count"] == 55 and pdf["pages"] == 16
    assert sha(r / "paper/manuscript.md") == manuscript["manuscript_sha256"]
    assert sha(r / "paper/claim_ledger.json") == manuscript["claim_ledger_sha256"]
    assert sha(r / "CITATION.cff") == citation["citation_sha256"]
    assert sha(r / "output/pdf/redshiftlab-manuscript.pdf") == pdf["sha256"]
    assert sha(r / c["aggregate_export"] / "manifest.json") == c["aggregate_manifest_sha256"]
    assert sha(r / c["source_run"] / "manifest.json") == c["source_run_manifest_sha256"]
    old = read(a / "candidate-v3/source_inventory.json")["files"]
    files = read(a / "candidate-v4/source_inventory.json")["files"]
    for name, item in files.items():
        assert entry(r / name) == item, name
        if name.startswith(("src/", "tests/", "scripts/", "configs/", "web/")) or name in {
            "uv.lock",
            "pyproject.toml",
            "CITATION.cff",
            "LICENSE",
        }:
            assert old.get(name) == item, name
    changed = [
        name
        for name, item in before["files"].items()
        if not (r / name).is_file() or entry(r / name) != item
    ]
    assert changed == ["pyproject.toml"], changed
    original_pyproject = subprocess.check_output(
        ["git", "show", before["git_head"] + ":pyproject.toml"], cwd=r
    )
    assert (
        hashlib.sha256(original_pyproject).hexdigest()
        == before["files"]["pyproject.toml"]["sha256"]
    )
    original = tomllib.loads(original_pyproject.decode())
    current = tomllib.loads((r / "pyproject.toml").read_text())
    allowed_metadata = ["authors", "license", "license-files", "description", "urls"]
    for key in allowed_metadata:
        original["project"].pop(key, None)
        current["project"].pop(key, None)
    assert original == current
    ctx = runtime_context(r)
    assert (
        ctx["source_tree_sha256"]
        == "bce7715cdf266c46a079c1d60571ee4a3b62a2ebe710ff440bf628f5dcf9c65a"
    )
    assert ctx["master_sha256"] == before["files"]["RedshiftLab_Master_Project_Plan.md"]["sha256"]
    assert ctx["dependency_lock_sha256"] == before["files"]["uv.lock"]["sha256"]
    assert (
        subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=r, text=True).strip()
        == before["git_head"]
    )
    subprocess.run(["git", "diff", "--check"], cwd=r, check=True)

    payload = {
        "manuscript/redshiftlab-manuscript.pdf": r / "output/pdf/redshiftlab-manuscript.pdf",
        "manuscript/manuscript.md": r / "paper/manuscript.md",
        "manuscript/claim_ledger.json": r / "paper/claim_ledger.json",
        "manuscript/references.json": r / "paper/references.json",
        "manuscript/references.bib": r / "paper/references.bib",
        "source/SOURCE_INVENTORY.json": a / "candidate-v4/source_inventory.json",
        "LICENSE": r / "LICENSE",
        "CITATION.cff": r / "CITATION.cff",
        "README.md": r / "release/RELEASE_NOTES.md",
        "PHASE10_HANDOFF.md": r / "docs/phase10.md",
        "REPRODUCIBILITY.md": r / "docs/reproducibility.md",
        "ATTRIBUTION_REVIEW_REQUIRED.md": r / "release/ATTRIBUTION.md",
        "THIRD_PARTY_NOTICES.md": r / "THIRD_PARTY_NOTICES.md",
        "explorer/LICENSE": r / "LICENSE",
    }
    for path in (a / "candidate-v4/dist").iterdir():
        payload["source/" + path.name] = path
    for folder, destination in [
        (a / "manuscript-v4/tables", "tables"),
        (r / "paper/figures", "figures"),
        (r / ".cache/phase10/clean-extracted-v3/redshiftlab-0.1.0/web/dist", "explorer"),
    ]:
        for path in folder.rglob("*"):
            if path.is_file():
                payload[destination + "/" + str(path.relative_to(folder))] = path
    for path in e.glob("*.json"):
        if path.name != "preservation_before.json":
            payload["evidence/" + path.name] = path
    payload["evidence/scientific-clean-replay.json"] = a / "scientific-clean-replay-v1.json"
    payload["evidence/source-tests.log"] = a / "clean-source-tests-v3.log"
    payload["evidence/final-wheel-smoke.json"] = a / "final-wheel-smoke.json"
    inventory = {name: entry(path) for name, path in sorted(payload.items())}
    reviewer_manifest = {
        "phase": "10",
        "kind": "local_reviewer_candidate",
        "publication_ready": False,
        "author": "Mihir Pandya",
        "code_license": "MIT",
        "files": inventory,
        "aggregate_manifest_sha256": c["aggregate_manifest_sha256"],
        "conditions": [
            "full official survey acknowledgment insertion/review",
            "human scientific verification",
            "manuscript distribution/submission rights",
        ],
        "no_raw_catalogs_model_states_or_object_examples": True,
    }
    archive = a / "redshiftlab-0.1.0-review-candidate.zip"
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for name, path in sorted(payload.items()):
            z.write(path, name)
        z.writestr("REVIEW_MANIFEST.json", json_bytes(reviewer_manifest))
    with zipfile.ZipFile(archive) as z:
        for name, item in inventory.items():
            assert hashlib.sha256(z.read(name)).hexdigest() == item["sha256"], name
    (a / "reviewer_manifest.json").open("xb").write(json_bytes(reviewer_manifest))
    packages = {name: entry(r / name) for name in final["packages"]}
    packages[str(archive.relative_to(r))] = entry(archive)
    packages["output/pdf/redshiftlab-manuscript.pdf"] = entry(
        r / "output/pdf/redshiftlab-manuscript.pdf"
    )
    assert max(x["bytes"] for x in packages.values()) < c["resources"]["max_archive_bytes"]
    sums = "".join(f"{v['sha256']}  {name}\n" for name, v in sorted(packages.items()))
    (a / "SHA256SUMS.txt").open("x").write(sums)
    checks = {
        "phase": "10",
        "status": "technical_checks_passed_author_review_required",
        "utc": utc_now(),
        "runtime": ctx,
        "packages": packages,
        "source_only_python_tests": 167,
        "existing_deprecation_warnings": 21,
        "frontend_domain_tests": 4,
        "clean_static_build_byte_identical": True,
        "scientific_cached_replay": reproduction["scientific_cached_replay"],
        "scalar_records_verified": 55,
        "exact_csv_rows": manuscript["exact_csv_rows"],
        "pdf_pages": 16,
        "pdf_and_manuscript_rebuild_byte_identical": True,
        "citation_schema": "official CFF1.2.0 / Draft7",
        "code_license": "MIT",
        "historical_files_checked": len(before["files"]),
        "historical_data_artifact_source_mismatches": [],
        "declared_prior_file_changes": changed,
        "pyproject_changes_metadata_only": allowed_metadata,
        "master_and_scientific_frontend_locks_unchanged": True,
        "frozen_results_deferred_comparisons_pilot_exclusions_failures_preserved": True,
        "final_holdout_state": "exposed once in Phase08; no new original catalog access or tuning",
        "full_official_acknowledgments_inserted": False,
        "independent_human_scientific_validation": False,
        "manuscript_publication_rights_selected": False,
        "public_release_ready": False,
        "public_publication_performed": False,
        "doi_reserved_or_assigned": False,
        "git_mutations": False,
        "submission_deployment_outreach_sending": False,
        "gate_scope": "local preparation and automated technical audit; author review remains open",
        "stop_at_phase10_gate": True,
    }
    content = {"checks.json": json_bytes(checks)}
    for name, path in {
        "protocol.md": r / "research/phase10_protocol.md",
        "config.json": r / "configs/phase10.json",
        "handoff.md": r / "docs/phase10.md",
        "reproduction.json": e / "reproduction.json",
        "manuscript_validation.json": e / "manuscript_validation.json",
        "pdf_validation.json": e / "pdf_validation.json",
        "citation_validation.json": e / "citation_validation.json",
        "sources.json": e / "sources.json",
        "development_history.json": e / "development_history.json",
        "candidate_result.json": a / "candidate-v4/result.json",
        "source_inventory.json": a / "candidate-v4/source_inventory.json",
        "SHA256SUMS.txt": a / "SHA256SUMS.txt",
        "gate_recipe.py": Path(__file__),
        "test_log.txt": a / "clean-source-tests-v3.log",
        "cff_schema.json": r / ".cache/phase10/cff-schema.json",
    }.items():
        content[name] = path.read_bytes()
    assert len(content) <= 16
    bundle = create_bundle(
        r,
        "phase10-acceptance-v1",
        content,
        {
            "phase": "10",
            "kind": "phase10_local_release_review",
            "status": "technical_checks_passed_author_review_required",
            "scope": checks["gate_scope"],
            "public_release_ready": False,
            "public_publication_performed": False,
            "scientific_fits": 0,
            "original_catalog_value_reads": 0,
        },
    )
    verified = verify_bundle(bundle)
    assert verified["phase"] == "10" and not verified["public_release_ready"]
    use = storage(r)
    phase_bytes = sum(p.stat().st_size for p in a.rglob("*") if p.is_file())
    assert max(use.values()) < c["resources"]["max_working_bytes"]
    assert phase_bytes < c["resources"]["max_new_artifact_bytes"]
    cache = r / ".cache/phase10"
    cache_bytes = sum(p.stat().st_size for p in cache.rglob("*") if p.is_file())
    checks.update(
        {
            "acceptance": str(bundle.relative_to(r)),
            "acceptance_manifest_sha256": sha(bundle / "manifest.json"),
            "storage_after_seal": use,
            "phase_artifact_bytes_after_seal": phase_bytes,
            "fresh_dependency_and_audit_cache_logical_bytes": cache_bytes,
            "cache_accounting": (
                "Separate hardlinked/cached dependencies and extracted review sources; "
                "not unique physical allocation."
            ),
            "all_measured_resource_caps_passed": True,
            "max_observed_scientific_replay_python_rss_bytes": 500137984,
            "unmeasured_resource_fields": [
                "whole-session simultaneous process RSS",
                "node build peak RSS",
            ],
        }
    )
    (e / "final_validation.json").open("xb").write(json_bytes(checks))
    print(
        json.dumps(
            {
                k: checks[k]
                for k in [
                    "status",
                    "acceptance",
                    "acceptance_manifest_sha256",
                    "storage_after_seal",
                    "phase_artifact_bytes_after_seal",
                    "public_release_ready",
                    "stop_at_phase10_gate",
                ]
            }
        )
    )


if __name__ == "__main__":
    main()
