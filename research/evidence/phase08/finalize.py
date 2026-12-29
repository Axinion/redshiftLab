"""Seal package, handoff and scoped Phase08 acceptance without opening data values."""

import json
import os
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

from redshiftlab.calibration.workflow import seal
from redshiftlab.models.experiment import storage, write_json
from redshiftlab.models.probabilistic import verify_artifacts
from redshiftlab.provenance import create_bundle, runtime_context, utc_now, verify_bundle
from redshiftlab.splits.bundle import file_hash

ROOT = Path(__file__).resolve().parents[3]


def read(path):
    return json.loads(path.read_text())


def main():
    r = ROOT
    e = r / "research/evidence/phase08"
    v = read(e / "validation.json")
    assert v["status"] == "passed" and v["source_matches_prospective_freeze"]
    c = read(r / "configs/phase08.json")
    out = r / "artifacts" / c["campaign_id"]
    verify_artifacts(out)
    review = r / "artifacts/phase08-review-v1"
    seal(
        review,
        r,
        "phase08_final_review",
        {
            "phase": "08",
            "final_test_state": v["test_state"],
            "run_manifest_sha256": v["run_manifest_sha256"],
            "script_sha256": file_hash(e / "review.py"),
            "scope": (
                "prespecified cohort and frozen training-weight context plots; "
                "no new scientific choices"
            ),
            "new_test_value_reads": 0,
            "training_performed": False,
        },
    )
    verify_artifacts(review)
    pre = r / "data/raw" / (c["campaign_id"] + "-preflight")
    pm = verify_bundle(pre)
    ctx = runtime_context(r)
    assert (
        pm["source_tree_sha256"] == ctx["source_tree_sha256"] == v["runtime"]["source_tree_sha256"]
    )
    assert "138 passed" in (r / "artifacts/phase08/tests-preopening-v3.log").read_text()
    assert (r / "artifacts/phase08/lint-final.log").read_text().strip() == "All checks passed!"
    assert "already formatted" in (r / "artifacts/phase08/format-final.log").read_text()
    dist = r / "artifacts/phase08/dist-v2"
    wheel = dist / "redshiftlab-0.1.0-py3-none-any.whl"
    sdist = dist / "redshiftlab-0.1.0.tar.gz"
    archived = []
    with tarfile.open(sdist) as tar:
        for member in tar.getmembers():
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
            assert (r / rel).is_file() and tar.extractfile(member).read() == (
                r / rel
            ).read_bytes(), str(rel)
            archived.append(str(rel))
    assert all(str(p.relative_to(r)) in archived for p in (r / "src").rglob("*.py"))
    for name in [
        "docs/phase08.md",
        "research/phase08_protocol.md",
        "configs/phase08.json",
        "tests/science/test_final.py",
        "research/evidence/phase08/validate.py",
    ]:
        assert name in archived, name
    with zipfile.ZipFile(wheel) as z:
        sources = list((r / "src").rglob("*.py"))
        for p in sources:
            assert z.read(str(p.relative_to(r / "src"))) == p.read_bytes()
        assert not any(name.startswith(("data/", "artifacts/")) for name in z.namelist())
    with tempfile.TemporaryDirectory(prefix="redshiftlab-phase08-wheel-") as td:
        env = {**os.environ, "PYTHONPATH": str(wheel), "REDSHIFTLAB_OFFLINE": "1"}

        def call(args):
            return subprocess.run(
                [sys.executable, *args], cwd=td, env=env, capture_output=True, text=True, timeout=60
            )

        result = call(["-c", "import redshiftlab;print(redshiftlab.__file__)"])
        assert result.returncode == 0 and str(wheel) in result.stdout
        result = call(
            [
                "-m",
                "redshiftlab",
                "final-run",
                "--config",
                str(r / "configs/phase08.json"),
                "--dry-run",
            ]
        )
        assert result.returncode == 0 and read_json(result.stdout)["status"] == "dry_run"
        result = call(["-m", "redshiftlab", "export-web"])
        assert result.returncode == 2 and "requires Phase 09" in read_json(result.stderr)["message"]
        assert not list(Path(td).iterdir())
    before = read(e / "preservation_before.json")
    changed = []
    for name, entry in before["files"].items():
        p = r / name
        if not p.is_file() or p.stat().st_size != entry["bytes"] or file_hash(p) != entry["sha256"]:
            changed.append(name)
    assert not changed, changed
    used = storage(r)
    phase_bytes = sum(
        p.stat().st_size
        for top in ["artifacts", "data/raw"]
        for folder in (r / top).glob("phase08*")
        for p in folder.rglob("*")
        if p.is_file()
    )
    assert phase_bytes + 65536 < 600_000_000 and max(used.values()) < 5_000_000_000
    evidence = {
        "status": "passed",
        "phase": "08",
        "created_utc": utc_now(),
        "runtime": ctx,
        "offline_tests": 138,
        "source_matches_preopening_freeze": True,
        "historical_files_checked": len(before["files"]),
        "historical_mismatches": changed,
        "sdist_files_byte_matched": len(archived),
        "wheel_source_files_byte_matched": len(sources),
        "no_raw_data_or_artifacts_in_package": True,
        "clean_directory_wheel_smoke_passed": True,
        "phase09_export_refused": True,
        "scientific_replay": v["replay"],
        "run_manifest_sha256": v["run_manifest_sha256"],
        "prediction_freeze_before_labels": True,
        "test_state": v["test_state"],
        "retained_phase08_failures": [
            "data/raw/phase08-preopening-access-failure",
            "data/raw/phase08-preopening-resource-review",
            "data/raw/phase08-package-invocation-history",
        ],
        "gate_scope": v["scope"],
        "phase_artifact_bytes_before_acceptance": phase_bytes,
        "storage": used,
        "packages": {
            str(p.relative_to(r)): {"bytes": p.stat().st_size, "sha256": file_hash(p)}
            for p in [wheel, sdist]
        },
        "phase09_started": False,
        "commit_or_push_performed": False,
    }
    write_json(e / "final_validation.json", evidence)
    files = {
        "validation.json": (e / "validation.json").read_bytes(),
        "final_validation.json": (e / "final_validation.json").read_bytes(),
        "handoff.md": (r / "docs/phase08.md").read_bytes(),
        "protocol.md": (r / "research/phase08_protocol.md").read_bytes(),
        "test_log.txt": (r / "artifacts/phase08/tests-preopening-v3.log").read_bytes(),
        "opening_manifest.json": (
            r / "data/raw" / (c["campaign_id"] + "-opening") / "manifest.json"
        ).read_bytes(),
        "prediction_freeze_manifest.json": (
            r / "data/raw" / (c["campaign_id"] + "-prediction-freeze") / "manifest.json"
        ).read_bytes(),
        "run_manifest.json": (out / "manifest.json").read_bytes(),
        "preflight_manifest.json": (pre / "manifest.json").read_bytes(),
        "retained_failure_manifest.json": (
            r / "data/raw/phase08-preopening-access-failure/manifest.json"
        ).read_bytes(),
        "retained_resource_review_manifest.json": (
            r / "data/raw/phase08-preopening-resource-review/manifest.json"
        ).read_bytes(),
        "review_manifest.json": (review / "manifest.json").read_bytes(),
        "findings.json": (e / "findings.json").read_bytes(),
        "package_tooling_history_manifest.json": (
            r / "data/raw/phase08-package-invocation-history/manifest.json"
        ).read_bytes(),
    }
    accepted = create_bundle(
        r,
        "phase08-acceptance-v1",
        files,
        {
            "kind": "phase08_acceptance",
            "phase": "08",
            "status": "passed",
            "runtime": ctx,
            "gate_scope": v["scope"],
            "final_test_state": v["test_state"],
            "phase09_started": False,
            "run_manifest_sha256": v["run_manifest_sha256"],
        },
    )
    verify_bundle(accepted)
    write_json(
        e / "post_seal_storage.json",
        {
            "status": "passed",
            "utc": utc_now(),
            "storage": storage(r),
            "acceptance_manifest_sha256": file_hash(accepted / "manifest.json"),
            "phase09_started": False,
        },
    )
    print(
        json.dumps(
            {
                "status": "passed",
                "acceptance": str(accepted),
                "historical_files": len(before["files"]),
                "sdist_files": len(archived),
                "wheel_source_files": len(sources),
                "storage": storage(r),
            }
        )
    )


def read_json(value):
    return json.loads(value)


if __name__ == "__main__":
    main()
