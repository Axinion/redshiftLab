import json
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from redshiftlab.errors import PhaseBoundaryError, RedshiftLabError
from redshiftlab.models.experiment import (
    closed_role_guard,
    load_plan,
    reproduce_baselines,
    run_baselines,
)
from redshiftlab.provenance import digest, json_bytes

ROOT = Path(__file__).resolve().parents[2]


def test_offline_baseline_workflow_train_only_and_deterministic_refit(tmp_path, monkeypatch):
    """Synthetic method/leakage check; survey lineage is covered by the split integration test."""
    rng = np.random.default_rng(60)
    tables = {}
    for role, n, offset in (("train", 96, 1), ("validation", 48, 1000)):
        flux = rng.uniform(2, 20, size=n)
        ids = list(range(9007199254740993 + offset, 9007199254740993 + offset + n))
        columns = {"target_id": pa.array(ids, type=pa.int64())}
        for b in ("g", "r", "z", "w1", "w2"):
            columns.update(
                {f"flux_{b}": flux, f"ivar_{b}": np.ones(n), f"mw_transmission_{b}": np.ones(n)}
            )
        tables[role] = (
            pa.table(columns),
            pa.table({"target_id": ids, "z_spec": 0.05 + 0.03 * flux}),
        )
    accessed = []

    def x_loader(bundle, role):
        assert role in {"train", "validation"}
        accessed.append((role, "covariates"))
        return tables[role][0]

    def y_loader(bundle, role):
        assert role in {"train", "validation"}
        accessed.append((role, "labels"))
        return tables[role][1]

    monkeypatch.setattr("redshiftlab.models.experiment.load_covariates", x_loader)
    monkeypatch.setattr("redshiftlab.models.experiment.load_labels", y_loader)
    benchmark = tmp_path / "data/benchmarks/synthetic"
    (benchmark / "selections").mkdir(parents=True)
    (benchmark / "manifest.json").write_text("{}\n")
    pq.write_table(
        pa.table(
            {
                "target_id": tables["validation"][0]["target_id"],
                "sky_group": np.arange(48) % 4,
                "role": ["validation"] * 48,
            }
        ),
        benchmark / "identities.parquet",
    )
    for seed in (17, 43, 101):
        pq.write_table(
            pa.table(
                {
                    "target_id": tables["train"][0]["target_id"],
                    "matched_control": np.arange(96) % 3 != seed % 3,
                }
            ),
            benchmark / f"selections/train_moderate_{seed}.parquet",
        )
    c = json.loads((ROOT / "configs/phase04.json").read_text())
    c.update(
        benchmark="data/benchmarks/synthetic",
        max_iter=2,
        benchmark_manifest_sha256=digest((benchmark / "manifest.json").read_bytes()),
        knn_candidates=[2, 4],
        leaf_candidates=[3, 5],
        bootstrap_replicates=3,
    )
    config = tmp_path / "config.json"
    config.write_bytes(json_bytes(c))
    dry = run_baselines(config, tmp_path)
    assert dry["status"] == "dry_run" and not (tmp_path / "artifacts").exists()
    result = run_baselines(config, tmp_path, execute=True)
    bundle = Path(result["bundle"])
    assert result["selected_models"] == 24 and result["candidates"] == 42
    assert reproduce_baselines(bundle, tmp_path)["status"] == "verified"
    repeat = Path(
        run_baselines(config, tmp_path, execute=True, run_id="synthetic-repeat")["bundle"]
    )
    for p in bundle.rglob("*_validation.parquet"):
        assert p.read_bytes() == (repeat / p.relative_to(bundle)).read_bytes()
    assert accessed and {role for role, _ in accessed} == {"train", "validation"}
    # An attempted closed-label read is rejected before PyArrow opens a file.
    for role in ("test", "adaptation", "calibration"):
        with closed_role_guard([]), pytest.raises(PhaseBoundaryError):
            pq.read_table(benchmark / f"private/labels_{role}.parquet")
    with closed_role_guard([]), pytest.raises(PhaseBoundaryError):
        pq.read_table(benchmark / "covariates/test.parquet")
    original = (bundle / "selected.json").read_bytes()
    (bundle / "selected.json").write_bytes(original + b" ")
    with pytest.raises(RedshiftLabError, match="integrity"):
        reproduce_baselines(bundle, tmp_path)


def test_baseline_plan_rejects_scope_and_resource_expansion(tmp_path):
    original = json.loads((ROOT / "configs/phase04.json").read_text())
    for change in (
        {"benchmark": "../escape"},
        {"seeds": [1]},
        {"max_iter": 200},
        {"source_membership": "test"},
        {"feature_sets": ["F2"]},
        {"knn_candidates": [2, 4, 8]},
        {"quantiles": [0.05, 0.95]},
        {"resources": {**original["resources"], "threads": 2}},
    ):
        c = {**original, **change}
        p = tmp_path / "invalid.json"
        p.write_bytes(json_bytes(c))
        with pytest.raises(RedshiftLabError):
            load_plan(p)
