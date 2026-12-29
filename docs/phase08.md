# Phase08 locked final evaluation and analysis

**Scientific/integrity checks pass for the frozen, actually fitted comparison matrix. Stop for Phase08 review.** Packaging and final acceptance seal are recorded separately in research/evidence/phase08/final_validation.json. This gate does not claim the master’s unperformed severe/support-gap or natural-transfer cells were executed. No Phase09, commit, push or publication is authorized.

## Execution and access order

The one registered campaign evaluated 9,374 frozen test objects in 8 whole NSIDE8 sky blocks, with 57 frozen models,15 calibrated interval outputs,72 individual records and 93 population estimators (36 density stacks and 57 point histograms). All comparisons use identical reference IDs and uniform evaluation weights. The mean over seeds 17/43/101 is taken after each nonlinear metric; seeds do not multiply N.

Pre-opening: 138 offline tests passed; three explicitly bounded profile generations are preserved. The first stopped on an identity-only access guard. The second completed science but retained an overly conservative failed storage forecast and invalid excluded-position plot warning. The corrected third profile passed unchanged hard limits. Neither earlier attempt opened final feature or redshift values. No predictor or numerical choice changed.

The immutable preflight pins exact source, plan, protocol, tests, corrected Phase07 numerical conventions and Phase06 comparisons. Campaign registration preceded test covariates. All primary point/density/quantile/calibrated-interval predictions were sealed before the single aligned test-label value read. The access journal and prediction-freeze timestamps verify this order. Replay regenerated every prediction, calibrator output, metric, bootstrap sample and population statistic exactly, using the sealed observation cache, with zero additional test-value reads.

**The final holdout is now exposed.** Default test loaders remain closed, but that does not restore blindness. No scientific tuning, refitting, recalibration, cap/cohort/grid selection or new comparison occurred after exposure. Later scientific changes require a new protocol/holdout or an explicit exploratory disclosure.

## Individual findings

These are measured results in the sampled quality-selected labeled population. Every seed, cohort and endpoint, including 68/90/95%, appears in the immutable JSON/NPZ and CSV files. Primary absolute coverage deviation is the mean of per-seed absolute deviations; it is not the absolute deviation of mean coverage. NLL conventions, native/grid PIT and quantiles remain separate. CQR supplies intervals only.

| F1 comparison | Normalized RMSE | CRPS | 90% coverage | Mean 90% width | Mean absolute 90% deviation |
|---|---:|---:|---:|---:|---:|
| random_control/B0/uncalibrated | 0.1553110 | — | — | — | — |
| random_control/B1/uncalibrated | 0.0552881 | 0.0387290 | 0.9210227 | 0.2381086 | 0.0210227 |
| random_control/B2/uncalibrated | 0.0473467 | — | — | — | — |
| random_control/B2/absolute | — | — | 0.8986914 | 0.1944261 | 0.0021905 |
| random_control/B3/uncalibrated | 0.0487563 | — | 0.8824764 | 0.1978441 | 0.0175236 |
| random_control/B3/global | — | — | 0.8992248 | 0.2059715 | 0.0061660 |
| random_control/B3/group | — | — | 0.9006472 | 0.2085871 | 0.0046725 |
| random_control/P1/uncalibrated | 0.0404757 | 0.0253767 | 0.9061589 | 0.1471262 | 0.0089752 |
| moderate/P1_none/uncalibrated | 0.0421252 | 0.0264833 | 0.9089325 | 0.1560689 | 0.0089325 |
| moderate/P1_raw/uncalibrated | 0.0431562 | 0.0279020 | 0.9083991 | 0.1658829 | 0.0083991 |
| moderate/P1_cap5/uncalibrated | 0.0418434 | 0.0268011 | 0.9024607 | 0.1552037 | 0.0024607 |
| moderate/P1_cap20/uncalibrated | 0.0427024 | 0.0272740 | 0.9038475 | 0.1597588 | 0.0082996 |
| moderate/B3/uncalibrated | 0.0493116 | — | 0.8753645 | 0.2003549 | 0.0246355 |
| moderate/B3/global | — | — | 0.8921129 | 0.2084383 | 0.0078871 |
| moderate/B3/group | — | — | 0.8962378 | 0.2132690 | 0.0037622 |

C1: moderate-source P1 had higher CRPS than its matched random control (F1 delta +0.00110669, paired95% interval [+0.00075599,+0.00137652]) and wider 90% intervals. Its absolute 90% coverage-deviation contrast crossed zero. Moderate raw B3 had greater absolute 90% deviation (delta +0.00711187, interval [+0.00373462,+0.00982322]). This is evidence for the executed moderate shift, with fixed fits and eight test skies; it does not test severe selection or missing support.

C2: previously selected cap5 improved F1 absolute 90% coverage deviation by 0.00647180 (difference −0.00647180, interval [−0.00889180,−0.00116560]), while CRPS worsened by 0.00031778 (interval [+0.00008975,+0.00057895]). Selected weighting worsened CRPS in five of six feature/seed cells. All raw/cap5/cap20 outputs remain; no alternative cap was promoted. This is a measured trade-off, not successful general debiasing.

