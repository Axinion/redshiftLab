import json
import os
import subprocess
import sys
from pathlib import Path

from redshiftlab.cli import main

ROOT = Path(__file__).resolve().parents[2]


def invoke(*args, cwd=None):
    env = {**os.environ, "REDSHIFTLAB_OFFLINE": "1"}
    return subprocess.run(
        [sys.executable, "-m", "redshiftlab", *map(str, args)],
        cwd=cwd or ROOT,
        env=env,
        capture_output=True,
        text=True,
    )


def test_dry_run_has_no_files_or_network(tmp_path):
    result = invoke("schema", "--live", "--project-root", tmp_path)
    assert result.returncode == 0
    assert json.loads(result.stdout)["status"] == "dry_run"
    assert not (tmp_path / "data").exists()


def test_no_live_fetch_before_verified_schema(tmp_path):
    result = invoke("fetch", "--execute", "--run-id", "missing-schema", "--project-root", tmp_path)
    assert result.returncode == 2
    assert "verified live metadata" in json.loads(result.stderr)["message"]
    assert not list(tmp_path.rglob("response.csv"))


def test_manual_import_validate_reproduce_offline(tmp_path):
    result = invoke(
        "fetch",
        "--import-csv",
        ROOT / "tests/fixtures/synthetic_probe.csv",
        "--query-file",
        ROOT / "tests/fixtures/synthetic_origin.txt",
        "--source-url",
        "https://example.invalid/synthetic-fixture",
        "--retrieved-at",
        "2026-12-25T00:00:00Z",
        "--synthetic",
        "--execute",
        "--run-id",
        "synthetic-smoke",
        "--project-root",
        tmp_path,
    )
    assert result.returncode == 0, result.stderr
    output = json.loads(result.stdout)
    assert output["row_count"] == 2
    assert output["evidence_kind"] == "synthetic_fixture"
    bundle = Path(output["bundle"])
    manifest = json.loads((bundle / "manifest.json").read_text())
    assert manifest["source_verification"] == "synthetic_no_astronomical_findings"
    assert manifest["request"]["network_requests"] == 0
    assert b"9007199254740993" in (bundle / "response.csv").read_bytes()
    result = invoke("validate", "--input", bundle / "response.csv")
    assert result.returncode == 0
    assert json.loads(result.stdout)["rows_dropped"] == 0
    result = invoke("reproduce", "--bundle", bundle)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["status"] == "verified"


def test_large_profile_and_later_commands_refused():
    result = invoke("fetch", "--config", ROOT / "configs/pilot.yaml", "--dry-run")
    assert result.returncode == 2
    assert "no pilot/core fetch" in json.loads(result.stderr)["message"]
    result = invoke("train")
    assert result.returncode == 0
    assert json.loads(result.stdout)["status"] == "dry_run"
    result = invoke("calibrate")
    assert result.returncode == 0
    assert json.loads(result.stdout)["status"] == "dry_run"
    result = invoke("population")
    assert result.returncode == 0
    assert json.loads(result.stdout)["status"] == "dry_run"
    result = invoke("report")
    assert result.returncode == 2
    assert "requires Phase 08" in json.loads(result.stderr)["message"]
    result = invoke("evaluate", "--bundle", "unopened", "--role", "test")
    assert result.returncode == 2
    assert "closed until Phase08" in json.loads(result.stderr)["message"]


def test_manual_provenance_required():
    result = invoke("fetch", "--import-csv", ROOT / "tests/fixtures/synthetic_probe.csv")
    assert result.returncode == 2
    assert "--query-file" in json.loads(result.stderr)["message"]


def test_cli_error_is_structured(capsys):
    assert main(["schema", "--config", "no-such-config.yaml"]) == 2
    assert json.loads(capsys.readouterr().err)["status"] == "error"
