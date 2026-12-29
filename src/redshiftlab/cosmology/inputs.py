"""Hash-pinned validation inputs and the unchanged Phase06 comparison registry."""

import json
import re
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from redshiftlab.cosmology.population import histogram, refined_uniform
from redshiftlab.errors import RedshiftLabError
from redshiftlab.evaluation.density import grid_quantiles
from redshiftlab.features.preprocess import PhotometryPreprocessor
from redshiftlab.models.density import MixtureDensity
from redshiftlab.models.probabilistic import validation_groups, verify_artifacts
from redshiftlab.provenance import read_bounded, verify_bundle
from redshiftlab.splits.bundle import file_hash, load_covariates, load_labels


def read(path):
    return json.loads(path.read_text())


def load_plan(path):
    c = json.loads(read_bounded(path, 65536))
    required = {
        "version",
        "phase",
        "run_id",
        "role",
        "benchmark",
        "benchmark_manifest_sha256",
        "baseline",
        "baseline_manifest_sha256",
        "density_reference",
        "density_reference_manifest_sha256",
        "predictors",
        "predictors_manifest_sha256",
        "calibration",
        "calibration_manifest_sha256",
        "comparison_freeze",
        "comparison_freeze_manifest_sha256",
        "feature_sets",
        "seeds",
        "support",
        "bins",
        "primary_bins",
        "lens_grid",
        "cosmology",
        "quadrature_orders",
        "quadrature_tolerance",
        "mass_tolerance",
        "population_weights",
        "bootstrap_replicates",
        "bootstrap_seed",
        "relative_error",
        "tomography",
        "resources",
    }
    if set(c) != required or (c["version"], c["phase"], c["role"]) != (1, "07", "validation"):
        raise RedshiftLabError("Exact Phase07 validation-only plan required")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", c["run_id"]):
        raise RedshiftLabError("Invalid immutable population run ID")
    for key in (
        "benchmark",
        "baseline",
        "density_reference",
        "predictors",
        "calibration",
        "comparison_freeze",
    ):
        if (
            Path(c[key]).is_absolute()
            or ".." in Path(c[key]).parts
            or not re.fullmatch(r"[a-f0-9]{64}", c[key + "_manifest_sha256"])
        ):
            raise RedshiftLabError("Unsafe or unpinned population input")
    fixed = {
        "feature_sets": ["F1", "F0"],
        "seeds": [17, 43, 101],
        "support": [0.001, 1.5],
        "bins": [150, 300, 600],
        "primary_bins": 150,
        "population_weights": "uniform",
        "cosmology": {"H0_km_s_Mpc": 70.0, "Om0": 0.3, "Tcmb0_K": 0.0},
        "lens_grid": {
            "minimum": 0.05,
            "maximum": 0.8,
            "steps": [0.01, 0.005, 0.0025],
            "primary_step": 0.01,
        },
        "quadrature_orders": [8, 16],
        "quadrature_tolerance": 1e-10,
        "mass_tolerance": 1e-12,
        "relative_error": "deferred",
        "tomography": "deferred",
    }
    if any(c[k] != value for k, value in fixed.items()):
        raise RedshiftLabError("Changed Phase07 scientific/numerical conventions")
    if (
        type(c["bootstrap_replicates"]) is not int
        or not 1 <= c["bootstrap_replicates"] <= 1000
        or type(c["bootstrap_seed"]) is not int
    ):
        raise RedshiftLabError("Unbounded or invalid paired bootstrap")
    limits = {
        "threads": 1,
        "max_process_rss_bytes": 4_000_000_000,
        "max_working_bytes": 5_000_000_000,
        "max_run_seconds": 7200,
        "max_cell_seconds": 1800,
        "max_artifact_bytes": 200_000_000,
    }
    if set(c["resources"]) != set(limits) or any(
        type(c["resources"][k]) is not int or not 0 < c["resources"][k] <= upper
        for k, upper in limits.items()
    ):
        raise RedshiftLabError("Expanded Phase07 resource limits")
    return c


