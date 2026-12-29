"""Phase06 acceptance: immutable lineage, numerical replay, scoped labels and gate limits."""

import json
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from redshiftlab.calibration.reproduce import reproduce_calibration, reproduce_predictors
from redshiftlab.errors import PhaseBoundaryError
from redshiftlab.models.experiment import reproduce_baselines, storage
from redshiftlab.models.probabilistic import reproduce_probabilistic, verify_artifacts
from redshiftlab.provenance import json_bytes, runtime_context, utc_now, verify_bundle
from redshiftlab.splits.bundle import file_hash, load_labels

ROOT = Path(__file__).resolve().parents[3]


def read(p):
    return json.loads(p.read_text())


def main():
    root = ROOT
    folder = root / "research/evidence/phase06"
    before = read(folder / "preservation_before.json")
    changed = []
    for name, entry in before["files"].items():
        p = root / name
        if not p.is_file() or p.stat().st_size != entry["bytes"] or file_hash(p) != entry["sha256"]:
            changed.append(name)
    assert not changed, changed
    assert (root / "RedshiftLab_Master_Project_Plan.md").read_bytes() == Path(
        "/Users/mihirpandya/Downloads/RedshiftLab_Master_Project_Plan.md"
    ).read_bytes()
    prospective = root / "data/raw/phase06-prospective-freeze"
    verify_bundle(prospective)
    source = {str(p.relative_to(root)): file_hash(p) for p in sorted((root / "src").rglob("*.py"))}
    assert source == read(prospective / "source_index.json")
    assert (prospective / "plan.json").read_bytes() == (root / "configs/phase06.json").read_bytes()
    assert (prospective / "protocol.md").read_bytes() == (
        root / "research/phase06_protocol.md"
    ).read_bytes()
    c = read(root / "configs/phase06.json")
    a = root / "artifacts" / c["predictor_run_id"]
    b = root / "artifacts" / c["calibration_run_id"]
    am = verify_artifacts(a)
    bm = verify_artifacts(b)
    assert not am["profile_only"]
    assert am["calibration_labels"] == "closed"
    ar = reproduce_predictors(a, root)
    br = reproduce_calibration(b, root)
    assert ar["P1_states_replayed"] == 24 and ar["exact_source_snapshot"]
    assert br["calibrators_replayed"] == 15 and br["validation_records_replayed"] == 21
    assert br["exact_source_snapshot"]
    benchmark = root / c["benchmark"]
    ledger = pq.read_table(
        benchmark / "identities.parquet", columns=["target_id", "sky_group", "role"]
    ).to_pydict()
    role_counts = {}
    role_ids = {}
    role_groups = {}
    for role, n, g in [
        ("train", 32564, 29),
        ("validation", 9017, 8),
        ("calibration", 5719, 5),
        ("test", 9374, 8),
        ("adaptation", 3277, 3),
    ]:
        keep = np.asarray(ledger["role"]) == role
        role_ids[role] = set(np.asarray(ledger["target_id"], np.int64)[keep].tolist())
        role_groups[role] = set(np.asarray(ledger["sky_group"])[keep].tolist())
        assert len(role_ids[role]) == n and len(role_groups[role]) == g
        role_counts[role] = {"objects": n, "blocks": g}
        assert (benchmark / f"private/labels_{role}.parquet").stat().st_mode & 0o777 == 0o600
    for role in role_ids:
        for other in role_ids:
            if role != other:
                assert not role_ids[role] & role_ids[other]
                assert not role_groups[role] & role_groups[other]
    for role in ["calibration", "test", "adaptation"]:
        try:
            load_labels(benchmark, role)
        except PhaseBoundaryError:
            pass
        else:
            raise AssertionError("Default label loader was relaxed")
    counts = {17: 20086, 43: 19967, 101: 19993}
    cc = {17: 3511, 43: 3580, 101: 3558}
    maximum_mass_error = 0.0
    largest_ratio = 0.0
    candidate_summary = []
    for record in read(a / "candidates.json"):
        assert record["train_rows"] == counts[record["seed"]]
        assert record["validation_rows"] == 9017 and record["validation_blocks"] == 8
        assert record["fit_seconds"] < 1800 and 1 <= record["epochs_completed"] <= 80
        meta = read(a / record["model_path"] / "model.json")
        assert meta["weighting"]["weighted"] == (record["variant"] != "none")
        if record["variant"] != "none":
            assert (
                meta["weighting"]["global_normalization_mean"]
                == record["weight_diagnostics"]["global_normalization_mean"]
            )
        assert meta["schedule"] == {k: c["p1"][k] for k in meta["schedule"]}
        metrics = record["metrics"]
        assert (
            metrics["component_scale_range"][0] >= 0.005
            and metrics["component_scale_range"][1] <= 0.5
        )
        assert metrics["component_normalizer_range"][0] > 0.49
        assert sum(metrics["pit_continuous_grid_counts"]) == 9017
        assert sum(metrics["pit_randomized_discrete_counts"]) == 9017
        maximum_mass_error = max(maximum_mass_error, metrics["max_mass_sum_error"])
        assert metrics["max_mass_sum_error"] < 1e-12
        candidate_summary.append(
            {
                k: record[k]
                for k in [
                    "feature_set",
                    "seed",
                    "variant",
                    "train_rows",
                    "epochs_completed",
                    "best_epoch",
                    "fit_seconds",
                    "weight_diagnostics",
                ]
            }
        )
    for selected in read(a / "selected_weights.json"):
        cell = a / f"{selected['feature_set']}_{selected['seed']}"
        ratio = read(cell / "ratio/model.json")
        assert (
            ratio["source_prior"] == 0.5
            and ratio["target_prior"] == 0.5
            and ratio["prior_correction"] == 1
        )
        with np.load(cell / "ratio_outputs.npz", allow_pickle=False) as f:
            assert len(f["source_ids"]) == counts[selected["seed"]] and len(f["target_ids"]) == 3277
            assert set(f["source_ids"].tolist()) <= role_ids["train"]
            assert set(f["target_ids"].tolist()) == role_ids["adaptation"]
            assert np.all(np.isfinite(f["source_ratio"])) and np.all(f["source_ratio"] > 0)
            largest_ratio = max(largest_ratio, float(f["source_ratio"].max()))
        for fold in ratio["folds"]:
            assert (
                len({fold["holdout_fold"], fold["fit_fold"], fold["domain_calibration_fold"]}) == 3
            )
            assert fold["export_max_error"] <= 1e-12
    freeze = root / bm["predictor_freeze"]
    threshold = root / bm["threshold_freeze"]
    final = root / "data/raw" / (c["calibration_run_id"] + "-comparison")
    fm = verify_bundle(freeze)
    tm = verify_bundle(threshold)
    cm = verify_bundle(final)
    assert not fm["profile_only"] and tm["calibrator_count"] == 15
    assert cm["phase07_authorized"] is False and cm["final_test_state"] == "closed"
    calibration_summary = []
    for record in read(b / "calibration_fit_records.json"):
        state = read(b / record["calibrator_path"])
        assert state["fit_rows"] == cc[record["seed"]]
        assert state["fit_role"] == "calibration"
        assert state["impossible_rank"] == "unbounded; no support clipping"
        assert record["fit_ids_sha256"] == state["fit_ids_sha256"]
        if state["grouped"]:
            assert set(state["groups"]) == {"r_bright", "r_faint", "invalid_r"}
            assert sum(g["n"] for g in state["groups"].values()) == state["fit_rows"]
            assert all(
                (g["n"] >= 200) == (g["status"] == "fitted_group") for g in state["groups"].values()
            )
        calibration_summary.append(
            dict(**record, global_thresholds=state["global"], groups=state["groups"])
        )
    access_a = read(a / "access_audit.json")
    access_b = read(b / "access_audit.json")
    for event in access_a:
        if event.get("role") in ["calibration", "test", "adaptation"]:
            assert event["columns"] == ["target_id"]
    cal_values = [
        e for e in access_b if e.get("role") == "calibration" and e["columns"] != ["target_id"]
    ]
    val_values = [
        e for e in access_b if e.get("role") == "validation" and e["columns"] != ["target_id"]
    ]
    assert len(cal_values) == 1 and len(val_values) == 1
    evfreeze = next(e for e in access_b if e.get("event") == "predictor_freeze_verified")
    evthreshold = next(e for e in access_b if e.get("event") == "calibration_thresholds_frozen")
    assert fm["created_utc"] <= evfreeze["utc"] <= cal_values[0]["utc"] < tm["created_utc"]
    assert tm["created_utc"] <= evthreshold["utc"] <= val_values[0]["utc"]
    assert cal_values[0]["calibration_fit_scope"] and val_values[0]["assessment_scope"]
    for event in access_b:
        if event.get("role") in ["test", "adaptation", "train"]:
            assert event["columns"] == ["target_id"]
    # Replay prior stages with unchanged saved state/input pins under the newer code.
    density = reproduce_probabilistic(root / c["density_reference"], root)
    baseline = reproduce_baselines(root / c["baseline"], root)
    assert density["selected_models"] == 6 and baseline["selected_models"] == 24
    phase_dirs = [p for top in ["artifacts", "data/raw"] for p in (root / top).glob("phase06*")]
    newbytes = sum(p.stat().st_size for d in phase_dirs for p in d.rglob("*") if p.is_file())
    use = storage(root)
    assert newbytes < 300_000_000 and max(use.values()) < 5_000_000_000
    for m in [am, bm]:
        assert (
            m["elapsed_seconds"] < 7200 and m["runtime"]["process_peak_rss_bytes"] < 4_000_000_000
        )
        assert m["network_requests"] == 0 and m["final_test_state"] == "closed"
    result = {
        "status": "passed",
        "phase": "06",
        "created_utc": utc_now(),
        "historical_files_checked": len(before["files"]),
        "historical_mismatches": changed,
        "master_unchanged": True,
        "lock_unchanged": True,
        "source_matches_prospective_freeze": True,
        "predictor_manifest_sha256": file_hash(a / "manifest.json"),
        "calibration_manifest_sha256": file_hash(b / "manifest.json"),
        "comparison_freeze_manifest_sha256": file_hash(final / "manifest.json"),
        "predictor_replay": ar,
        "calibration_replay": br,
        "baseline_compatibility_replay": baseline,
        "density_compatibility_replay": density,
        "roles": role_counts,
        "P1_candidates": candidate_summary,
        "calibrators": calibration_summary,
        "max_probability_mass_sum_error": maximum_mass_error,
        "largest_raw_source_ratio": largest_ratio,
        "calibration_access": cal_values,
        "validation_assessment_access": val_values,
        "freeze_events": [evfreeze, evthreshold],
        "new_phase_artifact_bytes": newbytes,
        "storage": use,
        "runtime": runtime_context(root),
        "final_test_state": "closed",
        "phase07_started": False,
        "scope": (
            "Development acceptance; negative mitigation or shifted coverage are valid findings, "
            "not gate failures."
        ),
    }
    dest = folder / "validation.json"
    if dest.exists():
        assert (
            read(dest)["comparison_freeze_manifest_sha256"]
            == result["comparison_freeze_manifest_sha256"]
        )
        print(
            json.dumps(
                {"status": "verified", "scope": "Acceptance rerun, original evidence preserved"}
            )
        )
    else:
        dest.open("xb").write(json_bytes(result))
        print(
            json.dumps(
                {
                    "status": "passed",
                    "historical_files": len(before["files"]),
                    "P1_states_replayed": 24,
                    "calibrators_replayed": 15,
                    "test_state": "closed",
                }
            )
        )


if __name__ == "__main__":
    main()
