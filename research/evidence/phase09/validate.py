"""Exhaustive source-to-export agreement and preservation; no scientific re-evaluation."""

import gzip
import json
from pathlib import Path

import numpy as np

from redshiftlab.models.experiment import storage
from redshiftlab.provenance import json_bytes, runtime_context, utc_now
from redshiftlab.reporting.export import execute_export, load_plan, public_safe, sha, verify_export

ROOT = Path(__file__).resolve().parents[3]


def read(path):
    return json.loads(Path(path).read_text())


def main():
    r = ROOT
    e = r / "research/evidence/phase09"
    c = load_plan(r / "configs/phase09.json")
    public = r / c["public_directory"]
    run = r / c["source_run"]
    m = read(public / "manifest.json")
    verification = verify_export(public)
    original = {
        name: read(run / name)
        for name in [
            "analysis/aggregate.json",
            "analysis/paired.json",
            "analysis/population/aggregate.json",
            "analysis/population/paired.json",
            "analysis/population/estimators.json",
            "predictions/registry.json",
        ]
    }
    cases = {
        d["id"]: read(run / "analysis" / d["id"] / "metrics.json")
        for d in original["predictions/registry.json"]
    }
    estimators = original["analysis/population/estimators.json"]

    def case_id(d):
        return "_".join(
            str(d[k]) for k in ["feature_set", "seed", "condition", "method", "representation"]
        )

    pop_cases = {
        case_id(d): read(run / "analysis/population" / case_id(d) / "metrics.json")
        for d in estimators
    }
    counts = {
        "individual_seed_mean_records": 0,
        "individual_per_seed_records": 0,
        "individual_pairs": 0,
        "population_seed_mean_records": 0,
        "population_per_seed_records": 0,
        "population_pairs": 0,
        "population_curves": 0,
        "copied_curve_values": 0,
        "metric_value_status_objects": 0,
    }
    max_display_error = 0.0
    arrays = {}
    for key, value in m["used_inputs"].items():
        p = r / c[value["input"]] / value["path"]
        assert p.stat().st_size == value["bytes"] and sha(p) == value["sha256"], key
        assert "/private/" not in key and "/covariates/" not in key and "/design/" not in key
        assert not value["path"].endswith(
            ("observations.npz", "state.npz", "ratio_outputs.npz", "identities.parquet")
        )

    def curves(d):
        key = case_id(d)
        if key not in arrays:
            with np.load(run / "analysis/population" / key / "curves.npz", allow_pickle=False) as f:
                arrays[key] = {k: f[k] for k in f.files}
        return arrays[key]

    with np.load(run / "analysis/population/aggregate_curves.npz", allow_pickle=False) as f:
        saved = {k: f[k] for k in f.files}
    for feature in c["feature_sets"]:
        for j, cohort in enumerate(m["cohorts"]):
            name = cohort["id"]
            slug = name.replace(":", "_")
            b = read(public / f"benchmark/{feature}/{slug}.json")["data"]
            p = read(public / f"population/{feature}/{slug}.json")["data"]
            for key, source, counter in [
                ("aggregate", "analysis/aggregate.json", "individual_seed_mean_records"),
                ("paired", "analysis/paired.json", "individual_pairs"),
            ]:
                expected = [
                    q
                    for q in original[source]
                    if q["cohort"] == name
                    and q["family" if key == "aggregate" else "first"].startswith(feature + "/")
                ]
                assert b[key] == expected, (feature, name, key)
                counts[counter] += len(expected)
            expected = []
            for d in original["predictions/registry.json"]:
                if d["feature_set"] != feature:
                    continue
                rec = next(q for q in cases[d["id"]]["records"] if q["cohort"] == name)
                descriptor = {
                    k: v
                    for k, v in d.items()
                    if k
                    in [
                        "id",
                        "feature_set",
                        "seed",
                        "condition",
                        "method",
                        "kind",
                        "calibration_variant",
                        "selected_for_C2",
                        "parent_id",
                    ]
                }
                expected.append(
                    {
                        "descriptor": descriptor,
                        **{
                            k: rec[k]
                            for k in [
                                "cohort",
                                "rows",
                                "blocks",
                                "status",
                                "metrics",
                                "uncertainty",
                                "density_diagnostics",
                            ]
                        },
                    }
                )
                counts["metric_value_status_objects"] += len(rec["metrics"])
            assert b["per_seed"] == expected
            counts["individual_per_seed_records"] += len(expected)
            for key, source, counter in [
                ("aggregate", "analysis/population/aggregate.json", "population_seed_mean_records"),
                ("paired", "analysis/population/paired.json", "population_pairs"),
            ]:
                expected = [
                    q
                    for q in original[source]
                    if q["cohort"] == name
                    and q["family" if key == "aggregate" else "first"].startswith(feature + "/")
                ]
                assert p[key] == expected
                counts[counter] += len(expected)
            expected = []
            for d in estimators:
                if d["feature_set"] != feature:
                    continue
                rec = next(q for q in pop_cases[case_id(d)]["records"] if q["cohort"] == name)
                family = "/".join(
                    d[k] for k in ["feature_set", "condition", "method", "representation"]
                )
                expected.append({"family": family, **rec})
            assert p["per_seed"] == expected
            counts["population_per_seed_records"] += len(expected)
            for q in p["curves"]:
                family = q["family"]
                rec = next(x for x in p["aggregate"] if x["family"] == family)
                feature_name, condition, method, representation = family.split("/")
                ds = sorted(
                    [
                        d
                        for d in estimators
                        if d["feature_set"] == feature_name
                        and d["condition"] == condition
                        and d["representation"] == representation
                        and (
                            d.get("selected_for_C2")
                            if method == "P1_selected"
                            else d["method"] == method
                        )
                    ],
                    key=lambda d: d["seed"],
                )
                assert len(ds) == 3
                first = curves(ds[0])
                key = rec["curve_key"]
                prefix = f"G{j}_"
                for target, source in [
                    ("mean_mass", key + "_mean_mass"),
                    ("mean_residual_g", key + "_mean_residual_g"),
                ]:
                    np.testing.assert_array_equal(q[target], saved[source])
                    counts["copied_curve_values"] += len(q[target])
                band = key + "_residual_g_pointwise_95"
                if band in saved:
                    np.testing.assert_array_equal(q["residual_g_pointwise_95"], saved[band])
                    counts["copied_curve_values"] += saved[band].size
                else:
                    assert q["residual_g_pointwise_95"] is None
                for target in ["reference_mass", "reference_g", "direct_reference_g"]:
                    np.testing.assert_array_equal(q[target], first[prefix + target])
                    counts["copied_curve_values"] += len(q[target])
                # Independent scalar summation for the presentation-only seed mean.
                reference = np.array(
                    [
                        sum(float(curves(d)[prefix + "prediction_g"][i]) for d in ds) / 3
                        for i in range(76)
                    ]
                )
                error = float(np.max(np.abs(reference - q["mean_prediction_g"])))
                max_display_error = max(max_display_error, error)
                assert error < 2e-15
                assert abs(sum(q["mean_mass"]) - 1) < 1e-12 and min(q["mean_mass"]) >= 0
                counts["population_curves"] += 1
    assert (
        counts["individual_seed_mean_records"] == 234
        and counts["individual_per_seed_records"] == 648
    )
    assert counts["individual_pairs"] == 4795 and counts["population_pairs"] == 560
    assert (
        counts["population_seed_mean_records"] == 315
        and counts["population_per_seed_records"] == 837
    )
    assert counts["population_curves"] == 245
    overview = read(public / "overview.json")["data"]
    np.testing.assert_array_equal(
        overview["hero_geometry"]["lens_redshift"], np.linspace(0.05, 0.8, 76)
    )
    for method in ["P1", "B1"]:
        ds = sorted(
            [
                d
                for d in estimators
                if d["feature_set"] == "F1"
                and d["condition"] == "random_control"
                and d["method"] == method
                and d["representation"] == "density_stack"
            ],
            key=lambda d: d["seed"],
        )
        np.testing.assert_array_equal(
            overview["hero_geometry"][method.lower() + "_mean_g"],
            np.mean([curves(d)["G0_prediction_g"] for d in ds], axis=0),
        )
    np.testing.assert_array_equal(m["dataset"]["source_edges"], np.linspace(0.001, 1.5, 151))
    np.testing.assert_array_equal(m["dataset"]["lens_redshifts"], np.linspace(0.05, 0.8, 76))
    candidates = read(r / c["predictors"] / "candidates.json")
    shift = read(public / "shift.json")["data"]
    for q in shift["weights"]:
        parent = next(
            v
            for v in candidates
            if (v["feature_set"], v["seed"], v["variant"])
            == (q["feature_set"], q["seed"], q["variant"])
        )
        expected = parent["weight_diagnostics"]
        if expected:
            expected = {
                ("raw_ratio_quantiles" if k == "raw_quantiles" else k): v
                for k, v in expected.items()
            }
        assert q["weight_diagnostics"] == expected
    assert shift["selected_weights"] == [
        {k: q[k] for k in ["feature_set", "seed", "variant"]}
        for q in read(r / c["predictors"] / "selected_weights.json")
    ]
    for path in public.rglob("*.json"):
        public_safe(read(path))
    replay = execute_export(r / "configs/phase09.json", r, execute=True, replay=True)
    assert (
        replay["byte_identical"] and replay["catalog_value_reads"] == replay["scientific_fits"] == 0
    )
    before = read(e / "preservation_before.json")
    changed = []
    for name, entry in before["files"].items():
        p = r / name
        if not p.is_file() or p.stat().st_size != entry["bytes"] or sha(p) != entry["sha256"]:
            changed.append(name)
    assert changed == ["src/redshiftlab/cli.py"], changed
    assert (
        sha(r / "RedshiftLab_Master_Project_Plan.md")
        == before["files"]["RedshiftLab_Master_Project_Plan.md"]["sha256"]
    )
    original_master = Path("/Users/mihirpandya/Downloads/RedshiftLab_Master_Project_Plan.md")
    original_master_available = original_master.is_file()
    if original_master_available:
        assert (
            original_master.read_bytes() == (r / "RedshiftLab_Master_Project_Plan.md").read_bytes()
        )
    assert len(list((r / "web/dist/research").iterdir())) == 1
    for path in public.rglob("*"):
        if path.is_file():
            assert (
                path.read_bytes()
                == (r / "web/dist/research/phase09-v2" / path.relative_to(public)).read_bytes()
            )
    js = list((r / "web/dist/assets").glob("*.js"))
    html = (r / "web/dist/index.html").read_text()
    entry = next(p for p in js if p.name in html)
    initial_js = [entry] + [p for p in js if p.name.startswith(("Overview-", "charts-"))]
    initial_gzip = sum(len(gzip.compress(p.read_bytes(), mtime=0)) for p in initial_js)
    assert initial_gzip < 100_000
    export_bytes = sum(p.stat().st_size for p in public.rglob("*") if p.is_file())
    assert export_bytes < c["resources"]["max_export_bytes"]
    assert (
        max(p.stat().st_size for p in public.rglob("*") if p.is_file())
        < c["resources"]["max_file_bytes"]
    )
    assert replay["runtime"]["process_peak_rss_bytes"] < c["resources"]["max_process_rss_bytes"]
    use = storage(r)
    assert max(use.values()) < c["resources"]["max_working_bytes"]
    phase_bytes = sum(p.stat().st_size for p in (r / "artifacts/phase09").rglob("*") if p.is_file())
    assert phase_bytes < 150_000_000
    v = {
        "status": "passed",
        "phase": "09",
        "utc": utc_now(),
        "runtime": runtime_context(r),
        "export_id": c["run_id"],
        "public_manifest_sha256": sha(public / "manifest.json"),
        "aggregate_verification": verification,
        "source_agreement": counts,
        "copied_values_exact": True,
        "max_display_seed_mean_roundoff": max_display_error,
        "deterministic_replay": replay,
        "catalog_value_reads": 0,
        "scientific_fits": 0,
        "historical_files_checked": len(before["files"]),
        "historical_data_artifact_mismatches": [],
        "historical_source_changes": changed,
        "scientific_modules_unchanged": True,
        "master_unchanged": True,
        "original_download_master_available": original_master_available,
        "master_identity_basis": "pre-Phase09 SHA256 inventory and unchanged tracked master",
        "python_lock_unchanged": True,
        "export_bytes": export_bytes,
        "initial_data_bytes": (public / "manifest.json").stat().st_size
        + (public / "overview.json").stat().st_size,
        "initial_javascript_raw_bytes": sum(p.stat().st_size for p in initial_js),
        "initial_javascript_gzip_equivalent_bytes": initial_gzip,
        "build_bytes": sum(p.stat().st_size for p in (r / "web/dist").rglob("*") if p.is_file()),
        "storage": use,
        "phase_artifact_bytes": phase_bytes,
        "phase10_started": False,
        "deployment_performed": False,
        "commit_or_push_performed": False,
    }
    (e / "data_validation.json").open("xb").write(json_bytes(v))
    print(
        json.dumps(
            {
                k: v[k]
                for k in [
                    "status",
                    "source_agreement",
                    "historical_files_checked",
                    "export_bytes",
                    "initial_data_bytes",
                    "initial_javascript_gzip_equivalent_bytes",
                    "build_bytes",
                ]
            }
        )
    )


if __name__ == "__main__":
    main()
