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
    # Phase05 consumes the same frozen role loaders and selected B1/B3 artifacts.
    from redshiftlab.models.probabilistic import reproduce_probabilistic, run_probabilistic

    (benchmark / "design").mkdir()
    pq.write_table(
        pa.table(
            {
                "target_id": tables["validation"][0]["target_id"],
                "magnitude_group": ["r_bright"] * 24 + ["r_faint"] * 24,
                "missing_wise": [False] * 48,
                "photsys": ["S"] * 48,
            }
        ),
        benchmark / "design/validation.parquet",
    )
    density = json.loads((ROOT / "configs/phase05.json").read_text())
    density.update(
        benchmark=c["benchmark"],
        benchmark_manifest_sha256=c["benchmark_manifest_sha256"],
        baseline="artifacts/phase04-baselines-v1",
        baseline_manifest_sha256=digest((bundle / "manifest.json").read_bytes()),
        hidden=[4, 4],
        max_epochs=2,
        patience=1,
        bootstrap_replicates=3,
    )
    dp = tmp_path / "density.json"
    dp.write_bytes(json_bytes(density))
    assert run_probabilistic(dp, tmp_path)["status"] == "dry_run"
    density_run = run_probabilistic(dp, tmp_path, execute=True)
    assert density_run["selected_models"] == 6 and density_run["candidates"] == 12
    assert reproduce_probabilistic(Path(density_run["bundle"]), tmp_path)["status"] == "verified"
    # A diagnostic descendant must reuse all weights/checkpoints and never call fit.
    from datetime import UTC, datetime, timedelta

    from redshiftlab.models.density import MixtureDensity
    from redshiftlab.models.probabilistic import repair_density_diagnostics

    now = datetime.now(UTC)
    repair = {
        "version": 1,
        "phase": "05",
        "kind": "diagnostic_roundoff_replay",
        "run_id": "phase05-synthetic-repaired",
        "parent": "artifacts/phase05-density-v1",
        "parent_manifest_sha256": digest(
            (Path(density_run["bundle"]) / "manifest.json").read_bytes()
        ),
        "original_start_utc": now.isoformat(),
        "original_deadline_utc": (now + timedelta(minutes=10)).isoformat(),
        "max_campaign_artifact_bytes": 250_000_000,
    }
    rp = tmp_path / "repair.json"
    rp.write_bytes(json_bytes(repair))
    with monkeypatch.context() as guard:

        def forbidden_fit(*args, **kwargs):
            raise AssertionError("Diagnostic repair must not refit")

        guard.setattr(MixtureDensity, "fit", forbidden_fit)
        descendant = repair_density_diagnostics(rp, tmp_path, execute=True)
    assert descendant["training_performed"] is False
    assert reproduce_probabilistic(Path(descendant["bundle"]), tmp_path)["status"] == "verified"
    assert accessed and {role for role, _ in accessed} == {"train", "validation"}
    _phase06_synthetic(tmp_path, monkeypatch, tables, bundle, Path(descendant["bundle"]))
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