def verify_inputs(root, c):
    for key in ("baseline", "density_reference", "predictors", "calibration"):
        verify_artifacts(root / c[key], c[key + "_manifest_sha256"])
    p = root / c["comparison_freeze"]
    m = verify_bundle(p)
    if (
        file_hash(p / "manifest.json") != c["comparison_freeze_manifest_sha256"]
        or m.get("kind") != "phase06_comparison_freeze"
        or m.get("status") != "frozen"
        or m.get("final_test_state") != "closed"
        or m.get("predictor_manifest_sha256") != c["predictors_manifest_sha256"]
        or m.get("calibration_manifest_sha256") != c["calibration_manifest_sha256"]
    ):
        raise RedshiftLabError("Verified unchanged Phase06 comparison freeze required")
    selected = read(root / c["predictors"] / "selected_weights.json")
    if read(p / "comparison_registry.json")["actual_P1_weighted_selection"] != selected:
        raise RedshiftLabError("Frozen weighted choices differ from predictor run")
    if file_hash(root / c["benchmark"] / "manifest.json") != c["benchmark_manifest_sha256"]:
        raise RedshiftLabError("Frozen benchmark changed")
    return selected


def validation_input(root, c, profile):
    bundle = root / c["benchmark"]
    x = load_covariates(bundle, "validation").to_pydict()
    labels = load_labels(bundle, "validation").to_pydict()
    ids = np.asarray(x.pop("target_id"), np.int64)
    if labels["target_id"] != ids.tolist():
        raise RedshiftLabError("Population validation label/covariate IDs differ")
    ix = (
        np.linspace(0, len(ids) - 1, min(256, len(ids)), dtype=int)
        if profile
        else np.arange(len(ids))
    )
    ledger = pq.read_table(
        bundle / "identities.parquet", columns=["target_id", "sky_group", "role"]
    ).to_pydict()
    gm = {
        i: g
        for i, g, r in zip(ledger["target_id"], ledger["sky_group"], ledger["role"], strict=True)
        if r == "validation"
    }
    groups = validation_groups(root, c, {"validation": {"ids": ids}}, ix)
    if profile:
        groups = {"all": groups["all"]}
    return {
        "all_ids": ids,
        "ids": ids[ix],
        "ix": ix,
        "y": np.asarray(labels["z_spec"], float)[ix],
        "measurements": {k: np.asarray(v, float)[ix] for k, v in x.items()},
        "sky": np.asarray([gm[i] for i in ids[ix]]),
        "groups": groups,
    }


def npz_inputs(path, data):
    with np.load(path, allow_pickle=False) as f:
        np.testing.assert_array_equal(f["target_id"], data["all_ids"])
        return {
            k: (f[k][data["ix"]].copy() if k != "edges" else f[k].copy())
            for k in ("masses", "prediction", "edges")
            if k in f
        }


def estimator_id(d):
    return f"{d['feature_set']}_{d['seed']}_{d['condition']}_{d['method']}_{d['representation']}"


def point_masses(point, edges):
    histogram(point, edges)
    result = np.zeros((len(point), len(edges) - 1))
    j = np.minimum(np.searchsorted(edges, point, side="right") - 1, len(edges) - 2)
    result[np.arange(len(point)), j] = 1
    return result


