"""Offline Phase04 acceptance evidence; no final-test outcome access."""

import json
from pathlib import Path

import numpy as np

from redshiftlab.models.experiment import reproduce_baselines, storage
from redshiftlab.provenance import json_bytes, runtime_context, utc_now, verify_bundle
from redshiftlab.splits.bundle import file_hash

ROOT = Path(__file__).resolve().parents[3]


def main():
    root = ROOT
    folder = root / "research/evidence/phase04"
    before = json.loads((folder / "preservation_before.json").read_text())
    mismatches = []
    for name, entry in before["files"].items():
        p = root / name
        if not p.is_file() or p.stat().st_size != entry["bytes"] or file_hash(p) != entry["sha256"]:
            mismatches.append(name)
    assert not mismatches, mismatches
    assert (root / "RedshiftLab_Master_Project_Plan.md").read_bytes() == Path(
        "/Users/mihirpandya/Downloads/RedshiftLab_Master_Project_Plan.md"
    ).read_bytes()
    frozen = root / "data/raw/phase04-prospective-freeze"
    verify_bundle(frozen)
    assert (frozen / "plan.json").read_bytes() == (root / "configs/phase04.json").read_bytes()
    source_index = {
        str(p.relative_to(root)): file_hash(p) for p in sorted((root / "src").rglob("*.py"))
    }
    assert source_index == json.loads((frozen / "source-index.json").read_text())
    output = root / "artifacts/phase04-baselines-v1"
    replay = reproduce_baselines(output, root)
    assert not replay["profile_only"] and replay["selected_models"] == 24
    candidates = json.loads((output / "candidates.json").read_text())
    selected = json.loads((output / "selected.json").read_text())
    assert len(candidates) == 42 and len(selected) == 24
    counts = {17: 20086, 43: 19967, 101: 19993}
    for record in selected:
        peers = [
            r
            for r in candidates
            if all(r[k] == record[k] for k in ("feature_set", "seed", "method"))
        ]
        assert len(peers) == (1 if record["method"] == "B0" else 2)
        choice = min(peers, key=lambda r: r["validation_loss"])
        assert {k: v for k, v in record.items() if k != "model_path"} == choice
        assert record["validation_rows"] == 9017 and record["validation_blocks"] == 8
        assert record["train_rows"] == counts[record["seed"]]
        assert record["fit_seconds"] < 1800
        meta = json.loads((output / record["model_path"] / "model.json").read_text())
        assert meta["fit_ids_sha256"] == record["fit_ids_sha256"]
        assert meta["settings"] == record["settings"]
        if record["method"] in {"B2", "B3"}:
            assert meta["portable_training_prediction_max_abs_error"] <= 1e-12
        peers = [
            r
            for r in selected
            if r["feature_set"] == record["feature_set"] and r["seed"] == record["seed"]
        ]
        assert len(set(r["fit_ids_sha256"] for r in peers)) == 1
    # Paired F0/F1 source samples must be exact matches for every seed.
    for seed in counts:
        hashes = {r["fit_ids_sha256"] for r in selected if r["seed"] == seed}
        assert len(hashes) == 1
    reads = json.loads((output / "access_audit.json").read_text())
    closed = [
        r
        for r in reads
        if any(s in r["file"] for s in ("labels_test", "labels_calibration", "labels_adaptation"))
    ]
    assert closed and all(r["columns"] == ["target_id"] for r in closed)
    assert all(
        r["columns"] == ["target_id"] for r in reads if r["file"] == "covariates/test.parquet"
    )
    benchmark = root / "data/benchmarks/phase03-benchmark-v1"
    for role in ("train", "validation", "calibration", "test", "adaptation"):
        assert (benchmark / f"private/labels_{role}.parquet").stat().st_mode & 0o777 == 0o600
    manifest = json.loads((output / "manifest.json").read_text())
    assert manifest["elapsed_seconds"] < 7200
    assert manifest["runtime"]["process_peak_rss_bytes"] < 4_000_000_000
    assert manifest["network_requests"] == 0
    use = storage(root)
    assert max(use.values()) < 5_000_000_000
    records = []
    for feature in ("F1", "F0"):
        for method in ("B0", "B1", "B2", "B3"):
            rows = [r for r in selected if r["feature_set"] == feature and r["method"] == method]
            records.append(
                {
                    "feature_set": feature,
                    "method": method,
                    "normalized_rmse_per_seed": [r["metrics"]["normalized_rmse"] for r in rows],
                    "mean_normalized_rmse": float(
                        np.mean([r["metrics"]["normalized_rmse"] for r in rows])
                    ),
                    "nmad_per_seed": [r["metrics"]["nmad"] for r in rows],
                    "chosen_settings": [r["settings"] for r in rows],
                }
            )
    result = {
        "status": "passed",
        "created_utc": utc_now(),
        "phase": "04",
        "historical_files_checked": len(before["files"]),
        "historical_mismatches": mismatches,
        "master_unchanged": True,
        "source_equals_prospective_freeze": True,
        "benchmark_manifest_sha256": file_hash(benchmark / "manifest.json"),
        "run_manifest_sha256": file_hash(output / "manifest.json"),
        "replay": replay,
        "candidate_records": 42,
        "selected_models": 24,
        "validation_rows": 9017,
        "validation_blocks": 8,
        "validation_summary": records,
        "closed_label_read_scope": "target_id only for integrity; no redshift values",
        "calibration_adaptation_test_labels": "closed",
        "test_covariates": "closed except alignment IDs",
        "storage": use,
        "runtime": runtime_context(root),
        "phase05_started": False,
        "scientific_limit": "Development only; no confirmed hypothesis or final-test result",
    }
    destination = folder / "validation.json"
    if destination.exists():
        assert (
            json.loads(destination.read_text())["run_manifest_sha256"]
            == result["run_manifest_sha256"]
        )
        print(
            json.dumps(
                {
                    "status": "verified",
                    "scope": "Deterministic acceptance rerun; prior evidence preserved",
                }
            )
        )
    else:
        destination.open("xb").write(json_bytes(result))
        print(json.dumps({"status": "passed", "selected_models": 24, "final_test_state": "closed"}))


if __name__ == "__main__":
    main()
