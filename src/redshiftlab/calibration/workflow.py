"""Shared Phase06 plans, role alignment and immutable evidence helpers."""

import json
import os
import re
import tempfile
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from redshiftlab.errors import RedshiftLabError
from redshiftlab.models.experiment import development_inputs
from redshiftlab.provenance import json_bytes, read_bounded, runtime_context, utc_now
from redshiftlab.splits.bundle import file_hash, load_covariates


def load_plan(path):
    c = json.loads(read_bounded(path, 65536))
    expected = {
        "version",
        "phase",
        "predictor_run_id",
        "calibration_run_id",
        "benchmark",
        "benchmark_manifest_sha256",
        "baseline",
        "baseline_manifest_sha256",
        "density_reference",
        "density_reference_manifest_sha256",
        "feature_sets",
        "seeds",
        "condition",
        "weight_variants",
        "weight_caps",
        "domain",
        "p1",
        "b3",
        "calibration_features",
        "coverage_percent",
        "minimum_group_calibration",
        "cqr_score",
        "impossible_rank",
        "bins",
        "bootstrap_seed",
        "bootstrap_replicates",
        "resources",
    }
    if set(c) != expected or (c["version"], c["phase"]) != (1, "06"):
        raise RedshiftLabError("Expected exact Phase06 plan schema")
    for key in ("predictor_run_id", "calibration_run_id"):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", c[key]):
            raise RedshiftLabError("Invalid phase run ID")
    for key in ("benchmark", "baseline", "density_reference"):
        if (
            Path(c[key]).is_absolute()
            or ".." in Path(c[key]).parts
            or not re.fullmatch(r"[a-f0-9]{64}", c[key + "_manifest_sha256"])
        ):
            raise RedshiftLabError("Unsafe/unpinned Phase06 input")
    if (
        c["feature_sets"] != ["F1", "F0"]
        or c["seeds"] != [17, 43, 101]
        or c["condition"] != "moderate"
        or c["weight_variants"] != ["none", "raw", "cap5", "cap20"]
        or c["weight_caps"] != [5, 20]
        or c["calibration_features"] != "F1"
        or c["coverage_percent"] != [68, 90, 95]
        or c["minimum_group_calibration"] != 200
        or c["cqr_score"] != "nonnegative"
        or c["impossible_rank"] != "unbounded"
        or c["bins"] != 150
    ):
        raise RedshiftLabError("Expanded or changed Phase06 scientific design")
    if (
        c["domain"]["folds"] != 3
        or c["domain"]["balanced_effective_priors"] != [0.5, 0.5]
        or c["p1"]["components"] != 5
        or c["p1"]["support"] != [0.001, 1.5]
        or c["p1"]["scale_bounds"] != [0.005, 0.5]
        or c["b3"]["quantiles"] != [0.025, 0.05, 0.16, 0.5, 0.84, 0.95, 0.975]
    ):
        raise RedshiftLabError("Invalid fixed model/ratio specification")
    expected_domain = {
        "folds",
        "max_iter",
        "max_leaf_nodes",
        "learning_rate",
        "min_samples_leaf",
        "l2_regularization",
        "platt_C",
        "balanced_effective_priors",
    }
    expected_p1 = {
        "components",
        "hidden",
        "support",
        "scale_bounds",
        "batch_rows",
        "max_epochs",
        "patience",
        "min_delta",
        "learning_rate",
        "l2",
        "gradient_norm",
    }
    expected_b3 = {
        "max_iter",
        "max_leaf_nodes",
        "learning_rate",
        "min_samples_leaf",
        "l2_regularization",
        "quantiles",
    }
    if (
        set(c["domain"]) != expected_domain
        or set(c["p1"]) != expected_p1
        or set(c["b3"]) != expected_b3
    ):
        raise RedshiftLabError("Unknown/missing model settings")
    for name in ("domain", "b3"):
        s = c[name]
        if (
            type(s["max_leaf_nodes"]) is not int
            or not 2 <= s["max_leaf_nodes"] <= 31
            or type(s["min_samples_leaf"]) is not int
            or not 2 <= s["min_samples_leaf"] <= 100
            or not 0 < s["learning_rate"] <= 1
            or not 0 <= s["l2_regularization"] <= 100
        ):
            raise RedshiftLabError("Invalid bounded booster settings")
    if (
        not 0 < c["domain"]["platt_C"] <= 100
        or not 0 < c["p1"]["learning_rate"] <= 0.01
        or not 0 <= c["p1"]["l2"] <= 0.01
        or not 0 < c["p1"]["gradient_norm"] <= 10
        or not 0 <= c["p1"]["min_delta"] <= 0.01
        or type(c["p1"]["batch_rows"]) is not int
        or not 1 <= c["p1"]["batch_rows"] <= 256
    ):
        raise RedshiftLabError("Invalid weighted-training/calibration settings")
    for value, upper in (
        (c["p1"]["max_epochs"], 80),
        (c["p1"]["patience"], 10),
        (c["domain"]["max_iter"], 80),
        (c["b3"]["max_iter"], 80),
        (c["bootstrap_replicates"], 1000),
    ):
        if type(value) is not int or not 1 <= value <= upper:
            raise RedshiftLabError("Unbounded compute setting")
    if (
        c["p1"]["patience"] > c["p1"]["max_epochs"]
        or len(c["p1"]["hidden"]) != 2
        or any(type(n) is not int or not 2 <= n <= 64 for n in c["p1"]["hidden"])
    ):
        raise RedshiftLabError("Unbounded neural model")
    limits = {
        "threads": 1,
        "max_process_rss_bytes": 4_000_000_000,
        "max_working_bytes": 5_000_000_000,
        "max_run_seconds": 7200,
        "max_cell_seconds": 1800,
        "max_artifact_bytes": 300_000_000,
    }
    if set(c["resources"]) != set(limits) or any(
        type(c["resources"][k]) is not int or not 0 < c["resources"][k] <= v
        for k, v in limits.items()
    ):
        raise RedshiftLabError("Expanded Phase06 resource bounds")
    return c


