# Phase05 — probabilistic inference and validation handoff

**Phase05 acceptance checks pass; stopped for researcher review. Phase06 is not authorized.** The researcher explicitly approved Phase04 and requested probabilistic inference/validation while preserving frozen splits and the closed final test. This phase has no calibration, weighting, population/cosmology, final-test analysis or Git publication. The [master](../RedshiftLab_Master_Project_Plan.md) and dependency lock are unchanged.

## Scope, source and real outputs

The original [plan](../configs/phase05.json) and [prospective protocol](../research/phase05_protocol.md) were sealed before real P1 fitting. P1 is a compact64/64 tanh mixture-density MLP with three/five-component candidates, implemented with existing NumPy/SciPy on one CPU thread. Every Gaussian component is explicitly truncated and normalized on[0.001,1.5] in the fitted likelihood and predictions. Sigmoid component centers stay within support and scales within[.005,.5]. These are numerical/model-flexibility constraints, not physical galaxy populations or astrophysical error floors. Component count is not a guaranteed mode count.

The [probability note](probability.md) records formulas, normalizer gradients, mass/density units, CRPS integration, PIT conventions, tails and limitations. [Source verification](../research/evidence/phase05/source_verification.json) and [reading limits](../research/evidence/phase05/source_reading_limits.json) distinguish the verified Bishop1994 primary record/SciPy documentation from the garbled PDF extraction. No original-paper numerical result, novel estimator or full-paper reading is claimed.

Twelve real candidates were fitted across F1/F0 and seeds17/43/101. All use the same Phase04 moderate **matched random controls**,20086/19967/19993 selected training rows, with their own train-only physical/asinh/imputation/scaling state. All share9017 validation objects/eight NSIDE8 blocks. This is a random-source density baseline, not a biased-source mitigation experiment. Model labels never come from raw-frame records, calibration, adaptation or test. No pilot transform is reused. All pilot exact-key and37-cell exclusions remain frozen in the benchmark.

Adam uses lr.001,beta1.9,beta2.999,optimizer eps1e-8,L2=1e-5, batch256 and gradient norm cap5. Training runs at most80 epochs, patience10/min_delta1e-4 on validation native NLL, restoring the actual best-NLL epoch. Candidate selection uses common-grid validation CRPS. No validation row is added to training. All candidate histories and best-epoch checkpoints remain archived.

| Features | Seed | Components | Best epoch | Epochs run |
|---|---:|---:|---:|---:|
| F1 | 17 | 5 | 69 | 79 |
| F1 | 43 | 5 | 78 | 80 |
| F1 | 101 | 5 | 80 | 80 |
| F0 | 17 | 5 | 79 | 80 |
| F0 | 43 | 5 | 73 | 80 |
| F0 | 101 | 5 | 77 | 80 |

All six selected models use five components; this is the best of two prespecified candidates, not proof of optimality. Several fits reach the epoch cap, so further optimization might change their quality. No candidate grid or epoch budget was expanded after seeing scores. Validation serves both stopping/selection and diagnostic reporting; these are development findings.

## Retained numerical failure and no-refit correction

The first complete run is [phase05-density-v1](../artifacts/phase05-density-v1/manifest.json). The subsequent acceptance check found one missing PIT histogram observation in the **nonselected F0/seed101/three-component candidate**. Floating cumulative probability was slightly above1 and fell outside histogram edges. Density normalization, trained states, CRPS/NLL and selected models were unaffected. The original run, first report/package, failed recipe/log and pre-correction source are retained, including immutable `data/raw/phase05-pit-roundoff-failure`.

The prospective [repair plan](../configs/phase05_diagnostic_repair.json), [v2 density config](../configs/phase05_v2.json) and `phase05-diagnostic-repair-freeze` declare a1e-12 unit-range tolerance: reject larger CDF violations; project only roundoff-sized excursions to[0,1], exporting repair masks/counts. This is not bin-mass rescaling, probability smoothing, label clipping or interval calibration. The [repair recipe](../research/evidence/phase05/repair.py) reused every model/checkpoint/fit-ID byte, did no fitting or reselection, and required every non-PIT scientific metric to remain exact. An integration test explicitly forbids fit during repair.

The corrected [phase05-density-v2](../artifacts/phase05-density-v2/manifest.json) descends from the unchanged v1 manifest. All12 candidate histograms now retain9017 observations. Exactly one candidate/grid-PIT repair is recorded; no selected-model/native-PIT repair was needed. The original00:54:42.700526–02:54:42.700526UTC campaign window on2026-12-29 and cumulative250MB artifact limit were retained. Both generations count against it; there was no budget/deadline reset.

## Validation diagnostics — measured, not final-test findings

