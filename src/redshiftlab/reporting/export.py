"""Manifest-verified Phase09 projection; no catalog, predictor or fitting interface."""

import contextlib
import hashlib
import io
import json
import re
import time
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from astropy_healpix import HEALPix

from redshiftlab.errors import RedshiftLabError
from redshiftlab.provenance import json_bytes, runtime_context, utc_now

INPUTS = (
    "source_run",
    "acceptance",
    "benchmark",
    "predictors",
    "review",
    "comparison_freeze",
    "numerical_freeze",
)
KINDS = {"measured_locked", "synthetic_fixture"}
FORBIDDEN = {
    "target_id",
    "target_ids",
    "ls_id",
    "ra_deg",
    "dec_deg",
    "z_spec",
    "failure_examples",
    "observations",
    "measurements",
    "source_ids",
    "native_log_density",
    "native_quantiles",
    "raw_quantiles",
    "fit_ids",
}
COHORT_LABELS = {
    "all": "All test objects",
    "magnitude_group:r_bright": "r-bright",
    "magnitude_group:r_faint": "r-faint",
    "magnitude_group:invalid_r": "Invalid r",
    "missing_wise:False": "WISE available",
    "missing_wise:True": "Missing WISE",
    "photsys:N": "Northern photometric system",
    "photsys:S": "Southern photometric system",
    "photsys:unknown": "Unknown photometric system",
}
DESCRIPTORS = {
    "id",
    "feature_set",
    "seed",
    "condition",
    "method",
    "kind",
    "calibration_variant",
    "selected_for_C2",
    "parent_id",
}


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def compact(value):
    return (
        json.dumps(value, separators=(",", ":"), ensure_ascii=True, allow_nan=False) + "\n"
    ).encode()


def load_plan(path):
    c = json.loads(Path(path).read_text())
    expected = (
        {
            "version",
            "phase",
            "run_id",
            "evidence_kind",
            "public_directory",
            "seeds",
            "feature_sets",
            "pages",
            "object_examples",
            "allow_scientific_fitting",
            "resources",
        }
        | set(INPUTS)
        | {k + "_manifest_sha256" for k in INPUTS}
    )
    if set(c) != expected or (c["version"], c["phase"], c["evidence_kind"]) != (
        1,
        "09",
        "measured_locked",
    ):
        raise RedshiftLabError("Exact Phase09 aggregate-export plan required")
    if (
        c["object_examples"] is not False
        or c["allow_scientific_fitting"] is not False
        or c["seeds"] != [17, 43, 101]
        or c["feature_sets"] != ["F1", "F0"]
        or c["pages"]
        != [
            "overview",
            "survey",
            "benchmark",
            "calibration",
            "shift",
            "population",
            "reproducibility",
        ]
    ):
        raise RedshiftLabError("Changed locked explorer scope")
    if not re.fullmatch(r"phase09-[A-Za-z0-9_-]{1,48}", c["run_id"]):
        raise RedshiftLabError("Invalid immutable export identity")
    for key in INPUTS:
        if (
            Path(c[key]).is_absolute()
            or ".." in Path(c[key]).parts
            or not re.fullmatch(r"[a-f0-9]{64}", c[key + "_manifest_sha256"])
        ):
            raise RedshiftLabError("Unpinned or unsafe explorer input")
    if (
        Path(c["public_directory"]).parts[:3] != ("web", "public", "research")
        or ".." in Path(c["public_directory"]).parts
        or len(Path(c["public_directory"]).parts) != 4
    ):
        raise RedshiftLabError("Exports belong in a versioned web/public/research directory")
    limits = {
        "max_export_bytes": 24_000_000,
        "max_file_bytes": 3_000_000,
        "max_initial_data_bytes": 500_000,
        "max_new_artifact_bytes": 150_000_000,
        "max_process_rss_bytes": 4_000_000_000,
        "max_working_bytes": 5_000_000_000,
    }
    if set(c["resources"]) != set(limits) or any(
        type(c["resources"][k]) is not int or not 0 < c["resources"][k] <= v
        for k, v in limits.items()
    ):
        raise RedshiftLabError("Expanded explorer resource limits")
    return c