def estimates(root, c, data, profile):
    """Yield one bounded estimator at a time; every model is loaded for inference only."""
    bins = c["bins"]
    edges = {n: np.linspace(*c["support"], n + 1) for n in bins}
    chosen = read(root / c["predictors"] / "selected_weights.json")
    reference = read(root / c["density_reference"] / "selected.json")
    for feature in c["feature_sets"][:1] if profile else c["feature_sets"]:
        for seed in c["seeds"][:1] if profile else c["seeds"]:
            common = {"feature_set": feature, "seed": seed}
            base = root / c["baseline"] / f"{feature}_{seed}"
            # Four accepted point outputs; no quantile/conformal PDF construction.
            for method in ("B0", "B1", "B2", "B3"):
                p = pq.read_table(base / f"{method}_validation.parquet").to_pydict()
                if p["target_id"] != data["all_ids"].tolist():
                    raise RedshiftLabError("Baseline population IDs differ")
                point = np.asarray(p["prediction"], float)[data["ix"]]
                d = {
                    **common,
                    "condition": "random_control",
                    "method": method,
                    "representation": "point_histogram",
                    "source": str(base.relative_to(root)),
                }
                yield d, {n: point_masses(point, edges[n]) for n in bins}, point
            saved = npz_inputs(
                root / c["density_reference"] / f"{feature}_{seed}/B1_validation.npz", data
            )
            np.testing.assert_array_equal(saved["edges"], edges[150])
            density = {n: refined_uniform(saved["masses"], edges[150], n // 150)[0] for n in bins}
            yield (
                {
                    **common,
                    "condition": "random_control",
                    "method": "B1",
                    "representation": "density_stack",
                    "refinement": "fixed uniform B1 subdivision",
                    "source": str(base.relative_to(root)),
                },
                density,
                None,
            )
            ref = next(q for q in reference if q["feature_set"] == feature and q["seed"] == seed)
            density_base = root / c["density_reference"] / f"{feature}_{seed}"
            variants = [
                (
                    "random_control",
                    "P1",
                    root / c["density_reference"] / ref["model_path"],
                    density_base / "preprocessor.json",
                    density_base / "P1_validation.npz",
                    False,
                )
            ]
            choice = next(q for q in chosen if q["feature_set"] == feature and q["seed"] == seed)
            mod = root / c["predictors"] / f"{feature}_{seed}"
            for variant in ("none", "raw", "cap5", "cap20"):
                saved = mod / (
                    "unweighted_validation.npz"
                    if variant == "none"
                    else "selected_weighted_validation.npz"
                )
                variants.append(
                    (
                        "moderate",
                        "P1_" + variant,
                        mod / variant / "model",
                        mod / "preprocessor.json",
                        saved if variant in {"none", choice["variant"]} else None,
                        variant == choice["variant"],
                    )
                )
            for condition, method, path, pre_path, saved_path, selected in variants:
                model = MixtureDensity.load(path)
                pre = PhotometryPreprocessor.load(pre_path)
                x = pre.transform(data["measurements"], role="validation")
                density = {n: model.predict_distribution(x, edges[n]) for n in bins}
                point = grid_quantiles(density[150], edges[150], [0.5])[:, 0]
                if saved_path is not None:
                    saved = npz_inputs(saved_path, data)
                    np.testing.assert_array_equal(saved["masses"], density[150])
                    np.testing.assert_array_equal(saved["prediction"], point)
                d = {
                    **common,
                    "condition": condition,
                    "method": method,
                    "selected_for_C2": selected,
                    "source": str(path.relative_to(root)),
                    "refinement": "native fixed P1 CDF masses",
                }
                yield {**d, "representation": "density_stack"}, density, None
                points = {}
                for n in bins:
                    points[n] = point_masses(point, edges[n])
                yield {**d, "representation": "point_histogram"}, points, point
            if feature == "F1":
                with np.load(mod / "B3_validation.npz", allow_pickle=False) as f:
                    np.testing.assert_array_equal(f["target_id"], data["all_ids"])
                    point = np.sort(f["raw_quantiles"][data["ix"]], axis=1)[:, 3]
                points = {}
                for n in bins:
                    points[n] = point_masses(point, edges[n])
                yield (
                    {
                        **common,
                        "condition": "moderate",
                        "method": "B3",
                        "representation": "point_histogram",
                        "source": str(mod.relative_to(root)),
                    },
                    points,
                    point,
                )