def inputs(root, c):
    data = development_inputs(
        root, {**c, "source_condition": "moderate", "source_membership": "selected"}
    )
    a = load_covariates(root / c["benchmark"], "adaptation").to_pydict()
    ids = np.asarray(a.pop("target_id"), np.int64)
    ledger = pq.read_table(
        root / c["benchmark"] / "identities.parquet", columns=["target_id", "sky_group", "role"]
    ).to_pydict()
    groups = {i: g for i, g in zip(ledger["target_id"], ledger["sky_group"], strict=True)}
    data["train"]["groups"] = np.asarray([groups[i] for i in data["train"]["ids"]])
    data["adaptation"] = {
        "ids": ids,
        "measurements": {k: np.asarray(v, float) for k, v in a.items()},
        "groups": np.asarray([groups[i] for i in ids]),
    }
    return data


def score_config(c):
    return {
        "support": c["p1"]["support"],
        "bins": c["bins"],
        "quantiles": c["b3"]["quantiles"],
        "pit_seed": 314159,
    }


def atomic_checkpoint(path, arrays):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            temp = Path(f.name)
            np.savez_compressed(f, **arrays)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def seal(output, root, kind, metadata):
    value = {
        "kind": kind,
        "version": 1,
        "status": "success",
        "phase": "06",
        "created_utc": utc_now(),
        "runtime": runtime_context(root),
        "final_test_state": "closed",
        "network_requests": 0,
        **metadata,
        "files": {
            str(p.relative_to(output)): {"bytes": p.stat().st_size, "sha256": file_hash(p)}
            for p in sorted(output.rglob("*"))
            if p.is_file()
        },
    }
    with (output / "manifest.json").open("xb") as f:
        f.write(json_bytes(value))
    return value


def support_diagnostics(root, c):
    summary = json.loads((root / c["benchmark"] / "selection_summary.json").read_text())
    adapt = pq.read_table(
        root / c["benchmark"] / "design/adaptation.parquet", columns=["r_mag"]
    ).to_pydict()
    design = json.loads((root / c["benchmark"] / "selection_design.json").read_text())
    mag = np.asarray(adapt["r_mag"], float)
    return {
        "known_selection_summaries": summary,
        "adaptation_rows": len(mag),
        "adaptation_in_gap_region": int(np.sum(np.isfinite(mag) & (mag > design["q75"]))),
        "scope": (
            "Severe/gap diagnostic-only; zero probability cannot be repaired by finite weights. "
            "Oracle ESS is not overlap proof."
        ),
    }
