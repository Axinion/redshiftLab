# Phase 04 — baseline and replication handoff

**Engineering/validation gate passed; stopped for researcher review. Phase05 is not authorized.** The user requested “move to next task” after Phase03; this advanced the project to Phase04 only. The core construction was accepted for baseline development, while the secondary South→North limitation remains unresolved. The [master](../RedshiftLab_Master_Project_Plan.md) is byte-identical. This phase reports development results, with no final-test evaluation or hypothesis confirmation.

## Actual outputs and comparison scope

The frozen [plan](../configs/phase04.json) and [prospective protocol](../research/phase04_protocol.md) precede fresh development-label access in immutable `data/raw/phase04-prospective-freeze`. The [completed run](../artifacts/phase04-baselines-v1/manifest.json) contains42 candidate records,24 selected model artifacts and96 fitted boosters across F1/F0 and seeds17/43/101. The separate [engineering profile](../artifacts/phase04-profile-v1/manifest.json) has four candidates/eight boosters,1000 training objects and256 validation objects across eight blocks. It was used only for resources; no scientific setting changed from its scores.

Each full seed uses the existing Phase03 moderate matched **random control**:20086/19967/19993 training objects. This is the random-source baseline, not a comparison against the biased source. F0/F1 and all four methods share each seed's exact training IDs. Each selected sample fits its own fresh train-only physical/asinh/imputation/scaling state; pilot fitted state is never reused. All methods see the same9017 validation objects/eight NSIDE8 blocks. Calibration5719, test9374 and adaptation3277 labels remain closed; no test covariates enter fitting.

B0 is a median sanity check. B1 supplies150 normalized neighbor-bin masses and a piecewise-uniform median. The [literature method correspondence](../research/phase04_protocol.md) records its verified source, tests and changed DESI inputs/settings; this is a **method replication**, not an original-paper numerical reproduction. B2 supplies a point prediction. B3 supplies seven quantiles with raw crossing diagnostics and ascending rearrangement; it has no PDF. No predictions are silently clipped, no calibrator/ratio/P1 neural model is fitted, and no population/cosmology calculation is performed.

Settings were chosen from the frozen bounded grids on validation only. All six B1 cells chose k64; all B2/B3 cells chose31 leaves from15/31. Boosters use80 iterations, learning rate.08, minimum leaf20,L2=1. No implicit random-object early-stopping split. B1 tunes its prescribed histogram risk, B2 normalized RMSE, B3 mean raw pinball loss; candidate order breaks ties. Settings at the edge of a two-point grid are the best among these candidates, not proven optima. No validation rows are added to training afterwards.

## Measured validation development results

These are arithmetic means across three fitted source realizations, on the same validation objects. Seeds are not independent skies and do not triple N. Point residual is `(prediction-z)/(1+z)`; catastrophic events use the strict `abs(residual)>.15` rule. Full per-seed bias/NMAD/RMSE, .10/.15 catastrophic sensitivity, candidate losses and resources remain in [CSV](../artifacts/phase04-review/validation_metrics.csv), [selected.json](../artifacts/phase04-baselines-v1/selected.json) and [summary](../artifacts/phase04-review/summary.json).

| Features | Model | Mean normalized RMSE | Mean NMAD | Catastrophic fraction >0.15 |
|---|---|---:|---:|---:|
| F1 | B0 | 0.159616 | 0.155753 | 0.325755 |
| F1 | B1 | 0.057968 | 0.044255 | 0.015785 |
| F1 | B2 | 0.049808 | 0.037735 | 0.010203 |
| F1 | B3 | 0.051786 | 0.035738 | 0.011386 |
| F0 | B0 | 0.159616 | 0.155753 | 0.325755 |
| F0 | B1 | 0.061243 | 0.051692 | 0.015637 |
| F0 | B2 | 0.054364 | 0.044108 | 0.011608 |
| F0 | B3 | 0.055285 | 0.043091 | 0.012384 |

