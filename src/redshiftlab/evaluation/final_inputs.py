"""The Phase06/07 model, cohort and numerical registry; no fitting interface."""

import json
import re
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from redshiftlab.cosmology.inputs import read, verify_inputs
from redshiftlab.errors import RedshiftLabError
from redshiftlab.features.preprocess import PhotometryPreprocessor
from redshiftlab.models.baselines import Baseline
from redshiftlab.models.density import MixtureDensity
from redshiftlab.provenance import json_bytes, read_bounded, verify_bundle
from redshiftlab.splits.bundle import file_hash


def load_plan(path):
    c = json.loads(read_bounded(path, 65536))
    keys = {
        "version",
        "phase",
        "campaign_id",
        "role",
        "numerical_plan",
        "numerical_freeze",
        "numerical_freeze_manifest_sha256",
        "phase07_acceptance",
        "phase07_acceptance_manifest_sha256",
        "profile_rows",
        "point_bootstrap",
        "pit_seed",
        "coverage_percent",
        "catastrophic_thresholds",
        "group_policy",
        "case_policy",
        "failure_examples_per_model",
        "resources",
    }
    if set(c) != keys or (c["version"], c["phase"], c["role"]) != (1, "08", "test"):
        raise RedshiftLabError("Exact Phase08 final-test plan required")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,35}", c["campaign_id"]):
        raise RedshiftLabError("Invalid immutable final campaign ID")
    for key in ["numerical_freeze", "phase07_acceptance"]:
        if (
            Path(c[key]).is_absolute()
            or ".." in Path(c[key]).parts
            or not re.fullmatch(r"[a-f0-9]{64}", c[key + "_manifest_sha256"])
        ):
            raise RedshiftLabError("Unsafe or unpinned final input")
    if (
        c["profile_rows"] != 256
        or c["coverage_percent"] != [68, 90, 95]
        or c["catastrophic_thresholds"] != [0.15, 0.10]
        or c["pit_seed"] != 314159
        or c["failure_examples_per_model"] != 5
        or c["group_policy"] != "frozen magnitude/missing_wise/photsys"
        or c["case_policy"] != "all frozen models, all caps, all calibrated intervals"
        or c["point_bootstrap"]
        != "exact whole-block resampling, nonlinear metrics before seed averaging"
    ):
        raise RedshiftLabError("Changed locked analysis policy")
    limits = {
        "threads": 1,
        "max_process_rss_bytes": 4_000_000_000,
        "max_working_bytes": 5_000_000_000,
        "max_run_seconds": 7200,
        "max_cell_seconds": 1800,
        "max_artifact_bytes": 600_000_000,
    }
    if set(c["resources"]) != set(limits) or any(
        type(c["resources"][k]) is not int or not 0 < c["resources"][k] <= v
        for k, v in limits.items()
    ):
        raise RedshiftLabError("Expanded final resource budget")
    return c


def verify_locks(root, c):
    n = c["numerical_plan"]
    verify_inputs(root, n)
    for key, kind in [
        ("numerical_freeze", "phase07_numerical_freeze"),
        ("phase07_acceptance", "phase07_acceptance"),
    ]:
        path = root / c[key]
        m = verify_bundle(path)
        if (
            file_hash(path / "manifest.json") != c[key + "_manifest_sha256"]
            or m.get("kind") != kind
        ):
            raise RedshiftLabError("Final comparison/numerical lock changed")
        if m.get("phase") != "07" or m.get("profile_only"):
            raise RedshiftLabError("Corrected non-profile Phase07 gate required")
    if (root / c["numerical_freeze"] / "plan.json").read_bytes() != json_bytes(n):
        raise RedshiftLabError(
            "Phase07 numerical conventions cannot be changed for final evaluation"
        )
    return n


