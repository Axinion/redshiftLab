"""Seal corrected Phase07 package/provenance checks without touching original artifacts."""

import json
import os
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

from redshiftlab.calibration.workflow import seal
from redshiftlab.models.experiment import storage
from redshiftlab.models.probabilistic import verify_artifacts
from redshiftlab.provenance import (
    create_bundle,
    json_bytes,
    runtime_context,
    utc_now,
    verify_bundle,
)
from redshiftlab.splits.bundle import file_hash

ROOT = Path(__file__).resolve().parents[3]


def read(p):
    return json.loads(p.read_text())


def main():
    r = ROOT
    e = r / "research/evidence/phase07"
    v = read(e / "validation_v2.json")
    assert v["status"] == "passed" and v["scientific_metric_json_equal_to_v1"]
    assert v["scientific_arrays_equal_to_v1"] > 0
    frozen = r / "data/raw/phase07-metadata-repair-freeze"
    fm = verify_bundle(frozen)
    source = {str(p.relative_to(r)): file_hash(p) for p in sorted((r / "src").rglob("*.py"))}
    assert source == read(frozen / "source_index.json")
    assert (r / "configs/phase07_v2.json").read_bytes() == (frozen / "plan.json").read_bytes()
    assert (r / "research/phase07_protocol.md").read_bytes() == (
        frozen / "protocol.md"
    ).read_bytes()
    for name in ["phase07-profile-v2", "phase07-population-v2"]:
        m = verify_artifacts(r / "artifacts" / name)
        assert m["phase"] == "07" and m["final_test_state"] == "closed"
    dist = r / "artifacts/phase07/dist-v2"
    sdist = dist / "redshiftlab-0.1.0.tar.gz"
    wheel = dist / "redshiftlab-0.1.0-py3-none-any.whl"
    archived = []
    with tarfile.open(sdist) as t:
        for member in t.getmembers():
            if not member.isfile():
                continue
            rel = Path(*Path(member.name).parts[1:])
            assert rel.parts[0] not in {
                "data",
                "artifacts",
                ".venv",
                ".cache",
                ".git",
                ".agents",
                ".codex",
            }
            assert rel.name != "preservation_before.json"
            if str(rel) == "PKG-INFO":
                continue
            assert (r / rel).is_file(), str(rel)
            assert t.extractfile(member).read() == (r / rel).read_bytes(), str(rel)
            archived.append(str(rel))
    for p in (r / "src").rglob("*.py"):
        assert str(p.relative_to(r)) in archived
    assert "docs/phase07.md" in archived and "configs/phase07_v2.json" in archived
    assert "research/evidence/phase07/validate.py" in archived
    count = 0
    with zipfile.ZipFile(wheel) as z:
        for p in sorted((r / "src").rglob("*.py")):
            assert z.read(str(p.relative_to(r / "src"))) == p.read_bytes()
            count += 1
        assert not any(n.startswith(("data/", "artifacts/")) for n in z.namelist())
    with tempfile.TemporaryDirectory(prefix="redshiftlab-phase07-wheel-") as td:
        env = {**os.environ, "PYTHONPATH": str(wheel)}

        def call(args):
            return subprocess.run(
                [sys.executable, *args], cwd=td, env=env, capture_output=True, text=True, timeout=60
            )

        result = call(["-c", "import redshiftlab; print(redshiftlab.__file__)"])
        assert result.returncode == 0 and str(wheel) in result.stdout
        result = call(
            [
                "-m",
                "redshiftlab",
                "population",
                "--config",
                str(r / "configs/phase07_v2.json"),
                "--dry-run",
            ]
        )
        assert result.returncode == 0 and json.loads(result.stdout)["status"] == "dry_run"
        result = call(["-m", "redshiftlab", "evaluate", "--bundle", "unopened", "--role", "test"])
        assert (
            result.returncode == 2
            and "closed until Phase08" in json.loads(result.stderr)["message"]
        )
        result = call(["-m", "redshiftlab", "report"])
        assert (
            result.returncode == 2 and "requires Phase 08" in json.loads(result.stderr)["message"]
        )
        assert not list(Path(td).iterdir())
    assert (r / "artifacts/phase07/lint-final-v2.log").read_text().strip() == "All checks passed!"
    assert "already formatted" in (r / "artifacts/phase07/format-final-v2.log").read_text()
    review = r / "artifacts/phase07-review-v2"
    rm = seal(
        review,
        r,
        "phase07_development_review",
        {
            "phase": "07",
            "population_manifest_sha256": v["run_manifest_sha256"],
            "scope": "Corrected metadata; original scientific arrays and comparisons unchanged",
        },
    )
    assert rm["phase"] == "07"
    verify_artifacts(review)
    before = read(e / "preservation_before.json")
    changed = []
    for name, entry in before["files"].items():
        p = r / name
        if not p.is_file() or p.stat().st_size != entry["bytes"] or file_hash(p) != entry["sha256"]:
            changed.append(name)
    assert not changed, changed
    assert (r / "RedshiftLab_Master_Project_Plan.md").read_bytes() == Path(
        "/Users/mihirpandya/Downloads/RedshiftLab_Master_Project_Plan.md"
    ).read_bytes()
    assert (
        file_hash(r / "data/raw/phase06-calibration-v1-comparison/manifest.json")
        == v["phase06_comparison_manifest_sha256"]
    )
    assert (
        file_hash(r / "artifacts/phase07-population-v1/manifest.json")
        == fm["parent_run_manifest_sha256"]
    )
    assert datetime.fromisoformat(utc_now()) < datetime.fromisoformat(fm["cumulative_deadline_utc"])
    context = runtime_context(r)
    use = storage(r)

    def phase_bytes():
        return sum(
            p.stat().st_size
            for top in ["artifacts", "data/raw"]
            for d in (r / top).glob("phase07*")
            for p in d.rglob("*")
            if p.is_file()
        )

    evidence = sum(p.stat().st_size for p in e.rglob("*") if p.is_file())
    assert phase_bytes() + evidence + 65536 < 200_000_000 and max(use.values()) < 5_000_000_000
    value = {
        "status": "passed",
        "phase": "07",
        "created_utc": utc_now(),
        "runtime": context,
        "offline_tests": {"passed": 136, "log": "artifacts/phase07/tests-repair-final.log"},
        "lint": "passed",
        "format": "passed",
        "historical_files_checked": len(before["files"]),
        "historical_mismatches": changed,
        "master_unchanged": True,
        "lock_unchanged": True,
        "source_matches_repair_freeze": True,
        "sdist_files_byte_matched": len(archived),
        "wheel_source_files_byte_matched": count,
        "package_private_data_or_artifacts": False,
        "clean_directory_wheel": {
            "import": True,
            "population_dry_run": True,
            "test_rejected": True,
            "phase08_report_rejected": True,
            "no_files_created": True,
        },
        "scientific_arrays_equal_to_v1": v["scientific_arrays_equal_to_v1"],
        "retained_failures": ["phase07-wide-bin-check-failure", "phase07-phase-tag-failure"],
        "phase06_comparison_unchanged": True,
        "review_manifest_sha256": file_hash(review / "manifest.json"),
        "validation_v2_sha256": file_hash(e / "validation_v2.json"),
        "packages": {
            str(p.relative_to(r)): {"bytes": p.stat().st_size, "sha256": file_hash(p)}
            for p in [sdist, wheel]
        },
        "storage_before_final_seal": use,
        "phase_artifact_bytes_before_final_seal": phase_bytes(),
        "phase_evidence_bytes": evidence,
        "final_test_state": "closed",
        "phase08_started": False,
        "commit_or_push_performed": False,
    }
    (e / "final_validation.json").open("xb").write(json_bytes(value))
    files = {
        "validation_v2.json": (e / "validation_v2.json").read_bytes(),
        "final_validation.json": json_bytes(value),
        "phase_tag_failure.json": (e / "phase_tag_failure.json").read_bytes(),
        "profile_gate_v2.json": (e / "profile_gate_v2.json").read_bytes(),
        "resource_reconciliation.json": (e / "profile_gate_reconciliation.json").read_bytes(),
        "test_log.txt": (r / "artifacts/phase07/tests-repair-final.log").read_bytes(),
        "source_index.json": (frozen / "source_index.json").read_bytes(),
        "sources.json": (e / "sources.json").read_bytes(),
        "handoff.md": (r / "docs/phase07.md").read_bytes(),
        "numerical_freeze_manifest.json": (
            r / "data/raw/phase07-population-v2-numerics/manifest.json"
        ).read_bytes(),
        "review_manifest.json": (review / "manifest.json").read_bytes(),
        "context.json": json_bytes(context),
    }
    accepted = create_bundle(
        r,
        "phase07-acceptance-v2",
        files,
        {
            "kind": "phase07_acceptance",
            "status": "passed",
            "phase": "07",
            "test_state": "closed",
            "phase08_started": False,
            "runtime": context,
            "population_manifest_sha256": v["run_manifest_sha256"],
            "parent_run_manifest_sha256": v["metadata_repair_parent_manifest_sha256"],
        },
    )
    verify_bundle(accepted)
    use = storage(r)
    evidence = sum(p.stat().st_size for p in e.rglob("*") if p.is_file())
    bound = phase_bytes() + evidence + 65536
    assert bound < 200_000_000 and max(use.values()) < 5_000_000_000
    post = {
        "status": "passed",
        "created_utc": utc_now(),
        "storage": use,
        "phase_artifact_bytes": phase_bytes(),
        "evidence_bytes_before_this_record": evidence,
        "all_phase_output_conservative_bound_bytes": bound,
        "acceptance_manifest_sha256": file_hash(accepted / "manifest.json"),
        "final_test_state": "closed",
        "phase08_started": False,
    }
    (e / "post_seal_storage.json").open("xb").write(json_bytes(post))
    print(
        json.dumps(
            {
                "status": "passed",
                "sdist_files": len(archived),
                "wheel_source_files": count,
                "historical_files": len(before["files"]),
                "phase_output_bound_bytes": bound,
                "storage": use,
                "acceptance": str(accepted),
                "final_test_state": "closed",
                "phase08_started": False,
            }
        )
    )


if __name__ == "__main__":
    main()