def public_safe(value):
    """Reject object-level payloads rather than trusting a display layer to hide them."""
    if isinstance(value, dict):
        if FORBIDDEN & set(value):
            raise RedshiftLabError("Forbidden object-level public field")
        for v in value.values():
            public_safe(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            public_safe(v)
    elif isinstance(value, float) and not np.isfinite(value):
        raise RedshiftLabError("Public nonfinite values require explicit value/status objects")


class FrozenInputs:
    def __init__(self, root, c):
        self.root, self.c = Path(root), c
        self.manifests = {}
        self.used = {}
        for key in INPUTS:
            path = self.root / c[key] / "manifest.json"
            if sha(path) != c[key + "_manifest_sha256"]:
                raise RedshiftLabError("Frozen input changed: " + key)
            self.manifests[key] = json.loads(path.read_text())
        run = self.manifests["source_run"]
        accepted = self.manifests["acceptance"]
        if (
            run.get("phase") != "08"
            or run.get("kind") != "phase08_final_run"
            or run.get("profile_only")
            or run.get("status") != "success"
            or run.get("labels_used") != ["test"]
            or accepted.get("phase") != "08"
            or accepted.get("status") != "passed"
            or accepted.get("run_manifest_sha256") != c["source_run_manifest_sha256"]
        ):
            raise RedshiftLabError("Accepted non-profile Phase08 final results required")
        if (
            self.manifests["comparison_freeze"].get("kind") != "phase06_comparison_freeze"
            or self.manifests["numerical_freeze"].get("phase") != "07"
        ):
            raise RedshiftLabError("Frozen comparison/numerical lineage required")
        self.read("acceptance", "final_validation.json")

    def bytes(self, key, name):
        path = Path(name)
        if path.is_absolute() or ".." in path.parts:
            raise RedshiftLabError("Unsafe export read")
        if any(x in path.parts for x in ["private", "covariates", "design"]):
            raise RedshiftLabError("Catalog value access is not part of an aggregate export")
        if name.startswith("predictions/") and name not in {
            "predictions/progress.jsonl",
            "predictions/registry.json",
        }:
            raise RedshiftLabError("Object predictions are not aggregate export inputs")
        if path.name in ["observations.npz", "state.npz", "ratio_outputs.npz", "context.npz"]:
            raise RedshiftLabError("Object/model arrays are not aggregate export inputs")
        if path.suffix == ".parquet" and (key, name) != ("benchmark", "groups.parquet"):
            raise RedshiftLabError("Only the aggregated sky-group count table may be read")
        if path.suffix == ".npz" and not (
            key == "source_run"
            and (
                name == "analysis/population/aggregate_curves.npz"
                or re.fullmatch(r"analysis/population/[A-Za-z0-9_]+/curves.npz", name)
            )
        ):
            raise RedshiftLabError("Only cohort-level saved curve arrays may be read")
        entry = self.manifests[key].get("files", {}).get(name)
        p = self.root / self.c[key] / name
        if not entry or p.stat().st_size != entry["bytes"] or sha(p) != entry["sha256"]:
            raise RedshiftLabError("Unverified frozen aggregate file: " + key + "/" + name)
        if entry["bytes"] > 20_000_000:
            raise RedshiftLabError("Unbounded input projection")
        self.used[key + "/" + name] = {"input": key, "path": name, **entry}
        return p.read_bytes()

    def read(self, key, name):
        return json.loads(self.bytes(key, name))

    def arrays(self, name):
        if not (
            name == "analysis/population/aggregate_curves.npz"
            or re.fullmatch(r"analysis/population/[A-Za-z0-9_]+/curves.npz", name)
        ):
            raise RedshiftLabError("Only saved cohort-level curves may be read")
        with np.load(io.BytesIO(self.bytes("source_run", name)), allow_pickle=False) as f:
            result = {k: f[k].copy() for k in f.files}
        for a in result.values():
            if a.shape not in [(150,), (76,), (2, 76)] or not np.all(np.isfinite(a)):
                raise RedshiftLabError("Unexpected aggregate curve shape or nonfinite value")
        return result


def definitions():
    point = {
        "median_normalized_bias": (
            "Median normalized bias",
            "dimensionless",
            "Median of (prediction − reference)/(1 + reference).",
        ),
        "mean_normalized_bias": (
            "Mean normalized bias",
            "dimensionless",
            "Mean of (prediction − reference)/(1 + reference).",
        ),
        "nmad": (
            "NMAD",
            "dimensionless",
            "1.4826 times the median absolute deviation from the median normalized residual.",
        ),
        "normalized_rmse": (
            "Normalized RMSE",
            "dimensionless",
            "Square root of mean squared normalized residual.",
        ),
        "raw_redshift_rmse": (
            "Redshift RMSE",
            "redshift",
            "Square root of mean squared unnormalized redshift residual.",
        ),
        "crps": (
            "CRPS",
            "redshift",
            "Exact CRPS of the common piecewise-uniform predictive distribution; lower is better.",
        ),
        "common_density_nll": (
            "Common-grid density NLL",
            "log density per redshift",
            (
                "Negative log of observed-bin mass divided by bin width. Zero mass means "
                "positive infinity."
            ),
        ),
        "bin_mass_nll": (
            "Bin-mass NLL",
            "log probability",
            (
                "Negative log of observed-bin probability mass; not comparable to "
                "continuous density NLL."
            ),
        ),
        "native_continuous_nll": (
            "Native P1 NLL",
            "log density per redshift",
            (
                "Negative log of the normalized truncated-mixture density, separate from "
                "common-grid NLL."
            ),
        ),
        "absolute_mean_z_bias": (
            "Absolute mean-redshift bias",
            "redshift",
            (
                "Absolute difference of grid-predicted mean and actual reference mean; "
                "averaged after each seed metric."
            ),
        ),
        "signed_mean_z_bias": (
            "Signed mean-redshift bias",
            "redshift",
            "Grid-predicted mean minus actual reference mean.",
        ),
        "wasserstein_1": (
            "Wasserstein-1 distance",
            "redshift",
            "Exact piecewise-uniform W1 distance on the frozen common support.",
        ),
        "integrated_absolute_density_difference": (
            "Integrated density difference",
            "dimensionless",
            "Integral of absolute difference of the normalized redshift densities.",
        ),
        "geometric_integrated_absolute_error": (
            "Integrated geometric error",
            "dimensionless × redshift",
            "Integral of |g_prediction − g_reference| over lens redshift 0.05–0.8.",
        ),
        "geometric_max_absolute_error": (
            "Maximum geometric error",
            "dimensionless",
            "Maximum absolute geometric-efficiency residual on the frozen primary lens grid.",
        ),
        "geometric_range_normalized_absolute_error": (
            "Range-normalized geometric error",
            "dimensionless",
            (
                "Integrated absolute geometric error divided by the lens-redshift range; "
                "distinct from the integral."
            ),
        ),
        "raw_mean_pinball_loss": (
            "Raw quantile pinball loss",
            "redshift",
            "Mean loss of the seven original quantiles before ascending rearrangement.",
        ),
        "raw_crossing_fraction": (
            "Raw quantile crossing",
            "fraction",
            "Fraction of rows whose original predicted quantiles cross.",
        ),
        "group_fallback_fraction": (
            "Group calibration fallback",
            "fraction",
            "Fraction using the frozen global fallback for insufficient calibration-group counts.",
        ),
        "nonnested_levels_fraction": (
            "Nonnested nominal levels",
            "fraction",
            (
                "Fraction of separately calibrated 68/90/95% intervals that are not "
                "nested; no display repair."
            ),
        ),
    }
    for t in ["0.15", "0.10"]:
        point["catastrophic_fraction_" + t] = (
            "Catastrophic fraction |d| > " + t,
            "fraction",
            "Fraction with absolute normalized residual above " + t + ".",
        )
    for prefix in ["", "native_"]:
        for level in [68, 90, 95]:
            lead = "Native P1 " if prefix else ""
            point[f"{prefix}coverage_{level}"] = (
                lead + f"{level}% coverage",
                "fraction",
                "Empirical interval coverage; averaged across fixed seeds.",
            )
            point[f"{prefix}absolute_coverage_deviation_{level}"] = (
                lead + f"Absolute {level}% coverage deviation",
                "fraction",
                (
                    "Mean of per-seed absolute deviations from nominal; not the deviation of "
                    "mean coverage."
                ),
            )
            point[f"{prefix}mean_width_{level}"] = (
                lead + f"{level}% mean width",
                "redshift",
                "Mean interval width, retaining unbounded values; CQR is interval-only.",
            )
    return {k: {"label": v[0], "unit": v[1], "definition": v[2]} for k, v in point.items()}


def curve_id(d):
    return f"{d['feature_set']}_{d['seed']}_{d['condition']}_{d['method']}_{d['representation']}"


def family_descriptors(family, estimators):
    feature, condition, method, representation = family.split("/")
    return sorted(
        [
            d
            for d in estimators
            if d["feature_set"] == feature
            and d["condition"] == condition
            and d["representation"] == representation
            and (d.get("selected_for_C2") if method == "P1_selected" else d["method"] == method)
        ],
        key=lambda d: d["seed"],
    )


def execute_export(config, root, *, execute=False, profile=False, replay=False):
    root = Path(root).resolve()
    c = load_plan(config)
    if not execute:
        return {
            "status": "dry_run",
            "phase": "09",
            "plan": c,
            "test_state": "already exposed; no catalog access",
            "scientific_computation": False,
        }
    start = time.monotonic()
    inputs = FrozenInputs(root, c)
    out = root / "artifacts/phase09/export-profile" if profile else root / c["public_directory"]
    if out.exists() and not replay:
        raise RedshiftLabError(
            "Versioned export already exists; verify/replay instead of overwriting"
        )
    if replay and (profile or not out.is_dir()):
        raise RedshiftLabError("Replay requires an existing full export")
    if not out.resolve().is_relative_to(root):
        raise RedshiftLabError("Export path leaves project root")
    attempts = root / "artifacts/phase09"
    attempts.mkdir(parents=True, exist_ok=True)
    stage = attempts / ("staging-" + str(time.time_ns()))
    stage.mkdir()
    receipt = {"profile_only": profile, "used_inputs": inputs.used}
    try:
        aggregate = inputs.read("source_run", "analysis/aggregate.json")
        paired = inputs.read("source_run", "analysis/paired.json")
        population = inputs.read("source_run", "analysis/population/aggregate.json")
        pop_pairs = inputs.read("source_run", "analysis/population/paired.json")
        estimators = inputs.read("source_run", "analysis/population/estimators.json")
        population_cases = {
            curve_id(d): inputs.read(
                "source_run", "analysis/population/" + curve_id(d) + "/metrics.json"
            )
            for d in estimators
        }
        registry = inputs.read("source_run", "predictions/registry.json")
        samples = {}
        cohorts = []
        for d in registry:
            # Registry identifies fits, not objects; copy an exact small allowlist.
            d = {k: v for k, v in d.items() if k in DESCRIPTORS}
            source = inputs.read("source_run", "analysis/" + d["id"] + "/metrics.json")
            if not cohorts:
                cohorts = [
                    {
                        "id": q["cohort"],
                        "label": COHORT_LABELS[q["cohort"]],
                        "rows": q["rows"],
                        "blocks": q["blocks"],
                    }
                    for q in source["records"]
                ]
            samples[d["id"]] = {
                "descriptor": d,
                "records": [
                    {
                        k: q[k]
                        for k in [
                            "cohort",
                            "rows",
                            "blocks",
                            "status",
                            "metrics",
                            "uncertainty",
                            "density_diagnostics",
                        ]
                    }
                    for q in source["records"]
                ],
            }
        if (
            len(registry) != 72
            or len(estimators) != 93
            or len(aggregate) != 234
            or len(cohorts) != 9
        ):
            raise RedshiftLabError("Incomplete frozen final comparison registry")
        pop_curves = inputs.arrays("analysis/population/aggregate_curves.npz")
        curve_cache = {}

        def saved_curve(d):
            key = curve_id(d)
            if key not in curve_cache:
                curve_cache[key] = inputs.arrays("analysis/population/" + key + "/curves.npz")
            return curve_cache[key]

        exported = []
        provenance = {k: c[k + "_manifest_sha256"] for k in INPUTS}

        def write(name, data):
            public_safe(data)
            p = stage / name
            p.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "schema_version": 1,
                "export_id": c["run_id"],
                "evidence_kind": c["evidence_kind"],
                "source_run": "phase08-final-v1",
                "provenance": provenance,
                "data": data,
            }
            p.write_bytes(compact(payload))
            if p.stat().st_size > c["resources"]["max_file_bytes"]:
                raise RedshiftLabError("Aggregate file exceeds budget: " + name)
            exported.append(name)

        features = c["feature_sets"][:1] if profile else c["feature_sets"]
        selected_cohorts = cohorts[:1] if profile else cohorts
        for feature in features:
            for j, cohort in enumerate(cohorts):
                if cohort not in selected_cohorts:
                    continue
                group = cohort["id"]
                slug = group.replace(":", "_")
                seeds = []
                for cell in samples.values():
                    if cell["descriptor"]["feature_set"] != feature:
                        continue
                    rec = next(q for q in cell["records"] if q["cohort"] == group)
                    seeds.append({"descriptor": cell["descriptor"], **rec})
                write(
                    f"benchmark/{feature}/{slug}.json",
                    {
                        "aggregate": [
                            q
                            for q in aggregate
                            if q["cohort"] == group and q["family"].startswith(feature + "/")
                        ],
                        "per_seed": seeds,
                        "paired": [
                            q
                            for q in paired
                            if q["cohort"] == group and q["first"].startswith(feature + "/")
                        ],
                    },
                )
                families = [
                    q
                    for q in population
                    if q["cohort"] == group and q["family"].startswith(feature + "/")
                ]
                curves = []
                for q in families:
                    if q["status"] == "empty":
                        continue
                    ds = family_descriptors(q["family"], estimators)
                    if len(ds) != 3:
                        raise RedshiftLabError("Incomplete seed-mean curve family")
                    key = q["curve_key"]
                    prefix = f"G{j}_"
                    one = saved_curve(ds[0])
                    mean_g = np.mean([saved_curve(d)[prefix + "prediction_g"] for d in ds], axis=0)
                    curves.append(
                        {
                            "family": q["family"],
                            "mean_mass": pop_curves[key + "_mean_mass"].tolist(),
                            "mean_residual_g": pop_curves[key + "_mean_residual_g"].tolist(),
                            "residual_g_pointwise_95": pop_curves[
                                key + "_residual_g_pointwise_95"
                            ].tolist()
                            if key + "_residual_g_pointwise_95" in pop_curves
                            else None,
                            "reference_mass": one[prefix + "reference_mass"].tolist(),
                            "reference_g": one[prefix + "reference_g"].tolist(),
                            "direct_reference_g": one[prefix + "direct_reference_g"].tolist(),
                            "mean_prediction_g": mean_g.tolist(),
                            "display_arithmetic": (
                                "Arithmetic mean of three saved prediction_g vectors; "
                                "all other vectors "
                                "copied unchanged."
                            ),
                        }
                    )
                write(
                    f"population/{feature}/{slug}.json",
                    {
                        "aggregate": families,
                        "curves": curves,
                        "per_seed": [
                            {
                                "family": "/".join(
                                    d[k]
                                    for k in [
                                        "feature_set",
                                        "condition",
                                        "method",
                                        "representation",
                                    ]
                                ),
                                **next(
                                    r
                                    for r in population_cases[curve_id(d)]["records"]
                                    if r["cohort"] == group
                                ),
                            }
                            for d in estimators
                            if d["feature_set"] == feature
                        ],
                        "paired": [
                            q
                            for q in pop_pairs
                            if q["cohort"] == group and q["first"].startswith(feature + "/")
                        ],
                    },
                )
        split = inputs.read("benchmark", "report.json")
        blocks = pq.read_table(io.BytesIO(inputs.bytes("benchmark", "groups.parquet"))).to_pylist()
        hp = HEALPix(nside=8, order="nested")
        for b in blocks:
            lon, lat = hp.healpix_to_lonlat(b["sky_group"])
            b["center_ra_deg"] = float(lon.deg)
            b["center_dec_deg"] = float(lat.deg)
        report_keys = [
            "raw_source_rows",
            "identity_clean_spatial_candidates",
            "eligible_reference_rows",
            "role_counts",
            "role_occupied_groups",
            "quality_policy",
            "sampling_probabilities",
            "natural_shift_counts",
        ]
        write(
            "survey.json",
            {
                "selection": {k: split[k] for k in report_keys},
                "sky_blocks": blocks,
                "pilot_excluded_cells": len(split["pilot_cells_excluded"]),
                "selection_design": inputs.read("benchmark", "selection_design.json"),
                "selection_summaries": inputs.read("benchmark", "selection_summary.json"),
                "missing_products": [
                    (
                        "SNR/color histograms were not saved in the frozen aggregate analysis. No"
                        " new catalog analysis was run."
                    )
                ],
            },
        )
        candidates = inputs.read("predictors", "candidates.json")
        weight_records = [
            {
                k: q[k]
                for k in [
                    "feature_set",
                    "seed",
                    "variant",
                    "train_rows",
                    "fit_seconds",
                    "epochs_completed",
                    "best_epoch",
                    "weight_diagnostics",
                ]
            }
            for q in candidates
        ]
        for q in weight_records:
            if q["weight_diagnostics"]:
                q["weight_diagnostics"]["raw_ratio_quantiles"] = q["weight_diagnostics"].pop(
                    "raw_quantiles"
                )
        folds = []
        for feature in c["feature_sets"]:
            for seed in c["seeds"]:
                q = inputs.read("predictors", f"{feature}_{seed}/ratio_diagnostics.json")
                folds.append(
                    {
                        "feature_set": feature,
                        "seed": seed,
                        "folds": [
                            {
                                k: v
                                for k, v in f.items()
                                if k
                                in [
                                    "holdout_fold",
                                    "fit_fold",
                                    "domain_calibration_fold",
                                    "raw_holdout",
                                    "calibrated_holdout",
                                ]
                            }
                            for f in q["folds"]
                        ],
                        "artificial_selection_component_correlation": q[
                            "artificial_selection_component_correlation"
                        ],
                    }
                )
        support = inputs.read("predictors", "support_diagnostics.json")
        write(
            "shift.json",
            {
                "weights": weight_records,
                "domain_folds": folds,
                "support": support,
                "selected_weights": [
                    {k: q[k] for k in ["feature_set", "seed", "variant"]}
                    for q in inputs.read("predictors", "selected_weights.json")
                ],
                "deferred": [
                    "Severe fitted comparisons",
                    "Support-gap fitted comparisons",
                    "South-trained natural transfer",
                ],
                "weight_convention": (
                    "Raw or capped ratios normalized once to mean one on training; evaluation"
                    " weights are uniform."
                ),
            },
        )
        runtimes = [
            json.loads(line)
            for line in inputs.bytes("source_run", "predictions/progress.jsonl")
            .decode()
            .splitlines()
        ]
        write(
            "runtime.json",
            {
                "inference": [{k: q[k] for k in ["id", "seconds"]} for q in runtimes],
                "run": {
                    k: inputs.manifests["source_run"][k]
                    for k in [
                        "elapsed_seconds",
                        "analysis_seconds",
                        "rows",
                        "records",
                        "population_estimators",
                    ]
                },
                "hardware": inputs.manifests["source_run"]["runtime"],
            },
        )
        sensitivity = []
        for d in estimators:
            q = population_cases[curve_id(d)]
            sensitivity.append(
                {
                    "descriptor": d,
                    "refinement": q["refinement"],
                    "lens_refinement": q["lens_refinement"],
                }
            )
        write(
            "sensitivity.json",
            {
                "records": sensitivity,
                "quadrature": inputs.read("source_run", "analysis/population/quadrature.json"),
                "cosmology": inputs.read("source_run", "analysis/population/cosmology.json"),
            },
        )
        for key, name, destination in [
            ("benchmark", "design_diagnostics.png", "figures/frozen_selection_design.png"),
            (
                "source_run",
                "report/population_and_geometry.png",
                "figures/population_and_geometry.png",
            ),
            ("source_run", "report/coverage_and_width.png", "figures/coverage_and_width.png"),
            ("source_run", "report/pit_conventions.png", "figures/pit_conventions.png"),
            (
                "source_run",
                "report/individual_population_tradeoffs.png",
                "figures/individual_population_tradeoffs.png",
            ),
            (
                "review",
                "conditional_interval_diagnostics.png",
                "figures/conditional_interval_diagnostics.png",
            ),
            ("review", "frozen_training_weights.png", "figures/frozen_training_weights.png"),
            ("source_run", "config.json", "downloads/final_config.json"),
            ("acceptance", "handoff.md", "downloads/phase08_report.md"),
            ("numerical_freeze", "plan.json", "downloads/numerical_plan.json"),
        ]:
            p = stage / destination
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(inputs.bytes(key, name))
            exported.append(destination)
        write(
            "overview.json",
            {
                "hero_geometry": {
                    "lens_redshift": np.linspace(0.05, 0.8, 76).tolist(),
                    "reference_g": saved_curve(
                        next(
                            d
                            for d in estimators
                            if d["feature_set"] == "F1"
                            and d["seed"] == 17
                            and d["condition"] == "random_control"
                            and d["method"] == "P1"
                            and d["representation"] == "density_stack"
                        )
                    )["G0_reference_g"].tolist(),
                    **{
                        method.lower() + "_mean_g": np.mean(
                            [
                                saved_curve(d)["G0_prediction_g"]
                                for d in family_descriptors(
                                    "F1/random_control/" + method + "/density_stack", estimators
                                )
                            ],
                            axis=0,
                        ).tolist()
                        for method in ["P1", "B1"]
                    },
                },
                "counts": {
                    "objects": inputs.manifests["source_run"]["rows"],
                    "blocks": 8,
                    "models": 57,
                    "calibrated_outputs": 15,
                    "population_estimators": 93,
                },
                "primary_contrasts": [
                    q
                    for q in paired
                    if q["cohort"] == "all"
                    and q["first"].startswith("F1/")
                    and q["contrast"] in ["C1_moderate", "C2", "C3", "C4"]
                ],
                "population_contrasts": [
                    q
                    for q in pop_pairs
                    if q["cohort"] == "all"
                    and q["first"].startswith("F1/")
                    and q["contrast"] in ["C1_moderate", "C2", "C4"]
                ],
                "deferred": [
                    "Severe fitted comparisons",
                    "Support-gap fitted comparisons",
                    "South-trained natural transfer",
                    "Tomography",
                    "Relative geometric-error floors",
                    "Cosmological parameter inference",
                ],
                "retained_failures": [
                    "Phase03 bounded data-access campaign failures",
                    "Phase05 PIT roundoff diagnostic failure",
                    "Phase06 build invocation failure",
                    "Phase07 broad-bin and phase-tag failures",
                    "Phase08 pre-opening access guard",
                    "Phase08 pre-opening resource/plot review",
                    "Phase08 packaging invocation history",
                ],
                "limitations": [
                    (
                        "Quality-selected sampled DESI Main BGS/LRG galaxies; unknown survey "
                        "prevalence."
                    ),
                    "Eight test sky blocks; North has two. Seeds are not independent skies.",
                    (
                        "Intervals condition on fixed fits, ratios, calibrators and development "
                        "choices."
                    ),
                    (
                        "Calibration, density quality and population reliability are distinct "
                        "endpoints."
                    ),
                    "CQR is interval-only. Stacking is not guaranteed population recovery.",
                    "The final holdout is exposed. No tuning or new scientific comparisons.",
                ],
            },
        )
        manifest = {
            "schema_version": 1,
            "kind": "phase09_aggregate_export",
            "phase": "09",
            "export_id": c["run_id"],
            "evidence_kind": c["evidence_kind"],
            "profile_only": profile,
            "source_run": "phase08-final-v1",
            "source_science_commit": "e818d620b9983f7fd976c3710df1f7abfc7b44bd",
            "source_science_sha256": inputs.manifests["source_run"]["runtime"][
                "source_tree_sha256"
            ],
            "source_created_utc": inputs.manifests["source_run"]["created_utc"],
            "dataset": {
                "spectroscopy": "DESI DR1",
                "photometry": "Legacy Surveys DR9",
                "population": "Sampled quality-selected DESI Main BGS/LRG labeled population",
                "role": "locked final test",
                "test_state": "exposed once in the registered Phase08 campaign",
                "support": [0.001, 1.5],
                "source_bins": 150,
                "lens_range": [0.05, 0.8],
                "lens_step": 0.01,
                "source_edges": np.linspace(0.001, 1.5, 151).tolist(),
                "lens_redshifts": np.linspace(0.05, 0.8, 76).tolist(),
                "population_weights": "uniform",
                "bootstrap_replicates": 200,
                "bootstrap_seed": 271828,
                "uncertainty": (
                    "Paired whole-sky-block resampling conditional on fixed fits; seeds are "
                    "not independent skies."
                ),
            },
            "feature_sets": c["feature_sets"],
            "seeds": c["seeds"],
            "cohorts": cohorts,
            "pages": c["pages"],
            "definitions": definitions(),
            "input_manifests": provenance,
            "object_examples_exported": 0,
            "catalog_value_reads": 0,
            "attribution": {
                "scope": (
                    "Derived aggregate summaries and original RedshiftLab analysis figures; "
                    "no survey images or object catalog."
                ),
                "transformation": (
                    "Quality cuts, spatial sampling, controlled source selection and frozen "
                    "model/interval/population summaries; not survey prevalence."
                ),
                "desi": "https://data.desi.lbl.gov/doc/acknowledgments/",
                "desi_release": "https://data.desi.lbl.gov/doc/releases/dr1/",
                "legacy": "https://www.legacysurvey.org/acknowledgment/",
                "legacy_release": "https://www.legacysurvey.org/dr9/description/",
                "publication_status": (
                    "Local preview only. Complete publication acknowledgments and project "
                    "licensing/citation review before public deployment."
                ),
            },
            "files": {
                name: {"bytes": (stage / name).stat().st_size, "sha256": sha(stage / name)}
                for name in exported
            },
            "used_inputs": inputs.used,
        }
        public_safe(manifest)
        (stage / "manifest.json").write_bytes(compact(manifest))
        size = sum(p.stat().st_size for p in stage.rglob("*") if p.is_file())
        initial = sum((stage / name).stat().st_size for name in ["manifest.json", "overview.json"])
        if (
            size > c["resources"]["max_export_bytes"]
            or initial > c["resources"]["max_initial_data_bytes"]
        ):
            raise RedshiftLabError(f"Export/initial payload budget reached: {size}/{initial}")
        if replay:
            expected = {str(p.relative_to(out)): sha(p) for p in out.rglob("*") if p.is_file()}
            rebuilt = {str(p.relative_to(stage)): sha(p) for p in stage.rglob("*") if p.is_file()}
            if expected != rebuilt:
                raise RedshiftLabError("Rebuilt aggregate export differs from its frozen output")
            return {
                "status": "verified",
                "files": len(rebuilt),
                "byte_identical": True,
                "replay_directory": str(stage.relative_to(root)),
                "catalog_value_reads": 0,
                "scientific_fits": 0,
                "elapsed_seconds": time.monotonic() - start,
                "runtime": runtime_context(root),
            }
        out.parent.mkdir(parents=True, exist_ok=True)
        stage.rename(out)
        receipt.update(
            status="success",
            output=str(out.relative_to(root)),
            elapsed_seconds=time.monotonic() - start,
            export_bytes=size,
            initial_data_bytes=initial,
            files=len(exported) + 1,
            public_manifest_sha256=sha(out / "manifest.json"),
            runtime=runtime_context(root),
            catalog_value_reads=0,
            scientific_fits=0,
        )
        with (attempts / (c["run_id"] + ("-profile" if profile else "") + "-receipt.json")).open(
            "xb"
        ) as f:
            f.write(json_bytes(receipt))
        return receipt
    except BaseException as exc:
        with contextlib.suppress(Exception):
            (stage / "failure.json").write_bytes(
                json_bytes(
                    {
                        "utc": utc_now(),
                        "type": type(exc).__name__,
                        "message": str(exc),
                        "used_inputs": inputs.used,
                    }
                )
            )
        raise