C3: both global and magnitude-group B3 calibration moved overall 90% coverage closer to nominal and increased widths. For moderate F1 B3, raw/global/group coverage was0.8753645/0.8921129/0.8962378 and width 0.2003549/0.2084383/0.2132690. Per-seed absolute-deviation improvements and paired widths are reported in full. No unconditional shifted-target coverage guarantee follows. Separate nominal levels can remain nonnested; saved intervals are not repaired or clipped.

C4 and ablation: random-control F1 P1 had lower CRPS than B1 (delta −0.01335238, interval [−0.01391551,−0.01284437]). Adding WISE improved the random P1 mean CRPS from F0’s 0.03255149 to F1’s 0.02537667. Population rankings still require direct inspection: for F0, P1’s mean-redshift bias exceeded B1’s despite better CRPS, whereas its geometric error was smaller. No single individual score orders every population endpoint.

B1 assigned zero mass to the observed bin for 1115–1302 test objects per fit. Its common-grid and bin-mass mean NLLs are therefore genuinely infinite; no epsilon or row removal hides this. All 30 P1 fits had zero such rows and finite native/grid likelihood diagnostics. Native PIT, continuous piecewise-uniform PIT and randomized bin-label PIT are reported distinctly.

## Population and geometric findings

Primary 150-bin masses on [.001,1.5],300/600 sensitivities, lens.05–.8 at.01/.005/.0025, quadrature 8/16, uniform weights and H0=70 km/s/Mpc,Om0=.3,Tcmb0=0 K remain the Phase07 choices. n(z) values are densities per redshift. g is dimensionless; its integrated absolute residual integrates over lens redshift. These are fixed-cosmology diagnostics, not lensing data or parameter estimates.

| F1 estimator | Absolute mean-z bias | W1 | Integrated absolute g error |
|---|---:|---:|---:|
| random_control/B0/point_histogram | 0.0710871 | 0.1769053 | 0.0456808 |
| random_control/B1/point_histogram | 0.0040513 | 0.0216973 | 0.0061976 |
| random_control/B1/density_stack | 0.0007532 | 0.0077980 | 0.0024309 |
| random_control/P1/point_histogram | 0.0021153 | 0.0061974 | 0.0013187 |
| random_control/P1/density_stack | 0.0003945 | 0.0036477 | 0.0007438 |
| moderate/P1_none/point_histogram | 0.0015314 | 0.0074882 | 0.0019768 |
| moderate/P1_none/density_stack | 0.0010380 | 0.0038594 | 0.0009541 |
| moderate/P1_selected/point_histogram | 0.0018818 | 0.0068433 | 0.0013838 |
| moderate/P1_selected/density_stack | 0.0023443 | 0.0043831 | 0.0010068 |

F1 P1 stacking improved the geometric endpoint against B1 stacking (delta −0.00168713, paired95% interval [−0.00273656,−0.00049714]); its absolute mean-z bias contrast crossed zero. Selected weighting versus unweighted moderate P1 increased absolute mean-z bias by 0.00130627 and geometric integrated error by 0.00005269, but both paired intervals crossed zero. Mean metrics and uncertainty must be read together; individual calibration improvement does not establish population improvement.

Maximum normalization error: 1.2212e-15; quadrature 8/16 discrepancy: 1.6209e-14; reference-grid/direct g difference: 0.0005513304. Maximum source-grid refinement g change across estimators: 0.008254866; maximum primary-to-fine lens integral change: 3.020238e-05. Point histograms retain quantization effects; sensitivity outputs do not select a new resolution.

## Cohorts, uncertainty and limitations

| Frozen cohort | Objects | Sky blocks |
|---|---:|---:|
| all | 9374 | 8 |
| magnitude_group:r_bright | 4701 | 8 |
| magnitude_group:r_faint | 4673 | 8 |
| magnitude_group:invalid_r | 0 | 0 |
| missing_wise:False | 9123 | 8 |
| missing_wise:True | 251 | 8 |
| photsys:N | 2000 | 2 |
| photsys:S | 7374 | 6 |
| photsys:unknown | 0 | 0 |

Two empty predeclared cohorts remain explicit. The North subgroup has only two blocks; its 2000 rows are not 2000 independent spatial replicates. Test North/South diagnostics do not create the deferred South-trained natural-transfer experiment. The separate adaptation sample still has only three blocks and the original North validation pool is empty.

All intervals use 200 paired whole-block bootstrap draws with seed 271828 and are conditional on the fixed fits, ratios, calibrators and previous development choices. The seed mean is not additional sky replication. Within-cohort correlations, only eight skies, the two-block North group, limited bootstrap Monte Carlo resolution and multiple reported endpoints limit inference. No p-values or general hypothesis-confirmation/novelty claim is made. Magnitude groups and selection are deployment-available; true-z residual plots are diagnostics only.