def data_input(root, c, access):
    n = c["numerical_plan"]
    role = "validation" if access.profile else "test"
    x = access.load_x().to_pydict()
    all_ids = np.asarray(x.pop("target_id"), np.int64)
    ix = (
        np.linspace(0, len(all_ids) - 1, min(c["profile_rows"], len(all_ids)), dtype=int)
        if access.profile
        else np.arange(len(all_ids))
    )
    ids = all_ids[ix]
    design = pq.read_table(root / n["benchmark"] / f"design/{role}.parquet").to_pydict()
    if design["target_id"] != all_ids.tolist():
        raise RedshiftLabError("Final cohort ID mismatch")
    groups = {"all": np.ones(len(ids), bool)}
    for key, values in [
        ("magnitude_group", ["r_bright", "r_faint", "invalid_r"]),
        ("missing_wise", [False, True]),
        ("photsys", ["N", "S", "unknown"]),
    ]:
        a = np.asarray(design[key])[ix]
        if not set(a).issubset(set(values)):
            raise RedshiftLabError("Unexpected frozen cohort category")
        for value in values:
            groups[f"{key}:{value}"] = a == value
    ledger = pq.read_table(
        root / n["benchmark"] / "identities.parquet", columns=["target_id", "sky_group", "role"]
    ).to_pydict()
    gm = {
        i: g
        for i, g, r in zip(ledger["target_id"], ledger["sky_group"], ledger["role"], strict=True)
        if r == role
    }
    return {
        "expected_final_rows": sum(r == "test" for r in ledger["role"]),
        "all_ids": all_ids,
        "ids": ids,
        "ix": ix,
        "role": role,
        "groups": groups,
        "sky": np.asarray([gm[i] for i in ids]),
        "magnitude_group": np.asarray(design["magnitude_group"])[ix],
        "r_mag": np.asarray(design["r_mag"], float)[ix],
        "measurements": {k: np.asarray(v, float)[ix] for k, v in x.items()},
    }


def registry(root, c, profile):
    n = c["numerical_plan"]
    refs = read(root / n["density_reference"] / "selected.json")
    chosen = read(root / n["predictors"] / "selected_weights.json")
    result = []
    for feature in n["feature_sets"][:1] if profile else n["feature_sets"]:
        for seed in n["seeds"][:1] if profile else n["seeds"]:
            base = Path(n["baseline"]) / f"{feature}_{seed}"
            common = {
                "feature_set": feature,
                "seed": seed,
                "condition": "random_control",
                "preprocessor_path": str(base / "preprocessor.json"),
                "calibration_variant": "uncalibrated",
            }
            for method in ["B0", "B1", "B2", "B3"]:
                result.append(
                    {**common, "method": method, "model_path": str(base / method), "kind": method}
                )
            q = next(q for q in refs if q["feature_set"] == feature and q["seed"] == seed)
            result.append(
                {
                    **common,
                    "method": "P1",
                    "kind": "P1",
                    "model_path": str(Path(n["density_reference"]) / q["model_path"]),
                    "preprocessor_path": str(
                        Path(n["density_reference"]) / f"{feature}_{seed}/preprocessor.json"
                    ),
                }
            )
            mod = Path(n["predictors"]) / f"{feature}_{seed}"
            choice = next(q for q in chosen if q["feature_set"] == feature and q["seed"] == seed)
            for variant in ["none", "raw", "cap5", "cap20"]:
                result.append(
                    {
                        **common,
                        "condition": "moderate",
                        "method": "P1_" + variant,
                        "kind": "P1",
                        "model_path": str(mod / variant / "model"),
                        "preprocessor_path": str(mod / "preprocessor.json"),
                        "selected_for_C2": variant == choice["variant"],
                    }
                )
            if feature == "F1":
                result.append(
                    {
                        **common,
                        "condition": "moderate",
                        "method": "B3",
                        "kind": "B3",
                        "model_path": str(mod / "B3_moderate"),
                        "preprocessor_path": str(mod / "preprocessor.json"),
                    }
                )
    for d in result:
        d["id"] = f"{d['feature_set']}_{d['seed']}_{d['condition']}_{d['method']}"
    if len(result) != (10 if profile else 57):
        raise RedshiftLabError("Incomplete locked model registry")
    return result


def load_model(root, d):
    pre = PhotometryPreprocessor.load(root / d["preprocessor_path"])
    model = (MixtureDensity if d["kind"] == "P1" else Baseline).load(root / d["model_path"])
    return pre, model
