"""Isolated exact-source replay of accepted cached results, never original catalog values."""

import argparse
import hashlib
import json
import os
import resource
import sys
import time
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--science-root", type=Path, required=True)
    p.add_argument("--archive-root", type=Path, required=True)
    p.add_argument("--receipt", type=Path, required=True)
    args = p.parse_args()
    science = args.science_root.resolve()
    archive = args.archive_root.resolve()
    receipt = args.receipt.resolve()
    receipt.parent.mkdir(parents=True, exist_ok=True)
    if receipt.exists():
        raise FileExistsError("Replay receipts are immutable")
    plan = json.loads((archive / "configs/phase10.json").read_text())
    assert (
        digest(archive / plan["source_run"] / "manifest.json") == plan["source_run_manifest_sha256"]
    )
    events = []

    def guard(event, arguments):
        if event == "socket.connect":
            raise RuntimeError("Network is forbidden in the offline release replay")
        if event != "open" or not isinstance(arguments[0], (str, bytes, os.PathLike)):
            return
        path = Path(os.fsdecode(arguments[0])).resolve()
        mode, flags = arguments[1:3]
        writing = (isinstance(mode, str) and any(s in mode for s in "wa+")) or (
            flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC)
        )
        if (
            writing
            and (
                path.is_relative_to(archive / "data") or path.is_relative_to(archive / "artifacts")
            )
            and not path.is_relative_to(receipt.parent)
        ):
            raise RuntimeError("Historical archive writes forbidden: " + str(path))

    sys.addaudithook(guard)
    sys.path.insert(0, str(science / "src"))
    import numpy as np
    import pyarrow.parquet as pq

    import redshiftlab
    from redshiftlab.evaluation.final_workflow import replay_final
    from redshiftlab.provenance import runtime_context

    assert Path(redshiftlab.__file__).resolve().is_relative_to(science / "src")
    ctx = runtime_context(science)
    assert ctx["source_tree_sha256"] == plan["science_source_sha256"]
    assert ctx["dependency_lock_sha256"] == digest(archive / "uv.lock")
    original_table = pq.read_table
    original_np_load = np.load

    def read_table(path, *a, **kw):
        columns = kw.get("columns")
        if columns != ["target_id"]:
            raise RuntimeError("Original catalog/role values forbidden during release replay")
        events.append({"kind": "identity_only_parquet", "path": str(path)})
        return original_table(path, *a, **kw)

    def load(path, *a, **kw):
        text = str(Path(path).resolve()) if isinstance(path, (str, Path)) else "file_handle"
        events.append({"kind": "sealed_npz_or_model_state", "path": text})
        return original_np_load(path, *a, **kw)

    pq.read_table = read_table
    np.load = load
    started = time.monotonic()
    try:
        result = replay_final(science / plan["source_run"], science)
        assert result["models_replayed"] == 57
        assert result["records_replayed"] == 72
        assert result["population_estimators_replayed"] == 93
        assert result["additional_test_value_reads"] == 0 and not result["training_performed"]
        elapsed = time.monotonic() - started
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        rss = rss if sys.platform == "darwin" else rss * 1024
        assert elapsed < plan["resources"]["max_replay_seconds"]
        assert rss < plan["resources"]["max_process_rss_bytes"]
        value = {
            "phase": "10",
            "status": "passed",
            "replay": result,
            "elapsed_seconds": elapsed,
            "process_peak_rss_bytes": rss,
            "python_executable": sys.executable,
            "science_import": str(Path(redshiftlab.__file__).resolve()),
            "source_context": ctx,
            "archive_source_manifest_sha256": plan["source_run_manifest_sha256"],
            "network_requests": 0,
            "original_catalog_value_reads": 0,
            "historical_archive_writes": 0,
            "scientific_fits": 0,
            "events": events,
            "scope": "automated isolated exact-source cached replay; no independent human review",
        }
    except BaseException as error:
        value = {"phase": "10", "status": "failed", "error": str(error), "events": events}
        receipt.open("x").write(json.dumps(value, indent=2) + "\n")
        raise
    receipt.open("x").write(json.dumps(value, indent=2) + "\n")
    print(
        json.dumps(
            {
                k: value[k]
                for k in [
                    "status",
                    "elapsed_seconds",
                    "process_peak_rss_bytes",
                    "replay",
                ]
            }
        )
    )


if __name__ == "__main__":
    main()
