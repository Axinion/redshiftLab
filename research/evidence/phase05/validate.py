"""Offline Phase05 acceptance: numerical replay, frozen roles and preservation."""

import json
from pathlib import Path

import numpy as np

from redshiftlab.models.experiment import reproduce_baselines, storage
from redshiftlab.models.probabilistic import reproduce_probabilistic
from redshiftlab.provenance import json_bytes, runtime_context, utc_now, verify_bundle
from redshiftlab.splits.bundle import file_hash

ROOT = Path(__file__).resolve().parents[3]


def main():
    root = ROOT
    folder = root / "research/evidence/phase05"
    before = json.loads((folder / "preservation_before.json").read_text())
    changed = []
    for name, entry in before["files"].items():
        p = root / name
        if not p.is_file() or p.stat().st_size != entry["bytes"] or file_hash(p) != entry["sha256"]:
            changed.append(name)
    assert not changed, changed
    assert (root / "RedshiftLab_Master_Project_Plan.md").read_bytes() == Path(
        "/Users/mihirpandya/Downloads/RedshiftLab_Master_Project_Plan.md"
    ).read_bytes()
    original_freeze = root / "data/raw/phase05-prospective-freeze"
    verify_bundle(original_freeze)
    assert (original_freeze / "plan.json").read_bytes() == (
        root / "configs/phase05.json"
    ).read_bytes()
    frozen = root / "data/raw/phase05-diagnostic-repair-freeze"
    verify_bundle(frozen)
    assert (frozen / "density_plan.json").read_bytes() == (
        root / "configs/phase05_v2.json"
    ).read_bytes()
    assert (frozen / "repair_plan.json").read_bytes() == (
        root / "configs/phase05_diagnostic_repair.json"
    ).read_bytes()
    source = {str(p.relative_to(root)): file_hash(p) for p in sorted((root / "src").rglob("*.py"))}
    assert source == json.loads((frozen / "source_index.json").read_text())
    run = root / "artifacts/phase05-density-v2"
    replay = reproduce_probabilistic(run, root)
    assert replay["selected_models"] == 6 and not replay["profile_only"]
    baseline = reproduce_baselines(root / "artifacts/phase04-baselines-v1", root)
    assert baseline["selected_models"] == 24 and baseline["exact_source_snapshot"] is False
    candidates = json.loads((run / "candidates.json").read_text())
    selected = json.loads((run / "selected.json").read_text())
    assert len(candidates) == 12 and len(selected) == 6
    counts = {17: 20086, 43: 19967, 101: 19993}
    largest_error = 0.0
    selection = []
    for r in candidates:
        assert (
            r["train_rows"] == counts[r["seed"]]
            and r["validation_rows"] == 9017
            and r["validation_blocks"] == 8
        )
        assert r["fit_seconds"] < 1800 and 1 <= r["epochs_completed"] <= 80
        path = run / r["model_path"]
        meta = json.loads((path / "model.json").read_text())
        assert meta["fit_ids_sha256"] == r["fit_ids_sha256"]
        assert (
            meta["best_epoch"]
            == min(meta["history"], key=lambda e: e["validation_native_nll"])["epoch"]
        )
        assert meta["best_validation_native_nll"] == r["metrics"]["native_continuous_nll"]["mean"]
        with (
            np.load(path / "state.npz", allow_pickle=False) as final,
            np.load(
                path.parent / f"checkpoint-{meta['best_epoch']:03d}.npz", allow_pickle=False
            ) as checkpoint,
        ):
            for key in final.files:
                np.testing.assert_array_equal(final[key], checkpoint[key])
        m = r["metrics"]
        largest_error = max(largest_error, m["max_mass_sum_error"])
        assert m["component_scale_range"][0] >= 0.005 and m["component_scale_range"][1] <= 0.5
        assert m["component_normalizer_range"][0] > 0.49
        assert (
            sum(m["pit_continuous_grid_counts"]) == 9017
            and sum(m["pit_randomized_discrete_counts"]) == 9017
        )
    for r in selected:
        cell = run / f"{r['feature_set']}_{r['seed']}"
        with np.load(cell / "P1_validation.npz", allow_pickle=False) as p:
            assert p["masses"].shape == (9017, 150)
            assert np.all(p["masses"] >= 0) and np.max(np.abs(p["masses"].sum(axis=1) - 1)) < 1e-12
            assert np.all(np.diff(p["quantiles"], axis=1) >= 0) and np.all(
                np.diff(p["native_quantiles"], axis=1) >= 0
            )
            assert np.all((p["quantiles"] >= 0.001) & (p["quantiles"] <= 1.5))
            assert np.all((p["pit_native_continuous"] >= 0) & (p["pit_native_continuous"] <= 1))
        groups = json.loads((cell / "group_diagnostics.json").read_text())
        for prefix in ("magnitude_group:", "missing_wise:", "photsys:"):
            assert sum(g["rows"] for g in groups if g["group"].startswith(prefix)) == 9017
        empty = [g for g in groups if g["rows"] == 0]
        assert all(g["status"] == "empty" for g in empty)
        resolution = json.loads((cell / "resolution.json").read_text())
        assert len(resolution) == 4
        selection.append(
            {
                "feature_set": r["feature_set"],
                "seed": r["seed"],
                "components": r["components"],
                "best_epoch": r["best_epoch"],
                "epochs_completed": r["epochs_completed"],
                "mean_crps": r["metrics"]["mean_crps"],
                "common_nll": r["metrics"]["common_density_nll"],
                "resolution": [
                    {
                        k: q[k]
                        for k in ("method", "bins", "mean_absolute_quantile_difference_from150")
                    }
                    for q in resolution
                ],
            }
        )
    for seed in counts:
        assert len({r["fit_ids_sha256"] for r in candidates if r["seed"] == seed}) == 1
    reads = json.loads((run / "access_audit.json").read_text())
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
    manifest = json.loads((run / "manifest.json").read_text())
    assert manifest["training_performed"] is False and manifest["diagnostic_repair"] is True
    assert manifest["cumulative_campaign_seconds"] < 7200
    assert manifest["cumulative_phase_artifact_bytes"] < 250_000_000
    use = storage(root)
    assert (
        manifest["elapsed_seconds"] < 7200
        and manifest["runtime"]["process_peak_rss_bytes"] < 4_000_000_000
    )
    assert (
        manifest["resources"]["run_artifact_bytes"] < 250_000_000
        and max(use.values()) < 5_000_000_000
    )
    assert manifest["network_requests"] == 0
    value = {
        "status": "passed",
        "created_utc": utc_now(),
        "phase": "05",
        "historical_files_checked": len(before["files"]),
        "historical_mismatches": changed,
        "master_unchanged": True,
        "lock_unchanged": True,
        "source_matches_prospective_freeze": True,
        "run_manifest_sha256": file_hash(run / "manifest.json"),
        "benchmark_manifest_sha256": file_hash(benchmark / "manifest.json"),
        "replay": replay,
        "baseline_compatibility_replay": baseline,
        "candidate_count": 12,
        "selected_count": 6,
        "original_fit_manifest_sha256": manifest["parent_density_manifest_sha256"],
        "diagnostic_repair_no_refit": True,
        "maximum_mass_sum_error": largest_error,
        "selected_summary": selection,
        "storage": use,
        "runtime": runtime_context(root),
        "final_test_state": "closed",
        "phase06_started": False,
        "scope": "Validation development only; no scientific hypothesis confirmation",
    }
    dest = folder / "validation.json"
    if dest.exists():
        assert json.loads(dest.read_text())["run_manifest_sha256"] == value["run_manifest_sha256"]
        print(
            json.dumps(
                {"status": "verified", "scope": "Acceptance rerun; original evidence preserved"}
            )
        )
    else:
        dest.open("xb").write(json_bytes(value))
        print(json.dumps({"status": "passed", "models": 6, "final_test_state": "closed"}))


if __name__ == "__main__":
    main()