All non-naive methods have lower validation normalized RMSE than B0 in every feature/seed cell. This closes the baseline sanity gate. F1 has lower RMSE than paired F0 here, but metrics do not share a universal ranking: B3 F1 has lower NMAD than B2, and B1's mean catastrophic fraction is slightly higher with F1 than F0. These observations do not establish method superiority under selection shift or on final test.

Uncalibrated B3 F1 mean90% coverage is0.878230 with mean width0.201437 in redshift; F0 is0.883184 with width0.217283. Raw crossing occurs for15.13%/10.08% of validation objects on average across F1/F0 seeds, respectively. Coverage/width are computed after the predeclared rearrangement. All68/90/95% diagnostics and raw pinball scores are retained. Undercoverage is an actual development result; it is not hidden by calling the intervals calibrated or turning them into a PDF.

Each feature/seed cell includes a paired200-replicate spatial-block bootstrap of normalized-RMSE difference versus B0, seed271828. These condition on fixed selected fits and reuse the same validation that selected settings, so they are development summaries with selection bias, not independent confirmatory CIs. Eight blocks limit precision; seeds do not add blocks. The figure uses **seed ranges**, not confidence intervals.

![Validation accuracy and all-candidate fitting time](../artifacts/phase04-review/validation_accuracy_runtime.png)

## Implementation, dependencies and preservation

- [models/baselines.py](../src/redshiftlab/models/baselines.py): B0/B1/B2/B3 fit/point/optional-distribution/quantile adapters and JSON/NPZ persistence with `allow_pickle=False`. Numeric HGB tree export agrees with pinned sklearn predictions on every training row; maximum recorded absolute difference is0. Separate synthetic unseen-query comparisons also pass. No untrusted pickle loading.
- [models/experiment.py](../src/redshiftlab/models/experiment.py): strict plan, frozen role loaders, train-only transforms, validation search, read audit/closed-role guard, periodic time/RSS and boundary storage checks, immutable progress/failure evidence, bounded profile, model/prediction/score replay.
- [evaluation/baselines.py](../src/redshiftlab/evaluation/baselines.py): named point metrics, raw/repaired quantile diagnostics, replication risk and paired block summaries. No final-test entrypoint.
- [CLI](../src/redshiftlab/cli.py): `train` defaults to dry-run; `evaluate` is validation replay only and refuses `--role test`; `reproduce` dispatches the completed run. Later-phase commands stay disabled.
- [scientific tests](../tests/science/test_baselines.py), [workflow tests](../tests/integration/test_baseline_workflow.py), updated [CLI tests](../tests/integration/test_cli.py): perfect/known-bias limits, hand-computed neighbors/support, crossing, independent library comparisons, exact IDs>2^53, paired blocks, deterministic synthetic refits, closed-label guards and tamper rejection.
- [acceptance recipe](../research/evidence/phase04/validate.py), [aggregate report recipe](../research/evidence/phase04/report.py), context/protocol/literature/decisions/AI-use logs, this handoff and current README were updated. [Changed-file inventory](../research/evidence/phase04/changed_files.json) records hashes rather than claiming a Git commit.

Actual pinned runtime: Python3.12.9/ARM64/macOS, numpy2.5.5, scipy1.18.1, sklearn1.10.0, pyarrow27.0.0, existing transitive threadpoolctl3.8.0. No dependency was installed or lock changed. CPU one thread, query batches256, no dense all-object distance matrix. Model state and role-bound preprocessing are separate artifacts, tied by fit-ID hashes. Replay depends on the complete preserved benchmark, all acquisition lineage/header/probe/exposure artifacts and the locked environment; a wheel alone is not a dataset release.

All69726 inventoried historical files are byte-identical, including all pilot exclusions, completed frame/benchmark and earlier access/source failures. Private label permissions remain0600. The actual read audit shows closed label files were read for `target_id` alignment only; their redshift values stay closed. Raw physical outcomes never enter the training runner. The guards enforce workflow, not adversarial filesystem isolation.

## Checks, resources and retained check failure