Entries are means of three seeds on the **same**9017 validation objects. Seeds do not triple N or sky blocks. CRPS/width are in redshift units. Common scores use the150-bin piecewise-uniform representation. PDF-invalid B0/B2/B3 are excluded from density rankings; B3 remains an interval-only comparator.

| Features | Density | Mean CRPS | Common density NLL | 90% coverage | Mean90% width |
|---|---|---:|---:|---:|---:|
| F1 | P1 | 0.027173 | -1.784593 | 0.899560 | 0.152387 |
| F1 | B1 | 0.040104 | ∞ (zero observed-bin mass) | 0.914975 | 0.240508 |
| F0 | P1 | 0.034373 | -1.537349 | 0.899338 | 0.191237 |
| F0 | B1 | 0.043732 | ∞ (zero observed-bin mass) | 0.901889 | 0.251264 |

Selected P1 models have lower validation CRPS than the frozen B1 comparator here. Their near90% marginal coverage is not a calibration procedure or conditional-coverage guarantee. B1 was previously selected with histogram risk, whereas P1 candidates were selected on CRPS; this asymmetric selection criterion and validation reuse limit any ranking claim. No claim of performance under selection shift, in an independent survey, on final test or in cosmology follows.

P1 native continuous mean NLL is−1.790620(F1)/−1.541502(F0), separately named from common-grid NLL. Negative density NLL is valid because a density can exceed one. B1 assigns zero mass to some observed bins: its infinite NLL is retained, not fixed with an epsilon. Zero-mass seed-observation occurrences total3603(F1)/3993(F0), counting repeated seeds rather than unique galaxies. All objects remain in CRPS/coverage evaluation. No failed/null metric is replaced by zero.

All68/90/95% quantiles/coverage/width, point median bias/NMAD/RMSE, common/native NLL, continuous-grid/native PIT, separately randomized discrete PIT, sharpness, boundary masses and numerical repair counts are in [selected records](../artifacts/phase05-density-v2/selected.json), [CSV](../artifacts/phase05-review-v2/validation_metrics.csv), [summary](../artifacts/phase05-review-v2/summary.json), and per-cell NPZ/JSON. P1 native CDF inversion and common-grid quantiles have no crossing; B3 retains its original raw-crossing/rearrangement diagnostics and is never turned into a PDF.

Predeclared magnitude, missing-WISE and PHOTSYS group files include every category, counts, blocks and explicit empty statuses. For example, missing-WISE validation has194 objects; F1 P1 mean90% coverage is approximately.8797 there, despite global.8996. Bright/faint groups have4437/4580 objects. The North validation group is empty, so there is no North performance claim. Sparse-group intervals are flagged when fewer than two blocks exist; no group calibration was fitted. The South→North comparison remains deferred with one North adaptation block.

Paired200-replicate validation-block summaries use seed271828. Pooled CRPS differences average the three fitted seeds **per object first**, then resample the same eight blocks; no object-iid bootstrap or independent-seed multiplication. These condition on selected fits and omit training, selection and survey/systematic uncertainty. They reuse tuning data, so they are not confirmatory final intervals. Per-seed/group summaries remain available rather than only a pooled favorable number.

![Validation density and quantile diagnostics](../artifacts/phase05-review-v2/validation_density_diagnostics.png)

The primary150 grid stays unchanged. P1 mean CRPS at150/300/600 bins is.02717259/.02717124/.02717102(F1) and.03437270/.03437279/.03437288(F0). NLL and quantile refinement deltas for P1 and the same B1 neighbors are retained for every cell. This quantifies numerical sensitivity; it does not establish all future population/geometric convergence. No B1 refit or k retuning occurred.

## Architecture, checks and resources

- [models/density.py](../src/redshiftlab/models/density.py): normalized truncated-mixture MLP, analytic backpropagation, deterministic Adam/early stopping, exact bin masses, native likelihood/CDF/quantiles and non-executable JSON/NPZ persistence.
- [evaluation/density.py](../src/redshiftlab/evaluation/density.py), [probability.py](../src/redshiftlab/probability.py): analytic within-bin CRPS, named NLL/PIT representations, masks/counts for bounded roundoff, quantiles/sharpness and conditional block summaries.
- [models/probabilistic.py](../src/redshiftlab/models/probabilistic.py): strict bounded plan, frozen role loaders, candidate history/checkpoints, same-sample B1/B3 diagnostics, subgroup/grid sensitivity, immutable manifests, numerical replay and hash-bound no-refit repair lineage.
- [CLI](../src/redshiftlab/cli.py): `train --config` dispatches Phase04/05; `evaluate` is validation replay only, rejects test, and `reproduce` dispatches the new bundle. Phase06+ commands remain disabled.
- [scientific tests](../tests/science/test_density.py), extended [workflow tests](../tests/integration/test_baseline_workflow.py): full-network finite differences; independent SciPy PDF/CDF and quadrature; known uniform CRPS; normalization/boundaries/tails; synthetic bimodal learning; deterministic refits; exact IDs; save/load/tamper; closed roles; saturated-CDF regression and no-refit repair guard.
- [acceptance recipe](../research/evidence/phase05/validate.py), [aggregate recipe](../research/evidence/phase05/report.py), protocol/context/decisions/AI-use/limitations and [changed-file evidence](../research/evidence/phase05/changed_files.json) document actual scope. The [execution/check record](../research/evidence/phase05/checks_final.json) distinguishes local checks from future work.

