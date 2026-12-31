"""Prepare an explicit source-only local release candidate, with no publication action."""

import argparse
import hashlib
import json
import shutil
import subprocess
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROOT_FILES = {
    "pyproject.toml",
    "uv.lock",
    "README.md",
    "AGENTS.md",
    ".gitignore",
    ".gitattributes",
    "LICENSE",
    "CITATION.cff",
    "CHANGELOG.md",
    "THIRD_PARTY_NOTICES.md",
    "RedshiftLab_Master_Project_Plan.md",
}
SOURCE_DIRS = {"src", "tests", "configs", "experiments", "docs", "scripts", "release", "paper"}
EVIDENCE = {
    "research/evidence/phase08/validation.json",
    "research/evidence/phase08/final_validation.json",
    "research/evidence/phase09/final_validation.json",
    "research/evidence/phase09/sources.json",
    "research/evidence/phase10/sources.json",
    "research/evidence/phase10/reproduction.json",
    "research/evidence/phase10/manuscript_validation.json",
    "research/evidence/phase10/development_history.json",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def eligible(name):
    p = Path(name)
    if not p.parts or p.is_absolute() or ".." in p.parts:
        return False
    if any(k in p.parts for k in [".git", ".cache", ".venv", "node_modules", "__pycache__"]):
        return False
    if p.suffix in {".pyc", ".pem", ".key", ".npz", ".parquet", ".whl", ".zip", ".gz"}:
        return False
    if p.name.startswith(".env") or p.name == "preservation_before.json":
        return False
    if name in ROOT_FILES or name in EVIDENCE:
        return True
    if p.parts[0] == "research":
        return len(p.parts) == 2 and p.suffix == ".md"
    if p.parts[0] == "web":
        if len(p.parts) < 2:
            return False
        return (
            p.parts[1] in {"src", "tests"}
            or str(p) == "web/public/mark.svg"
            or (len(p.parts) == 2 and p.suffix in {".json", ".ts", ".html", ".md"})
        )
    return p.parts[0] in SOURCE_DIRS and p.suffix in {
        ".py",
        ".md",
        ".json",
        ".yaml",
        ".yml",
        ".csv",
        ".png",
        ".svg",
        ".bib",
        ".toml",
        ".txt",
    }


def source_files(root):
    output = []
    for base in [*SOURCE_DIRS, "research", "web"]:
        if not (root / base).is_dir():
            continue
        for path in (root / base).rglob("*"):
            if path.is_file() and eligible(str(path.relative_to(root))):
                if path.is_symlink():
                    raise ValueError("Source files must not link outside the reviewed tree")
                output.append(path)
    for name in ROOT_FILES:
        if (root / name).is_file():
            output.append(root / name)
    return sorted(set(output))


def inventory(root, paths):
    return {str(p.relative_to(root)): {"sha256": sha(p), "bytes": p.stat().st_size} for p in paths}


def validate_citation(root):
    import tomllib

    import yaml

    c = yaml.safe_load((root / "CITATION.cff").read_text())
    p = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    assert c["cff-version"] == "1.2.0"
    assert c["license"] == p["license"] == "MIT"
    assert c["version"] == p["version"] == "0.1.0"
    assert c["authors"] == [{"family-names": "Pandya", "given-names": "Mihir"}]
    assert p["authors"] == [{"name": "Mihir Pandya"}]
    assert not any(key in c for key in ["doi", "date-released", "preferred-citation"])
    assert "No archival DOI" in c["message"]
    assert "MIT License" in (root / "LICENSE").read_text()
    return {
        "status": "passed",
        "cff_version": "1.2.0",
        "code_license": "MIT",
        "software_version": "0.1.0",
        "author": "Mihir Pandya",
        "doi_assigned": False,
        "publication_date_invented": False,
    }


def build(root, output, build_python):
    root, output = Path(root).resolve(), Path(output).resolve()
    # Resolving the executable symlink would discard its virtual-environment context.
    build_python = Path(build_python).absolute()
    if not output.is_relative_to(root / "artifacts/phase10"):
        raise ValueError("Release candidates must stay under artifacts/phase10")
    citation = validate_citation(root)
    output.mkdir(parents=True, exist_ok=False)
    source = root / ".cache/phase10" / (output.name + "-source")
    source.mkdir(parents=True, exist_ok=False)
    paths = source_files(root)
    for path in paths:
        relative = path.relative_to(root)
        target = source / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    files = inventory(root, paths)
    (output / "source_inventory.json").write_text(
        json.dumps(
            {
                "phase": "10",
                "kind": "source_candidate",
                "files": files,
                "excluded": [
                    "survey catalogs",
                    "model states",
                    "individual data",
                    "environments",
                    "credentials",
                    "preservation inventories",
                    "generated explorer aggregates",
                ],
            },
            indent=2,
        )
        + "\n"
    )
    distribution = output / "dist"
    distribution.mkdir()
    with (output / "build.log").open("x") as log:
        subprocess.run(
            [str(build_python), "-m", "hatchling", "build", "-d", str(distribution)],
            cwd=source,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    wheel = next(distribution.glob("*.whl"))
    sdist = next(distribution.glob("*.tar.gz"))
    wheel_files = 0
    with zipfile.ZipFile(wheel) as handle:
        for name in handle.namelist():
            if name.endswith(".py"):
                expected = "src/" + name
                assert expected in files, name
                assert handle.read(name) == (root / expected).read_bytes(), name
                wheel_files += 1
            else:
                assert ".dist-info/" in name, name
        metadata = next(n for n in handle.namelist() if n.endswith(".dist-info/METADATA"))
        text = handle.read(metadata).decode()
        assert "License-Expression: MIT" in text
        assert "Mihir Pandya" in text
    sdist_files = 0
    with tarfile.open(sdist) as handle:
        for member in handle.getmembers():
            if not member.isfile():
                continue
            name = str(Path(member.name).relative_to("redshiftlab-0.1.0"))
            if name == "PKG-INFO":
                continue
            assert name in files, name
            assert handle.extractfile(member).read() == (root / name).read_bytes(), name
            sdist_files += 1
    assert wheel_files == len(list((root / "src").rglob("*.py")))
    assert sdist_files == len(files)
    result = {
        "phase": "10",
        "status": "passed",
        "scope": "local source-only candidate",
        "source_directory": str(source.relative_to(root)),
        "citation": citation,
        "source_files": len(files),
        "wheel_source_files": wheel_files,
        "sdist_files": sdist_files,
        "packages": inventory(root, [wheel, sdist]),
        "source_inventory_sha256": sha(output / "source_inventory.json"),
        "raw_catalog_or_model_files": 0,
        "publication_performed": False,
        "doi_reserved": False,
        "git_mutations": False,
    }
    (output / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--build-python", type=Path, required=True)
    args = parser.parse_args()
    build(args.root, args.output, args.build_python)
