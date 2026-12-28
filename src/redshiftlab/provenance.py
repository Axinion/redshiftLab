"""Local immutable probe bundles with a final manifest as completion marker."""

import hashlib
import json
import os
import platform
import re
import resource
import shutil
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from redshiftlab.errors import RedshiftLabError


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def runtime_context(root: Path) -> dict:
    def git(*args):
        result = subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True, text=True, check=False
        )
        return result.stdout.strip() if result.returncode == 0 else None

    def file_hash(name):
        path = root / name
        return digest(path.read_bytes()) if path.is_file() else None

    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    dirty = git("status", "--porcelain", "--", ".")
    source_files = sorted((root / "src").rglob("*.py")) if (root / "src").is_dir() else []
    source_digest = (
        digest(json_bytes({str(p.relative_to(root)): digest(p.read_bytes()) for p in source_files}))
        if source_files
        else None
    )
    return {
        "python": platform.python_version(),
        "machine": platform.machine(),
        "platform": platform.platform(),
        "backend": "cpu",
        "process_peak_rss_bytes": rss if platform.system() == "Darwin" else rss * 1024,
        "code_commit": git("rev-parse", "--verify", "HEAD"),
        "code_dirty": bool(dirty) if dirty is not None else None,
        "source_tree_sha256": source_digest,
        "pyproject_sha256": file_hash("pyproject.toml"),
        "dependency_lock_sha256": file_hash("uv.lock"),
        "master_sha256": file_hash("RedshiftLab_Master_Project_Plan.md"),
    }


def _atomic_new_file(path: Path, payload: bytes) -> None:
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
            temp = Path(handle.name)
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temp, path)  # Atomic publication that refuses existing destinations.
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def create_bundle(root: Path, run_id: str, files: dict[str, bytes], metadata: dict) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", run_id):
        raise RedshiftLabError("run_id must be 1–64 letters/digits/underscore/hyphen")
    for name in files:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or name == "manifest.json":
            raise RedshiftLabError("Invalid bundle file name")
    parent = root / "data" / "raw"
    parent.mkdir(parents=True, exist_ok=True)
    destination = parent / run_id
    try:
        destination.mkdir()
    except FileExistsError as exc:
        raise RedshiftLabError(f"Run already exists; raw bundles are immutable: {run_id}") from exc
    try:
        manifest = {
            **metadata,
            "manifest_version": 1,
            "run_id": run_id,
            "created_utc": utc_now(),
            "files": {
                name: {"sha256": digest(body), "bytes": len(body)} for name, body in files.items()
            },
        }
        for name, body in files.items():
            _atomic_new_file(destination / name, body)
        _atomic_new_file(destination / "manifest.json", json_bytes(manifest))
    except BaseException:
        shutil.rmtree(destination)
        raise
    return destination


def read_bounded(path: Path, cap: int) -> bytes:
    with path.open("rb") as handle:
        body = handle.read(cap + 1)
    if len(body) > cap:
        raise RedshiftLabError(f"Input exceeds {cap} byte cap: {path.name}")
    return body


def verify_bundle(path: Path) -> dict:
    try:
        manifest = json.loads(read_bounded(path / "manifest.json", 65_536))
        if manifest.get("manifest_version") != 1 or not isinstance(manifest.get("files"), dict):
            raise RedshiftLabError("Unsupported or incomplete bundle manifest")
        if len(manifest["files"]) > 16:
            raise RedshiftLabError("Unexpected bundle inventory")
        for name, entry in manifest["files"].items():
            if not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
                raise RedshiftLabError("Invalid manifest file path")
            file_path = path / name
            if file_path.resolve().parent != path.resolve():
                raise RedshiftLabError("Bundle file escapes its directory")
            body = read_bounded(file_path, 2_097_152)
            if len(body) != entry["bytes"] or digest(body) != entry["sha256"]:
                raise RedshiftLabError(f"Artifact integrity mismatch: {name}")
    except (KeyError, TypeError, ValueError) as exc:
        raise RedshiftLabError("Malformed bundle manifest") from exc
    return manifest
