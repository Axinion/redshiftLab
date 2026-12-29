"""Phase07 acceptance: fixed comparisons, validation replay, physical bounds and preservation."""

import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from redshiftlab.cosmology.workflow import reproduce_population
from redshiftlab.models.experiment import storage
from redshiftlab.models.probabilistic import verify_artifacts
from redshiftlab.provenance import json_bytes, runtime_context, utc_now, verify_bundle
from redshiftlab.splits.bundle import file_hash

ROOT = Path(__file__).resolve().parents[3]


def read(path):
    return json.loads(path.read_text())


def main():
    r = ROOT
    folder = r / "research/evidence/phase07"
    c = read(r / "configs/phase07_v2.json")
    before = read(folder / "preservation_before.json")
    changed = []
    for name, entry in before["files"].items():
        p = r / name
        if not p.is_file() or p.stat().st_size != entry["bytes"] or file_hash(p) != entry["sha256"]:
            changed.append(name)
    assert not changed, changed
    assert (r / "RedshiftLab_Master_Project_Plan.md").read_bytes() == Path(
        "/Users/mihirpandya/Downloads/RedshiftLab_Master_Project_Plan.md"
    ).read_bytes()
    prospective = r / "data/raw/phase07-metadata-repair-freeze"
    verify_bundle(prospective)
    assert (prospective / "plan.json").read_bytes() == (r / "configs/phase07_v2.json").read_bytes()
    assert (prospective / "protocol.md").read_bytes() == (
        r / "research/phase07_protocol.md"
    ).read_bytes()
    source = {str(p.relative_to(r)): file_hash(p) for p in sorted((r / "src").rglob("*.py"))}
    assert source == read(prospective / "source_index.json")
    out = r / "artifacts" / c["run_id"]
    m = verify_artifacts(out)
    assert m["phase"] == "07"
    assert not m["profile_only"] and m["estimators"] == 93 and m["validation_rows"] == 9017
    assert not m["training_performed"] and not m["calibration_performed"]
    assert m["labels_used"] == ["validation"] and m["final_test_state"] == "closed"
    assert m["network_requests"] == 0
    parent = r / "artifacts/phase07-population-v1"
    pm = verify_artifacts(parent)
    assert pm["kind"] == "phase07_population_run" and pm["phase"] == "06"
    original_plan = read(parent / "config.json")
    assert {k: x for k, x in c.items() if k != "run_id"} == {
        k: x for k, x in original_plan.items() if k != "run_id"
    }
    equality_arrays = 0
    for name in [
        "estimators.json",
        "aggregate.json",
        "paired.json",
        "cosmology.json",
        "quadrature.json",
        "population.json",
    ]:
        assert (out / name).read_bytes() == (parent / name).read_bytes(), name
    for path in parent.rglob("*.npz"):
        rel = path.relative_to(parent)
        with (
            np.load(path, allow_pickle=False) as old,
            np.load(out / rel, allow_pickle=False) as new,
        ):
            assert set(old.files) == set(new.files)
            for key in old.files:
                np.testing.assert_array_equal(old[key], new[key], err_msg=str(rel) + ":" + key)
                equality_arrays += 1
    for path in parent.glob("*/metrics.json"):
        assert path.read_bytes() == (out / path.relative_to(parent)).read_bytes()
    start = datetime.fromisoformat(
        read(r / "data/raw/phase07-prospective-freeze/manifest.json")["created_utc"]
    )
    elapsed = (datetime.fromisoformat(utc_now()) - start).total_seconds()
    assert elapsed < 7200
    assert m["elapsed_seconds"] < 7200 and m["runtime"]["process_peak_rss_bytes"] < 4_000_000_000
    replay = reproduce_population(out, r)
    assert replay["estimators_replayed"] == 93 and replay["exact_source_snapshot"]
    fm = verify_bundle(r / "data/raw" / (c["run_id"] + "-numerics"))
    assert not fm["profile_only"] and fm["phase08_started"] is False
    assert fm["phase06_comparison_manifest_sha256"] == c["comparison_freeze_manifest_sha256"]
    assert (
        file_hash(r / c["comparison_freeze"] / "manifest.json")
        == c["comparison_freeze_manifest_sha256"]
    )
    assert file_hash(r / c["calibration"] / "manifest.json") == c["calibration_manifest_sha256"]
    cosmo = read(out / "cosmology.json")
    assert cosmo["H0_km_s_Mpc"] == 70 and cosmo["Om0"] == 0.3 and cosmo["Tcmb0_K"] == 0
    assert all(cosmo[k] == 0 for k in ["Ok0", "Ogamma0", "Onu0"])
    assert cosmo["m_nu"] is None and abs(cosmo["Ode0"] - 0.7) < 1e-14
    assert cosmo["efficiency_unit"] == "dimensionless" and cosmo["distance_unit"] == "Mpc"
    quadrature = read(out / "quadrature.json")
    assert len(quadrature) == 5
    qerror = max(v["max_kernel_order8_order16_difference"] for v in quadrature)
    assert qerror < 1e-10
    pop = read(out / "population.json")
    assert pop["rows"] == 9017 and pop["blocks"] == 8
    descriptors = read(out / "estimators.json")
    assert (
        len(descriptors) == 93
        and len({tuple((k, str(v)) for k, v in sorted(d.items())) for d in descriptors}) == 93
    )
    counts = {"density_stack": 0, "point_histogram": 0}
    max_error = 0.0
    max_source_g_change = 0.0
    max_lens_integral_change = 0.0
    max_reference_grid_direct = 0.0
    empty_groups = 0
    for d in descriptors:
        ident = (
            f"{d['feature_set']}_{d['seed']}_{d['condition']}_{d['method']}_{d['representation']}"
        )
        case = read(out / ident / "metrics.json")
        counts[d["representation"]] += 1
        assert d["method"].startswith(("B1", "P1")) or d["representation"] == "point_histogram"
        records = case["records"]
        assert len(records) == len(pop["cohorts"])
        allrow = next(q for q in records if q["cohort"] == "all")
        assert allrow["rows"] == 9017 and allrow["blocks"] == 8
        for rec in records:
            assert rec["retained_fraction"] == 1 and rec["population_weights"] == "uniform"
            if rec["status"] == "empty":
                assert rec["rows"] == rec["blocks"] == 0 and rec["metrics"] is None
                empty_groups += 1
                continue
            for name, val in rec["metrics"].items():
                assert np.isfinite(val)
                if name in [
                    "absolute_mean_z_bias",
                    "wasserstein_1",
                    "integrated_absolute_density_difference",
                    "geometric_integrated_absolute_error",
                ]:
                    assert val >= 0
            assert rec["metrics"]["integrated_absolute_density_difference"] <= 2 + 1e-12
            for uncertainty in rec["uncertainty"].values():
                if rec["blocks"] < 2:
                    assert uncertainty["interval"] is None
                else:
                    assert uncertainty["replicates"] == 200 and uncertainty["seed"] == 271828
            with np.load(out / ident / "curves.npz", allow_pickle=False) as arrays:
                prefix = f"G{rec['cohort_index']}_"
                for key in ["reference_mass", "prediction_mass"]:
                    mass = arrays[prefix + key]
                    assert np.all(mass >= 0) and abs(mass.sum() - 1) < 1e-12
                for key in ["prediction_g", "reference_g", "direct_reference_g"]:
                    g = arrays[prefix + key]
                    assert np.all((g >= -1e-12) & (g <= 1 + 1e-12))
                    assert np.all(np.diff(g) <= 1e-12)
        assert [q["bins"] for q in case["refinement"]] == [150, 300, 600]
        for q in case["refinement"]:
            max_error = max(max_error, q["max_object_mass_sum_error"])
            assert q["max_object_mass_sum_error"] < 1e-12
            max_reference_grid_direct = max(
                max_reference_grid_direct, q["reference_grid_direct_max_g_difference"]
            )
            assert (
                q["reference_grid_direct_max_g_difference"]
                <= q["reference_geometry_error_bound_max"] + 1e-12
            )
            if q["bins"] != 150:
                assert q["coarse_mass_consistency_error"] < 1e-12
                max_source_g_change = max(max_source_g_change, q["max_prediction_g_change"])
                assert (
                    q["max_prediction_g_change"] <= q["within_bin_redistribution_bound_max"] + 1e-12
                )
        lens = case["lens_refinement"]
        assert [q["step"] for q in lens] == [0.01, 0.005, 0.0025]
        max_lens_integral_change = max(
            max_lens_integral_change,
            abs(
                lens[0]["geometric_integrated_absolute_error"]
                - lens[-1]["geometric_integrated_absolute_error"]
            ),
        )
    assert counts == {"density_stack": 36, "point_histogram": 57}
    # Every frozen selected weighted model must have the same selector in Phase07.
    chosen = read(r / c["predictors"] / "selected_weights.json")
    for q in chosen:
        ds = [
            d
            for d in descriptors
            if d.get("selected_for_C2")
            and d["feature_set"] == q["feature_set"]
            and d["seed"] == q["seed"]
        ]
        assert len(ds) == 2 and all(d["method"] == "P1_" + q["variant"] for d in ds)
    access = read(out / "access_audit.json")
    values = [a for a in access if a["columns"] != ["target_id"]]
    assert len(values) == 1 and values[0]["role"] == "validation"
    assert all(a["columns"] == ["target_id"] for a in access if a["role"] != "validation")
    aggregate = read(out / "aggregate.json")
    paired = read(out / "paired.json")
    assert len(aggregate) == 35 * len(pop["cohorts"])
    assert all(q["rows"] <= 9017 for q in aggregate)
    all_cohort = [q for q in aggregate if q["cohort"] == "all"]
    assert all(
        q["rows"] == 9017 and q["blocks"] == 8 and q["seeds"] == [17, 43, 101] for q in all_cohort
    )
    assert {q["contrast"] for q in paired} >= {"C1_moderate", "C2", "C4", "cap_ablation"}
    # Identity-only reads document unchanged split/group isolation; no nonvalidation outcomes.
    ledger = pq.read_table(
        r / c["benchmark"] / "identities.parquet", columns=["target_id", "sky_group", "role"]
    ).to_pydict()
    ids, groups = {}, {}
    for role in ["train", "validation", "calibration", "test", "adaptation"]:
        ix = np.asarray(ledger["role"]) == role
        ids[role] = set(np.asarray(ledger["target_id"], np.int64)[ix].tolist())
        groups[role] = set(np.asarray(ledger["sky_group"])[ix].tolist())
    for a in ids:
        for b in ids:
            if a != b:
                assert not ids[a] & ids[b] and not groups[a] & groups[b]
    use = storage(r)
    phasebytes = sum(
        p.stat().st_size
        for top in ["artifacts", "data/raw"]
        for d in (r / top).glob("phase07*")
        for p in d.rglob("*")
        if p.is_file()
    )
    assert phasebytes < 200_000_000 and max(use.values()) < 5_000_000_000
    result = {
        "status": "passed",
        "created_utc": utc_now(),
        "phase": "07",
        "runtime": runtime_context(r),
        "historical_files_checked": len(before["files"]),
        "historical_mismatches": changed,
        "master_unchanged": True,
        "lock_unchanged": True,
        "source_matches_prospective_freeze": True,
        "run_manifest_sha256": file_hash(out / "manifest.json"),
        "numerics_manifest_sha256": file_hash(
            r / "data/raw" / (c["run_id"] + "-numerics") / "manifest.json"
        ),
        "phase06_comparison_manifest_sha256": c["comparison_freeze_manifest_sha256"],
        "replay": replay,
        "estimators": len(descriptors),
        "representations": counts,
        "cohorts": len(pop["cohorts"]),
        "empty_estimator_cohorts": empty_groups,
        "paired_records": len(paired),
        "max_mass_sum_error": max_error,
        "max_quadrature8_16_error": qerror,
        "max_source_refinement_g_change": max_source_g_change,
        "max_lens_refinement_integral_change": max_lens_integral_change,
        "max_reference_grid_direct_g_difference": max_reference_grid_direct,
        "phase_artifact_bytes": phasebytes,
        "storage": use,
        "labels_used": ["validation"],
        "final_test_state": "closed",
        "phase08_started": False,
        "metadata_repair_parent_manifest_sha256": file_hash(parent / "manifest.json"),
        "scientific_arrays_equal_to_v1": equality_arrays,
        "scientific_metric_json_equal_to_v1": True,
        "cumulative_wall_seconds_from_original_freeze": elapsed,
        "scope": "Validation acceptance; no hypothesis confirmation or cosmological measurement",
    }
    dest = folder / "validation_v2.json"
    if dest.exists():
        assert read(dest)["run_manifest_sha256"] == result["run_manifest_sha256"]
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
                    "estimators": len(descriptors),
                    "historical_files": len(before["files"]),
                    "final_test_state": "closed",
                }
            )
        )


if __name__ == "__main__":
    main()
