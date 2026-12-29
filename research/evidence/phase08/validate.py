"""Acceptance audit of the one locked final campaign, using sealed caches only."""

import json
from pathlib import Path

import numpy as np

from redshiftlab.cosmology.inputs import estimator_id
from redshiftlab.errors import PhaseBoundaryError
from redshiftlab.evaluation.final_inputs import load_plan, verify_locks
from redshiftlab.evaluation.final_workflow import replay_final, verify_preflight
from redshiftlab.models.experiment import storage, write_json
from redshiftlab.models.probabilistic import verify_artifacts
from redshiftlab.provenance import runtime_context, utc_now, verify_bundle
from redshiftlab.splits.bundle import file_hash, load_covariates, load_labels

ROOT = Path(__file__).resolve().parents[3]


def read(path):
    return json.loads(path.read_text())


def main():
    r = ROOT
    e = r / "research/evidence/phase08"
    c = load_plan(r / "configs/phase08.json")
    n = verify_locks(r, c)
    before = read(e / "preservation_before.json")
    changed = []
    for name, v in before["files"].items():
        p = r / name
        if not p.is_file() or p.stat().st_size != v["bytes"] or file_hash(p) != v["sha256"]:
            changed.append(name)
    assert not changed, changed
    assert (r / "RedshiftLab_Master_Project_Plan.md").read_bytes() == Path(
        "/Users/mihirpandya/Downloads/RedshiftLab_Master_Project_Plan.md"
    ).read_bytes()
    pre = verify_preflight(r, c)
    pm = verify_bundle(pre)
    out = r / "artifacts" / c["campaign_id"]
    m = verify_artifacts(out)
    assert m["phase"] == "08" and not m["profile_only"] and m["labels_used"] == ["test"]
    assert m["rows"] == 9374 and m["records"] == 72 and m["population_estimators"] == 93
    assert (
        not m["training_performed"]
        and not m["calibration_performed"]
        and m["network_requests"] == 0
    )
    assert m["runtime"]["source_tree_sha256"] == pm["source_tree_sha256"]
    assert m["runtime"]["process_peak_rss_bytes"] < 4_000_000_000 and m["elapsed_seconds"] < 7200
    opening = verify_bundle(r / "data/raw" / (c["campaign_id"] + "-opening"))
    freeze = verify_bundle(r / "data/raw" / (c["campaign_id"] + "-prediction-freeze"))
    pred = verify_artifacts(out / "predictions")
    assert (
        pred["phase"] == "08"
        and pred["labels_state"] == "closed"
        and pred["records"] == 72
        and pred["models"] == 57
    )
    assert freeze["prediction_manifest_sha256"] == file_hash(out / "predictions/manifest.json")
    audit = read(out / "access_audit.json")
    labels = [a for a in audit if a.get("kind") == "labels" and a.get("columns") != ["target_id"]]
    xs = [a for a in audit if a.get("kind") == "covariates"]
    assert len(labels) == len(xs) == 1
    assert labels[0]["role"] == "test" and labels[0]["label_scope"]
    assert xs[0]["role"] == "test" and xs[0]["covariate_scope"]
    assert pm["created_utc"] < opening["created_utc"] < xs[0]["utc"]
    assert xs[0]["utc"] < pred["created_utc"] < freeze["created_utc"] < labels[0]["utc"]
    assert (
        next(a["utc"] for a in audit if a.get("event") == "predictions_verified_before_labels")
        < labels[0]["utc"]
    )
    benchmark = r / n["benchmark"]
    for loader in [load_covariates, load_labels]:
        try:
            loader(benchmark, "test")
        except PhaseBoundaryError:
            pass
        else:
            raise AssertionError("Default test loader must remain closed")
    ds = read(out / "predictions/registry.json")
    assert len({d["id"] for d in ds}) == 72
    assert sum(d["calibration_variant"] == "uncalibrated" for d in ds) == 57
    zero_likelihoods = {}
    groups = None
    empty = 0
    for d in ds:
        result = read(out / "analysis" / d["id"] / "metrics.json")
        recs = result["records"]
        assert len(recs) == 9
        assert recs[0]["rows"] == 9374 and recs[0]["blocks"] == 8
        if groups is None:
            groups = [{k: r[k] for k in ["cohort", "rows", "blocks"]} for r in recs]
        assert [{k: r[k] for k in ["cohort", "rows", "blocks"]} for r in recs] == groups
        for rec in recs:
            empty += rec["status"] == "empty"
            for k, v in rec["metrics"].items():
                assert v["status"] in ["finite", "positive_infinity"]
                if "coverage" in k and v["value"] is not None:
                    assert 0 <= v["value"] <= 1
                if rec["blocks"] < 2:
                    assert rec["uncertainty"][k]["interval"] is None
                else:
                    assert rec["uncertainty"][k]["replicates"] == 200
            dd = rec["density_diagnostics"]
            if dd:
                assert dd["max_mass_sum_error"] < 1e-12
                assert (
                    sum(dd["pit_grid_counts"])
                    == sum(dd["pit_randomized_bin_counts"])
                    == rec["rows"]
                )
                if "pit_native_counts" in dd:
                    assert sum(dd["pit_native_counts"]) == rec["rows"]
        if recs[0]["density_diagnostics"]:
            zero_likelihoods[d["id"]] = recs[0]["density_diagnostics"]["zero_mass_observed_rows"]
    pop = out / "analysis/population"
    ps = read(pop / "estimators.json")
    assert len(ps) == 93 and sum(d["representation"] == "density_stack" for d in ps) == 36
    mass_error = quadrature = direct = source_change = lens_change = 0.0
    for d in ps:
        cell = pop / estimator_id(d)
        result = read(cell / "metrics.json")
        assert len(result["records"]) == 9
        for rec in result["records"]:
            if rec["status"] == "empty":
                continue
            assert (
                rec["status"] == "locked_final_test"
                and rec["population_weights"] == "uniform"
                and rec["retained_fraction"] == 1
            )
            assert all(np.isfinite(v) for v in rec["metrics"].values())
            with np.load(cell / "curves.npz", allow_pickle=False) as f:
                pre = f"G{rec['cohort_index']}_"
                for key in ["reference_mass", "prediction_mass"]:
                    mass = f[pre + key]
                    assert np.all(mass >= 0) and abs(mass.sum() - 1) < 1e-12
                for key in ["reference_g", "prediction_g", "direct_reference_g"]:
                    g = f[pre + key]
                    assert np.all((g >= -1e-12) & (g <= 1 + 1e-12)) and np.all(np.diff(g) <= 1e-12)
        for ref in result["refinement"]:
            mass_error = max(mass_error, ref["max_object_mass_sum_error"])
            direct = max(direct, ref["reference_grid_direct_max_g_difference"])
            assert (
                ref["reference_grid_direct_max_g_difference"]
                <= ref["reference_geometry_error_bound_max"] + 1e-12
            )
            if "max_prediction_g_change" in ref:
                source_change = max(source_change, ref["max_prediction_g_change"])
        lens = result["lens_refinement"]
        lens_change = max(
            lens_change,
            abs(
                lens[0]["geometric_integrated_absolute_error"]
                - lens[-1]["geometric_integrated_absolute_error"]
            ),
        )
    quadrature = max(
        x["max_kernel_order8_order16_difference"] for x in read(pop / "quadrature.json")
    )
    assert mass_error < 1e-12 and quadrature < 1e-10
    aggregate = read(pop / "aggregate.json")
    pairs = read(pop / "paired.json")
    assert len(aggregate) == 315 and {x["contrast"] for x in pairs} >= {
        "C1_moderate",
        "C2",
        "C4",
        "cap_ablation",
    }
    replay = replay_final(out, r)
    assert (
        replay["models_replayed"] == 57
        and replay["population_estimators_replayed"] == 93
        and replay["additional_test_value_reads"] == 0
    )
    use = storage(r)
    phase_bytes = sum(
        p.stat().st_size
        for top in ["artifacts", "data/raw"]
        for folder in (r / top).glob("phase08*")
        for p in folder.rglob("*")
        if p.is_file()
    )
    assert phase_bytes < 600_000_000 and max(use.values()) < 5_000_000_000
    value = {
        "status": "passed",
        "phase": "08",
        "created_utc": utc_now(),
        "runtime": runtime_context(r),
        "historical_files_checked": len(before["files"]),
        "historical_mismatches": changed,
        "master_unchanged": True,
        "dependency_lock_unchanged": True,
        "phase06_comparisons_unchanged": True,
        "prediction_freeze_before_labels": True,
        "test_label_value_reads": len(labels),
        "test_covariate_value_reads": len(xs),
        "rows": 9374,
        "blocks": 8,
        "individual_records": 72,
        "population_estimators": 93,
        "cohorts": groups,
        "empty_individual_cells": empty,
        "zero_mass_likelihood_counts": zero_likelihoods,
        "max_mass_sum_error": mass_error,
        "max_quadrature8_16_error": quadrature,
        "max_reference_grid_direct_g_difference": direct,
        "max_source_refinement_g_change": source_change,
        "max_lens_refinement_integral_change": lens_change,
        "replay": replay,
        "run_manifest_sha256": file_hash(out / "manifest.json"),
        "prediction_manifest_sha256": file_hash(out / "predictions/manifest.json"),
        "opening_manifest_sha256": file_hash(
            r / "data/raw" / (c["campaign_id"] + "-opening") / "manifest.json"
        ),
        "prediction_freeze_manifest_sha256": file_hash(
            r / "data/raw" / (c["campaign_id"] + "-prediction-freeze") / "manifest.json"
        ),
        "phase06_comparison_manifest_sha256": n["comparison_freeze_manifest_sha256"],
        "source_matches_prospective_freeze": True,
        "storage": use,
        "phase_artifact_bytes": phase_bytes,
        "test_state": "exposed once in registered locked final campaign; no scientific tuning",
        "scope": (
            "authorized completed comparisons only; severe/gap/natural transfer remain deferred"
        ),
        "phase09_started": False,
        "commit_or_push_performed": False,
    }
    write_json(e / "validation.json", value)
    print(
        json.dumps(
            {
                "status": "passed",
                "historical_files_checked": len(before["files"]),
                "phase_artifact_bytes": phase_bytes,
                "replay": replay,
            }
        )
    )


if __name__ == "__main__":
    main()