def verify_export(path):
    path = Path(path)
    m = json.loads((path / "manifest.json").read_text())
    public_safe(m)
    if (
        m.get("evidence_kind") not in KINDS
        or m.get("schema_version") != 1
        or m.get("kind") != "phase09_aggregate_export"
        or m.get("phase") != "09"
        or m.get("object_examples_exported") != 0
        or m.get("catalog_value_reads") != 0
    ):
        raise RedshiftLabError("Unknown evidence kind/schema")
    actual = {str(p.relative_to(path)) for p in path.rglob("*") if p.is_file()}
    if actual != set(m["files"]) | {"manifest.json"}:
        raise RedshiftLabError("Undeclared public payload")
    for name, v in m["files"].items():
        if Path(name).is_absolute() or ".." in Path(name).parts:
            raise RedshiftLabError("Unsafe public file path")
        if Path(name).suffix not in {".json", ".png", ".md"}:
            raise RedshiftLabError("Unexpected public export file type")
        p = path / name
        if p.stat().st_size != v["bytes"] or sha(p) != v["sha256"]:
            raise RedshiftLabError("Export integrity mismatch: " + name)
        if name.endswith(".json"):
            q = json.loads(p.read_text())
            public_safe(q)
        if name.endswith(".json") and not name.startswith("downloads/"):
            if (
                q.get("evidence_kind") != m["evidence_kind"]
                or q.get("export_id") != m["export_id"]
                or q.get("provenance") != m["input_manifests"]
            ):
                raise RedshiftLabError("Mixed evidence kind/export/provenance")
    return {
        "status": "verified",
        "files": len(m["files"]) + 1,
        "evidence_kind": m["evidence_kind"],
        "object_examples_exported": m["object_examples_exported"],
    }