def _phase06_synthetic(root, monkeypatch, tables, baseline, density):
    """Synthetic bounded end-to-end calibration/mitigation and replay; no survey findings."""
    from redshiftlab.calibration.fit import run_calibration
    from redshiftlab.calibration.mitigation import run_predictors
    from redshiftlab.calibration.ratios import DomainRatio
    from redshiftlab.calibration.reproduce import reproduce_calibration, reproduce_predictors
    from redshiftlab.models.baselines import Baseline
    from redshiftlab.models.density import MixtureDensity

    benchmark = root / "data/benchmarks/synthetic"
    (benchmark / "private").mkdir()
    rng = np.random.default_rng(901)
    for role, n, offset in (("adaptation", 90, 3000), ("calibration", 60, 6000)):
        flux = rng.uniform(2, 20, size=n)
        ids = list(range(9007199254740993 + offset, 9007199254740993 + offset + n))
        cols = {"target_id": ids}
        for b in ("g", "r", "z", "w1", "w2"):
            cols.update(
                {f"flux_{b}": flux, f"ivar_{b}": np.ones(n), f"mw_transmission_{b}": np.ones(n)}
            )
        tables[role] = (pa.table(cols), pa.table({"target_id": ids, "z_spec": 0.05 + 0.03 * flux}))
    pq.write_table(tables["calibration"][1], benchmark / "private/labels_calibration.parquet")
    identities = []
    for role, blocks, offset in (
        ("train", 6, 0),
        ("validation", 4, 10),
        ("adaptation", 3, 20),
        ("calibration", 5, 30),
    ):
        n = len(tables[role][0])
        identities.append(
            pa.table(
                {
                    "target_id": tables[role][0]["target_id"],
                    "sky_group": offset + np.arange(n) % blocks,
                    "role": [role] * n,
                }
            )
        )
        if role != "train":
            pq.write_table(
                pa.table(
                    {
                        "target_id": tables[role][0]["target_id"],
                        "magnitude_group": ["r_bright"] * (n // 2) + ["r_faint"] * (n - n // 2),
                        "missing_wise": [False] * n,
                        "photsys": ["S"] * n,
                        "r_mag": np.linspace(19, 23, n),
                    }
                ),
                benchmark / f"design/{role}.parquet",
            )
    pq.write_table(pa.concat_tables(identities), benchmark / "identities.parquet")
    for role in ("train", "calibration"):
        n = len(tables[role][0])
        for seed in (17, 43, 101):
            keep = np.arange(n) % 3 != seed % 3
            pq.write_table(
                pa.table(
                    {
                        "target_id": tables[role][0]["target_id"],
                        "selected": keep,
                        "matched_control": np.roll(keep, 1),
                        "acceptance_probability": np.full(n, 2 / 3),
                    }
                ),
                benchmark / f"selections/{role}_moderate_{seed}.parquet",
            )
    (benchmark / "selection_summary.json").write_text('{"synthetic_only":true}')
    (benchmark / "selection_design.json").write_text('{"q75":22.0}')
    monkeypatch.setattr(
        "redshiftlab.calibration.workflow.load_covariates", lambda b, r: tables[r][0]
    )
    monkeypatch.setattr("redshiftlab.calibration.fit.load_covariates", lambda b, r: tables[r][0])
    monkeypatch.setattr(
        "redshiftlab.calibration.reproduce.load_covariates", lambda b, r: tables[r][0]
    )

    def assessment_labels(bundle, role):
        assert role == "validation"
        return tables[role][1]

    monkeypatch.setattr("redshiftlab.calibration.fit.load_labels", assessment_labels)
    monkeypatch.setattr("redshiftlab.calibration.reproduce.load_labels", assessment_labels)
    c = json.loads((ROOT / "configs/phase06.json").read_text())
    c.update(
        benchmark="data/benchmarks/synthetic",
        benchmark_manifest_sha256=digest((benchmark / "manifest.json").read_bytes()),
        baseline=str(baseline.relative_to(root)),
        baseline_manifest_sha256=digest((baseline / "manifest.json").read_bytes()),
        density_reference=str(density.relative_to(root)),
        density_reference_manifest_sha256=digest((density / "manifest.json").read_bytes()),
        bootstrap_replicates=3,
    )
    c["p1"].update(hidden=[4, 4], max_epochs=2, patience=1)
    c["domain"].update(max_iter=2, max_leaf_nodes=3, min_samples_leaf=2)
    c["b3"].update(max_iter=2, max_leaf_nodes=3, min_samples_leaf=2)
    config = root / "phase06.json"
    config.write_bytes(json_bytes(c))
    assert run_predictors(config, root)["status"] == "dry_run"
    assert run_calibration(config, root)["status"] == "dry_run"
    with pytest.raises(FileNotFoundError):
        run_calibration(config, root, execute=True)
    stage_a = run_predictors(config, root, execute=True)
    assert stage_a["P1_fits"] == 24 and stage_a["calibration_labels"] == "closed"
    stage_b = run_calibration(config, root, execute=True)
    assert stage_b["calibrators"] == 15 and stage_b["validation_records"] == 21
    with monkeypatch.context() as guard:

        def no_refit(*args, **kwargs):
            raise AssertionError("Replay must never refit predictors or ratios")

        for cls in (Baseline, MixtureDensity, DomainRatio):
            guard.setattr(cls, "fit", no_refit)
        assert reproduce_predictors(Path(stage_a["bundle"]), root)["P1_states_replayed"] == 24
        assert reproduce_calibration(Path(stage_b["bundle"]), root)["calibrators_replayed"] == 15
    audit = json.loads((Path(stage_b["bundle"]) / "access_audit.json").read_text())
    assert audit[0]["event"] == "predictor_freeze_verified"
    assert audit[1]["role"] == "calibration" and audit[1]["calibration_fit_scope"]
    assert audit[2]["event"] == "calibration_thresholds_frozen"
    _phase07_synthetic(
        root,
        monkeypatch,
        tables,
        benchmark,
        baseline,
        density,
        Path(stage_a["bundle"]),
        Path(stage_b["bundle"]),
    )


def _phase07_synthetic(root, monkeypatch, tables, benchmark, baseline, density, stage_a, stage_b):
    """Real population code on synthetic files: fixed comparisons, validation only, zero fits."""
    from redshiftlab.calibration.intervals import IntervalCalibrator
    from redshiftlab.calibration.ratios import DomainRatio
    from redshiftlab.cosmology.workflow import reproduce_population, run_population
    from redshiftlab.models.baselines import Baseline
    from redshiftlab.models.density import MixtureDensity

    pq.write_table(tables["validation"][1], benchmark / "private/labels_validation.parquet")

    def x_loader(bundle, role):
        assert role == "validation"
        return tables[role][0]

    def y_loader(bundle, role):
        assert role == "validation"
        return pq.read_table(
            benchmark / "private/labels_validation.parquet", columns=["target_id", "z_spec"]
        )

    monkeypatch.setattr("redshiftlab.cosmology.inputs.load_covariates", x_loader)
    monkeypatch.setattr("redshiftlab.cosmology.inputs.load_labels", y_loader)
    c = json.loads((ROOT / "configs/phase07.json").read_text())
    final = root / "data/raw" / (stage_b.name + "-comparison")
    for name, path in [
        ("benchmark", benchmark),
        ("baseline", baseline),
        ("density_reference", density),
        ("predictors", stage_a),
        ("calibration", stage_b),
        ("comparison_freeze", final),
    ]:
        c[name] = str(path.relative_to(root))
        c[name + "_manifest_sha256"] = digest((path / "manifest.json").read_bytes())
    c["bootstrap_replicates"] = 3
    config = root / "phase07.json"
    config.write_bytes(json_bytes(c))
    assert run_population(config, root)["status"] == "dry_run"
    with monkeypatch.context() as guard:

        def no_fit(*args, **kwargs):
            raise AssertionError("Population integration/replay must never fit")

        for cls in (
            Baseline,
            MixtureDensity,
            DomainRatio,
            IntervalCalibrator,
        ):
            guard.setattr(cls, "fit", no_fit)
        result = run_population(config, root, execute=True)
        assert result["estimators"] == 93 and result["training_performed"] is False
        assert json.loads((Path(result["bundle"]) / "manifest.json").read_text())["phase"] == "07"
        replay = reproduce_population(Path(result["bundle"]), root)
        assert replay["estimators_replayed"] == 93 and replay["labels_used"] == ["validation"]
        profile = run_population(
            config, root, execute=True, profile=True, run_id="phase07-profile-synthetic"
        )
        assert profile["estimators"] == 16 and profile["profile_only"]
        assert json.loads((Path(profile["bundle"]) / "manifest.json").read_text())["phase"] == "07"
        assert reproduce_population(Path(profile["bundle"]), root)["estimators_replayed"] == 16
    out = Path(result["bundle"])
    audit = json.loads((out / "access_audit.json").read_text())
    assert len(audit) == 1 and audit[0]["role"] == "validation"
    assert any(r["status"] == "empty" for r in json.loads((out / "aggregate.json").read_text()))
    for file in ("statistics.npz", "curves.npz", "bootstrap.npz"):
        assert len(list(out.glob("*/" + file))) == 93
    _phase08_synthetic(root, monkeypatch, tables, benchmark, out, c)


def _phase08_synthetic(root, monkeypatch, tables, benchmark, phase07, numerical):
    """All real final code on synthetic roles: no fits, immutable order, exact replay."""
    from redshiftlab.calibration.intervals import IntervalCalibrator
    from redshiftlab.calibration.ratios import DomainRatio
    from redshiftlab.evaluation.final_access import FinalAccess
    from redshiftlab.evaluation.final_workflow import preflight, replay_final, run_final
    from redshiftlab.features.preprocess import PhotometryPreprocessor
    from redshiftlab.models.baselines import Baseline
    from redshiftlab.models.density import MixtureDensity
    from redshiftlab.provenance import create_bundle, runtime_context

    (benchmark / "covariates").mkdir(exist_ok=True)
    for role in ["validation", "test"]:
        x = tables["validation"][0]
        ids = np.array(x["target_id"]).astype(np.int64) + (10000 if role == "test" else 0)
        x = x.set_column(0, "target_id", pa.array(ids))
        pq.write_table(x, benchmark / f"covariates/{role}.parquet")
        pq.write_table(
            pa.table({"target_id": ids, "z_spec": np.array(tables["validation"][1]["z_spec"])}),
            benchmark / f"private/labels_{role}.parquet",
        )
        design = pq.read_table(benchmark / "design/validation.parquet")
        design = design.set_column(0, "target_id", pa.array(ids))
        pq.write_table(design, benchmark / f"design/{role}.parquet")
    ledger = pq.read_table(benchmark / "identities.parquet")
    test_ledger = pa.table(
        {"target_id": ids, "sky_group": 40 + np.arange(len(ids)) % 4, "role": ["test"] * len(ids)}
    )
    pq.write_table(pa.concat_tables([ledger, test_ledger]), benchmark / "identities.parquet")
    monkeypatch.setattr("redshiftlab.evaluation.final_access.verify_benchmark", lambda p: None)
    acceptance = create_bundle(
        root,
        "phase07-synthetic-acceptance",
        {"result.json": b"{}"},
        {"kind": "phase07_acceptance", "phase": "07", "status": "passed", "profile_only": False},
    )
    c = json.loads((ROOT / "configs/phase08.json").read_text())
    c["campaign_id"] = "phase08-synthetic"
    c["numerical_plan"] = numerical
    freeze = root / "data/raw" / (numerical["run_id"] + "-numerics")
    for key, path in [("numerical_freeze", freeze), ("phase07_acceptance", acceptance)]:
        c[key] = str(path.relative_to(root))
        c[key + "_manifest_sha256"] = digest((path / "manifest.json").read_bytes())
    config = root / "phase08.json"
    config.write_bytes(json_bytes(c))
    (root / "research").mkdir(exist_ok=True)
    (root / "research/phase08_protocol.md").write_bytes(
        (ROOT / "research/phase08_protocol.md").read_bytes()
    )
    with FinalAccess(root, c) as access:
        assert (
            pq.read_table(benchmark / "design/test.parquet", columns=["target_id"]).num_rows == 48
        )
        with pytest.raises(PhaseBoundaryError):
            pq.read_table(benchmark / "design/test.parquet")
        for role in ["test", "calibration", "adaptation", "train"]:
            with pytest.raises(PhaseBoundaryError):
                pq.read_table(benchmark / f"private/labels_{role}.parquet")
        with pytest.raises(PhaseBoundaryError):
            access.load_y()
        with pytest.raises(PhaseBoundaryError):
            pq.read_table(benchmark / "covariates/test.parquet")
    assert run_final(config, root)["final_test_state"] == "closed"
    with pytest.raises(FileNotFoundError):
        run_final(config, root, execute=True)
    with monkeypatch.context() as guard:

        def no_fit(*args, **kwargs):
            raise AssertionError("Final execution/replay must never fit")

        for cls in [
            Baseline,
            MixtureDensity,
            DomainRatio,
            IntervalCalibrator,
            PhotometryPreprocessor,
        ]:
            guard.setattr(cls, "fit", no_fit)
        result = run_final(config, root, execute=True, profile=True)
        assert result["records"] == 15 and result["population_estimators"] == 16
        assert replay_final(Path(result["bundle"]), root)["additional_test_value_reads"] == 0
        evidence = root / "tests.json"
        evidence.write_bytes(
            json_bytes(
                {
                    "status": "passed",
                    "source_tree_sha256": runtime_context(root)["source_tree_sha256"],
                }
            )
        )
        preflight(config, root, evidence)
        changed = {**c, "pit_seed": 1}
        bad = root / "bad-final.json"
        bad.write_bytes(json_bytes(changed))
        with pytest.raises(RedshiftLabError):
            run_final(bad, root, execute=True)
        result = run_final(config, root, execute=True)
        assert result["records"] == 72 and result["population_estimators"] == 93
        out = Path(result["bundle"])
        m = json.loads((out / "manifest.json").read_text())
        assert m["phase"] == "08" and m["labels_used"] == ["test"] and not m["profile_only"]
        events = json.loads((out / "access_audit.json").read_text())
        exposed = [
            e for e in events if e.get("kind") == "labels" and e.get("columns") != ["target_id"]
        ]
        assert len(exposed) == 1 and exposed[0]["role"] == "test" and exposed[0]["label_scope"]
        marker = next(e for e in events if e.get("event") == "predictions_verified_before_labels")
        assert marker["utc"] < exposed[0]["utc"]
        replay = replay_final(out, root)
        assert replay["models_replayed"] == 57 and replay["population_estimators_replayed"] == 93
        with pytest.raises(FileExistsError):
            run_final(config, root, execute=True)
        damaged = {**c, "numerical_plan": {**numerical, "bootstrap_seed": 2}}
        bad.write_bytes(json_bytes(damaged))
        with pytest.raises(RedshiftLabError):
            run_final(bad, root, execute=True)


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


def test_density_plan_rejects_closed_roles_and_expansion(tmp_path):
    from redshiftlab.models.probabilistic import load_density_plan

    original = json.loads((ROOT / "configs/phase05.json").read_text())
    for change in (
        {"source_membership": "test"},
        {"support": [0, 2]},
        {"max_epochs": 1000},
        {"component_candidates": [3, 5, 10]},
        {"baseline": "../escape"},
        {"hidden": [1024, 1024]},
    ):
        p = tmp_path / "bad-density.json"
        p.write_bytes(json_bytes({**original, **change}))
        with pytest.raises(RedshiftLabError):
            load_density_plan(p)