All126 offline tests pass in26.64s, lint/format pass, locked offline sync/build checks pass and aggregate CSV/JSON/PNG rebuild byte-identically. The [acceptance evidence](../research/evidence/phase05/validation.json) verifies all candidate best-epoch/checkpoint identities, six selected full prediction/score/group/resolution replays and24 Phase04 model replays. Phase04 compatibility replay reports `exact_source_snapshot=false` and both old/current source hashes; no old manifest is relabeled. Exact historical Phase04 acceptance still requires its original source snapshot.

All69898 inventoried historical files and the master/lock are unchanged. The closed-label audit reads calibration/test/adaptation files for identity only, never their redshift values; model/transform fitting consumes train labels and validation stopping/selection only. Private label files remain0600. Guards are workflow controls, not adversarial filesystem isolation.

Profile:51.18s/260292608bytes peak RSS. Original twelve-fit campaign:131.45s/694910976bytes peak RSS. Diagnostic descendant:85.17s, **zero fits**, with795.21s cumulative elapsed since the original start at its completion, including retained investigation/check time. The repaired run occupies97100916bytes; both retained generations and other Phase05 artifacts totaled196041286bytes at its seal, below250MB. Acceptance storage is3228652095logical/3473100800allocated file bytes, below5GB; acceptance peak RSS is650772480bytes. [Final checks](../research/evidence/phase05/checks_final.json) record post-package/seal storage separately. Periodic Python signal guards can wait for native calls to return. CPU one thread, batches256, no new dependency, paid resource, dataset acquisition or full-catalog transfer.

Source/runtime identity: Python3.12.9 ARM64/macOS, existing NumPy/SciPy/sklearn/pyarrow/threadpoolctl and unchanged lock. Original training source `505be309358ec5d44155f888fa7287f94a365a290b04c204f83e449b92d5e6f5`; corrected diagnostic source `54c6afd5c48caf5b2101ade27218ec86a430f3ed1507531bab767562bcb7a8ae`. Corrected run manifest `96178f1ad900c0f9f9b548f6414514b8b783b73b0c61e15bab50fe3b2030d3b6`; original parent `b25ca9feffc7e0a826c850f48a0dc1b9c9ed4557c4b8fcac64f7d293f0621596`. Benchmark remains `f3aacc36f8f5dae5341fa60cfd2dc7961cfd67034c78383fa0a3844240d316af`. Git base is91f04f0 with uncommitted Phase05 changes; no Phase05 commit/push was performed.

## Reproduction and stop

Keep the complete local archive: benchmark, parent acquisition/header/exposure lineage, both density runs and their model/checkpoint files. A source clone or wheel alone does not include survey data/models. The original diagnostic source and failed recipe/log remain archived; do not rerun an expired repair campaign or overwrite any run ID.

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle artifacts/phase05-density-v2
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab evaluate --bundle artifacts/phase05-density-v2 --role validation
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 REDSHIFTLAB_OFFLINE=1 .venv/bin/python research/evidence/phase05/validate.py
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab train --config configs/phase05_v2.json --dry-run
# Explicit bounded full refit: new unused run ID, preserving all existing runs.
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab train --config configs/phase05_v2.json --run-id phase05-user-refit-v1 --execute
MPLCONFIGDIR=.cache/matplotlib .venv/bin/python research/evidence/phase05/report.py --output artifacts/phase05-user-report-v1
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib .venv/bin/python -m pytest -q
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests
```

Prediction/score replay and deterministic synthetic refits were executed. A second real training campaign was **not** run: v2 reuses every original fitted state. The full-refit command is an available command, not a claimed executed experiment. No unsupported novelty, full-sky/lensing-source representativeness, conditional-calibration guarantee, hypothesis confirmation or future-phase completion follows from these development checks.

**Phase05 gate evidence is complete and ready for researcher review. Stop here; await explicit Phase06 authorization.**