All120 offline tests pass in52.15s. Lint and format pass; locked offline sync checks the existing environment. Wheel/sdist source-byte checks pass and survey data/artifacts/env are excluded at archive root. Aggregate CSV/JSON/PNG regenerated byte-identically. The [acceptance evidence](../research/evidence/phase04/validation.json) verifies all24 model/preprocessor/prediction/score replays, candidate minima, common IDs, closed-role access, old-file preservation and bounds.

One packaging-inspection assertion initially used an overbroad `/data/` substring test, matching the legitimate `src/redshiftlab/data` module. [Failure evidence](../research/evidence/phase04/package_check_failure.json) preserves the predicate and diagnosis; the corrected root-prefix inspection passes. No model/data/source changed to pass it. Initial pre-format lint line-length findings were corrected before live profiling. There were no failed real baseline fits. All earlier acquisition failures remain untouched.

Profile84.66s/234815488bytes peak RSS. Full campaign194.06s/255705088bytes peak RSS; measured all-candidate fitting totals55.31s, with verification/serialization/report overhead included in campaign wall time. At campaign completion the run occupies15849997bytes; working data/artifacts were3026015185logical/3265155072allocated file bytes. Acceptance replay peak RSS is265355264bytes. [Final resource/check evidence](../research/evidence/phase04/checks_final.json) records post-handoff/build storage separately. All stay within4GB process RSS,5GB working storage,250MB new run,30min per cell and2h per run. Signal checks run periodically but a long native call may delay Python signal handling. No paid resource, catalog transfer, new account, commit, publication, deployment or external message.

Master SHA256: `e210ebc023637359504fa2de8342072ea3583e9867154350319799d89ac8ef88`; lock SHA256: `faebec0798b305eb2285269b0def51cf5263382221a57c4e963dfef8a52f69ee`.

Source-tree SHA256: `5ac0d09ffc3a7028ac235698515e404550fa19bab009963e0ec5e4a06a59ca1e`. Baseline manifest SHA256: `042e83cc13504bdb414d6f434e42aeae8a33a10a38479298eb6ab99db1ebaf20`. Benchmark manifest SHA256 remains `f3aacc36f8f5dae5341fa60cfd2dc7961cfd67034c78383fa0a3844240d316af`.

## Reproduction commands and gate

Run from the project root with the preserved data/artifact tree:

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle artifacts/phase04-baselines-v1
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab evaluate --bundle artifacts/phase04-baselines-v1 --role validation
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 REDSHIFTLAB_OFFLINE=1 .venv/bin/python research/evidence/phase04/validate.py
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab train --config configs/phase04.json --dry-run
# Explicit bounded refit: choose an unused run ID, retain all existing outputs.
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab train --config configs/phase04.json --run-id phase04-user-refit-v1 --execute
# Aggregate rebuild into a new output directory (saved validation artifacts only).
MPLCONFIGDIR=.cache/matplotlib .venv/bin/python research/evidence/phase04/report.py --output artifacts/phase04-user-report-v1
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib .venv/bin/python -m pytest -q
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests
UV_CACHE_DIR=.cache/uv UV_PYTHON_DOWNLOADS=never uv sync --locked --offline
```

Prediction/score replay and independent synthetic deterministic refits were executed. A second full real six-cell refit was not run; the explicit command above is available, not a fabricated executed result. Both real run IDs and the profile are immutable.

Known scientific limitations persist: convenience sampling/unknown acquisition probabilities, BGS/LRG reference restriction, approximate fixed dust/error treatment, label errors, residual spatial dependence and conditional shift. This is internal spatial validation, not an independent survey or full-sky/lensing-source accuracy claim. The secondary South→North setup still has North validation0 and North adaptation one block, and remains unrun. Biased-source, severe/gap, weighted, calibrated, probabilistic-neural and cosmology comparisons are later authorized phases. No scientific hypothesis is confirmed by this development sanity gate.

**Phase04 acceptance evidence is complete and ready for researcher review. Stop here. Await a separate Phase05 authorization.**