Sampling/query caps, quality cuts, label availability, unknown BGS/LRG prevalence, unresolved blending/matching systematics and possible conditional rather than pure covariate shift restrict external validity. The source-only representation preceded ratio folds, so ratio group exclusion is conditional on that representation. Weighting cannot repair absent support. Calibration levels need not nest. The five largest absolute normalized residuals per model are retained as failure examples, without deleting objects.

Deferred/not executed: severe fitted comparisons, support-gap fitted comparisons, the unsupported natural South→North setup, weighted conformal/CDF recalibration, tomography, relative geometric-error floors and cosmological inference. Their absence was accepted in earlier phase gates; Phase08 preserves that frozen scope and does not claim the full aspirational master matrix is complete.

## Resources, preservation and reproducibility

The corrected 256-row profile took 18.81s with 346,062,848 bytes peak RSS. Locked execution took124.51s with538,836,992 bytes peak RSS on one CPU thread. At scientific acceptance, cumulative Phase08 artifacts were453,680,147 bytes; total logical data/artifacts3,928,514,439 and allocated file bytes4,174,979,072. Package/final-seal storage is checked separately. Limits remain 7200s/execution,1800s/cell,4GB RSS,600MB Phase08 outputs and5GB working data/artifacts. No new downloads, installation, network requests or paid resources occurred.

All72,470 inventoried historical data/artifact/master/lock files are byte-identical. The master matches the original Downloads file. Frozen Phase06 model/calibrator/cap states and comparison manifest are unchanged; all pilot exclusions, failed campaigns and both Phase07 result generations remain. New pre-opening failures are retained in data/raw/phase08-preopening-access-failure and phase08-preopening-resource-review. No post-test implementation repair occurred.

| Checkpoint | SHA256 |
|---|---|
| Production source | `5e5c28ae4fba13b1c6cf92c1b48474b96ba4aed2650f60a000178c2870cfed1f` |
| Final run | `f0a0e67de9ca40d484577cdd81151c921711d0de0268d83f6616071ab16350d7` |
| Primary predictions | `73565a8e9922a5ab42f5bf949abdf93bcf4ef1115a995c7a79d9528663187df3` |
| Prediction freeze | `5581cdcb0a3601d9233ae4c870cfd7211b2264edff9defd53f5f2e7f3084d19a` |
| Phase06 comparisons | `1250c5ee1df29955b25a272208399c442ab174adda1c67b53df0ab8d13dad329` |

Exact code is archived before opening in data/raw/phase08-final-v1-preflight/source.tar.gz. The dirty base commit remains91f04f054bbf734a53c5f5fc13a081fe27d2df7d; no new commit/push occurred. Reproduction from a source clone needs the local pinned benchmark/model/raw provenance archive. Source distributions and wheel smoke checks exclude survey data/artifacts. Tests have 21 existing scikit-learn C-parameter deprecation warnings, with no test failures.

Historical execution, already completed once (do not re-open under a new identity):
```bash
redshiftlab final-preflight --tests research/evidence/phase08/tests_preopening_v3.json
redshiftlab final-run --execute
```

Safe inspection/replay from this project and the existing environment:
```bash
REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib .venv/bin/python -m pytest -q
.venv/bin/ruff check src tests research/evidence/phase08
.venv/bin/python -m redshiftlab final-run --dry-run
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib .venv/bin/python -m redshiftlab final-replay --bundle artifacts/phase08-final-v1
```

The dry-run “closed” state means that operation performs no value access; it does not make this already exposed campaign blind again. The legacy evaluate path does not grant new final access. The frozen run refuses overwrite/re-execution, and exact-source replay reads its cache only.

Changed implementation: evaluation/final_access.py, final_inputs.py, final_metrics.py, final_summary.py, final_workflow.py, final_report.py and CLI routing. New synthetic integration and score tests exercise all 57+15 records, prediction-before-label order, prohibited fits, immutable campaign/plan pins, nonlinear paired metrics, infinite likelihoods and exact replay. Existing model, feature, calibration, split and Phase07 scientific methods are unchanged. New config/protocol/evidence, experiment registry, context and this handoff record the phase.

## Reviewable outputs

- artifacts/phase08-final-v1: complete prediction/context seals, exposure/access journal, observations cache, per-seed/cohort scores, paired bootstraps, 93 population estimators, sensitivities and immutable manifest.
- artifacts/phase08-final-v1/report: all individual per-seed/seed-mean/paired CSVs, population means/paired CSVs, predictions/residuals, PIT conventions, coverage/width, spatial/selection context, n(z), geometry, individual-population and inference runtime figures.
- artifacts/phase08-review-v1: prespecified conditional interval panels and frozen training-weight/ESS context. No test label reads or fitting.
- research/evidence/phase08: preservation inventory, all pre-opening test/source evidence, validation/replay, derived findings, review/handoff/finalize scripts and final package/acceptance checks.
- data/raw/phase08-acceptance-v1: final scoped gate seal; review its manifest and final_validation.json before advancing.

**Stop at the Phase08 acceptance gate. Await separate explicit Phase09 authorization.**
