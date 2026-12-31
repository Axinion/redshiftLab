"""Seal the local Phase09 presentation gate; never evaluate or fit scientific models."""

import argparse
import gzip
import json
import subprocess
import tarfile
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
from redshiftlab.reporting.export import sha, verify_export

ROOT = Path(__file__).resolve().parents[3]


def read(path):
    return json.loads(path.read_text())


def inventory(root, paths):
    return {
        str(p.relative_to(root)): {"bytes": p.stat().st_size, "sha256": sha(p)}
        for p in sorted(paths)
        if p.is_file()
    }


def new_json(path, value):
    path.open("xb").write(json_bytes(value))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser-run", required=True)
    parser.add_argument("--build-log", required=True)
    args = parser.parse_args()
    r = ROOT
    evidence = r / "research/evidence/phase09"
    a = r / "artifacts/phase09"
    c = read(r / "configs/phase09.json")
    assert c["phase"] == "09" and not c["allow_scientific_fitting"]
    public = r / c["public_directory"]
    verified = verify_export(public)
    assert verified["status"] == "verified" and verified["object_examples_exported"] == 0
    browser_path = a / args.browser_run / "results.json"
    browser = read(browser_path)
    assert browser["status"] == "passed"
    assert len(browser["pages"]) == 28 and len(browser["steps"]) == 8
    assert not browser["consoleErrors"] and not browser["externalRequests"]
    assert all(not p["overflow"] and not p["violations"] for p in browser["pages"])
    assert all(s["status"] == "passed" for s in browser["steps"])
    agreement = read(evidence / "data_validation.json")
    assert agreement["status"] == "passed" and agreement["copied_values_exact"]
    assert agreement["public_manifest_sha256"] == sha(public / "manifest.json")
    assert agreement["deterministic_replay"]["byte_identical"]
    assert "148 passed" in (a / "python-tests.log").read_text()
    assert "pass 4" in (a / "domain-tests-final.log").read_text()
    assert (a / "ruff-final.log").read_text().strip() == "All checks passed!"
    assert "built in" in (a / args.build_log).read_text()
    assert read(a / "cli-dry-run.json")["status"] == "dry_run"
    assert read(a / "cli-report.json")["catalog_value_reads"] == 0
    assert read(a / "cli-reproduce.json")["status"] == "verified"

    before = read(evidence / "preservation_before.json")
    changed = [
        name
        for name, entry in before["files"].items()
        if not (r / name).is_file()
        or (r / name).stat().st_size != entry["bytes"]
        or sha(r / name) != entry["sha256"]
    ]
    assert changed == ["src/redshiftlab/cli.py"], changed
    assert (
        sha(r / "RedshiftLab_Master_Project_Plan.md")
        == before["files"]["RedshiftLab_Master_Project_Plan.md"]["sha256"]
    )
    assert sha(r / "uv.lock") == before["files"]["uv.lock"]["sha256"]
    assert len(list((r / "web/dist/research").iterdir())) == 1
    for p in public.rglob("*"):
        if p.is_file():
            copy = r / "web/dist/research/phase09-v2" / p.relative_to(public)
            assert sha(p) == sha(copy), p
    diff = subprocess.run(
        ["git", "diff", "--check"], cwd=r, capture_output=True, text=True, check=False
    )
    assert diff.returncode == 0, diff.stdout + diff.stderr

    build = inventory(r, (r / "web/dist").rglob("*"))
    html = (r / "web/dist/index.html").read_text()
    js = list((r / "web/dist/assets").glob("*.js"))
    entry = next(p for p in js if p.name in html)
    initial_js = [entry] + [p for p in js if p.name.startswith(("Overview-", "charts-"))]
    initial_gzip = sum(len(gzip.compress(p.read_bytes(), mtime=0)) for p in initial_js)
    assert initial_gzip < 100_000
    assert browser["initialJsonBytes"] == agreement["initial_data_bytes"] < 500_000
    sources = set((r / "src").rglob("*.py")) | set((r / "tests").rglob("*.py"))
    for p in (r / "web").rglob("*"):
        rel = p.relative_to(r / "web")
        if rel.parts[0] in {"node_modules", "dist"} or rel.parts[:2] == ("public", "research"):
            continue
        if p.is_file():
            sources.add(p)
    sources.update(
        r / n
        for n in [
            "RedshiftLab_Master_Project_Plan.md",
            "pyproject.toml",
            "uv.lock",
            ".gitignore",
            "AGENTS.md",
            "README.md",
            "configs/phase09.json",
            "experiments/phase09_explorer.json",
            "docs/phase09.md",
            "docs/architecture.md",
            "research/protocol.md",
            "research/phase09_protocol.md",
            "research/phase_tracker.md",
            "research/decisions.md",
            "research/limitations.md",
            "research/ai_log.md",
            "research/evidence/phase09/validate.py",
            "research/evidence/phase09/seal.py",
        ]
    )
    index = {
        "phase": "09",
        "kind": "phase09_source_snapshot",
        "runtime": runtime_context(r),
        "original_science_source_sha256": (
            "5e5c28ae4fba13b1c6cf92c1b48474b96ba4aed2650f60a000178c2870cfed1f"
        ),
        "files": inventory(r, sources),
        "not_a_git_commit_or_independent_reproduction": True,
    }
    new_json(evidence / "source_index.json", index)
    new_json(evidence / "build_inventory.json", {"phase": "09", "files": build})
    new_json(evidence / "browser_validation.json", browser)
    source_archive = a / "source-v1.tar.gz"
    with tarfile.open(source_archive, "x:gz") as handle:
        for p in sorted(sources):
            handle.add(p, arcname=str(p.relative_to(r)), recursive=False)
    build_archive = a / "static-build-v1.zip"
    with zipfile.ZipFile(build_archive, "x", compression=zipfile.ZIP_DEFLATED) as handle:
        for name in sorted(build):
            handle.write(r / name, str(Path(name).relative_to("web/dist")))
    with zipfile.ZipFile(build_archive) as handle:
        for name in handle.namelist():
            assert handle.read(name) == (r / "web/dist" / name).read_bytes()
    with tarfile.open(source_archive) as handle:
        for member in handle.getmembers():
            assert handle.extractfile(member).read() == (r / member.name).read_bytes()

    checks = {
        "phase": "09",
        "kind": "phase09_acceptance_checks",
        "status": "passed",
        "utc": utc_now(),
        "runtime": runtime_context(r),
        "public_manifest_sha256": sha(public / "manifest.json"),
        "source_index_sha256": sha(evidence / "source_index.json"),
        "build_inventory_sha256": sha(evidence / "build_inventory.json"),
        "archives": inventory(r, [source_archive, build_archive]),
        "python_tests_passed": 148,
        "python_existing_deprecation_warnings": 21,
        "frontend_domain_tests_passed": 4,
        "browser_page_audits_passed": 28,
        "browser_interaction_checks_passed": 8,
        "browser_run": str(browser_path.relative_to(r)),
        "browser_console_errors": 0,
        "external_runtime_requests": 0,
        "typescript_production_build": "passed",
        "build_log": args.build_log,
        "export_files": verified["files"],
        "export_bytes": agreement["export_bytes"],
        "initial_data_bytes": agreement["initial_data_bytes"],
        "initial_javascript_gzip_equivalent_bytes": initial_gzip,
        "build_bytes": sum(v["bytes"] for v in build.values()),
        "source_agreement": agreement["source_agreement"],
        "deterministic_replay_byte_identical": True,
        "historical_files_checked": len(before["files"]),
        "historical_data_artifact_mismatches": [],
        "historical_source_changes": changed,
        "master_unchanged": True,
        "python_lock_unchanged": True,
        "original_download_master_available": agreement["original_download_master_available"],
        "catalog_value_reads": 0,
        "scientific_fits": 0,
        "object_examples_exported": 0,
        "final_holdout_state": "already exposed; no new catalog access or scientific tuning",
        "deferred_fits": ["severe", "support_gap", "natural_south_to_north"],
        "phase10_started": False,
        "deployment_performed": False,
        "commit_or_push_performed": False,
        "accessibility_scope": (
            "local Chromium automation and visual/keyboard review, no certification"
        ),
    }
    contents = {"checks.json": json_bytes(checks)}
    for name, path in {
        "protocol.md": r / "research/phase09_protocol.md",
        "config.json": r / "configs/phase09.json",
        "handoff.md": r / "docs/phase09.md",
        "data_validation.json": evidence / "data_validation.json",
        "browser_validation.json": evidence / "browser_validation.json",
        "source_index.json": evidence / "source_index.json",
        "build_inventory.json": evidence / "build_inventory.json",
        "sources.json": evidence / "sources.json",
        "development_history.json": evidence / "development_history.json",
        "python_tests.log": a / "python-tests.log",
        "domain_tests.log": a / "domain-tests-final.log",
        "export_manifest.json": public / "manifest.json",
    }.items():
        contents[name] = path.read_bytes()
    assert len(contents) <= 16 and max(map(len, contents.values())) <= 2_097_152
    bundle = create_bundle(
        r,
        "phase09-acceptance-v1",
        contents,
        {
            "phase": "09",
            "kind": "phase09_acceptance",
            "status": "passed",
            "scope": "local static aggregate explorer only",
            "runtime": runtime_context(r),
            "phase10_started": False,
            "deployment_performed": False,
            "catalog_value_reads": 0,
            "scientific_fits": 0,
        },
    )
    manifest = verify_bundle(bundle)
    assert manifest["phase"] == "09" and manifest["kind"] == "phase09_acceptance"
    use = storage(r)
    phase_bytes = sum(p.stat().st_size for p in a.rglob("*") if p.is_file())
    assert max(use.values()) < c["resources"]["max_working_bytes"]
    assert phase_bytes < c["resources"]["max_new_artifact_bytes"]
    assert (
        max(
            agreement["runtime"]["process_peak_rss_bytes"],
            runtime_context(r)["process_peak_rss_bytes"],
        )
        < c["resources"]["max_process_rss_bytes"]
    )
    final = {
        **checks,
        "acceptance": str(bundle.relative_to(r)),
        "acceptance_manifest_sha256": sha(bundle / "manifest.json"),
        "acceptance_phase_verified": True,
        "storage_after_seal": use,
        "phase_artifact_bytes_after_archives": phase_bytes,
        "all_resource_caps_passed": True,
        "stop_at_phase09_gate": True,
    }
    new_json(evidence / "final_validation.json", final)
    print(
        json.dumps(
            {
                k: final[k]
                for k in [
                    "status",
                    "acceptance",
                    "acceptance_manifest_sha256",
                    "build_bytes",
                    "initial_javascript_gzip_equivalent_bytes",
                    "storage_after_seal",
                    "phase_artifact_bytes_after_archives",
                    "stop_at_phase09_gate",
                ]
            }
        )
    )


if __name__ == "__main__":
    main()
