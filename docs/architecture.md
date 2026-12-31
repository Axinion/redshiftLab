# Planned architecture and dependencies

Updated Phase 01, 2026-12-25: package/environment, bounded schema/probe/manual-import/validation/provenance interfaces, CLI/configs, and offline tests now exist. Live schema metadata is verified; real catalog acquisition is blocked. The remaining module table is a roadmap, not implemented science. See [Phase 01 evidence](phase01.md). The [master](../RedshiftLab_Master_Project_Plan.md) governs this design; the [protocol](../research/protocol.md) governs scientific use.

## Dependency flow

```text
verified documentation -> Phase 01 schema/import probe
    -> Phase 02 acquisition manifests, audited IDs/joins/quality, physical transforms
    -> Phase 03 spatial split + cohort/selection/adaptation registry
    -> Phase 04 point/quantile/neighbor baselines and method replication
    -> Phase 05 primary density model and distribution diagnostics
    -> Phase 06 calibration + selection mitigation
    -> Phase 07 validated population/geometric calculations on development data
    -> Phase 08 locked final evaluation and reporting
    -> Phase 10 reproduction audit, report/manuscript, release
                    \-> Phase 09 optional static explorer after Phase 08
```

The order is a dependency map, not authorization. Implement nothing from a later phase without an approved dependency exception. Phase 04's B1 distribution is the existing empirical-neighbor baseline, not authorization to start P1 or full density-scoring modules early.

## Planned project components

| Location | Responsibility | Inputs/outputs and prerequisite |
|---|---|---|
| `src/redshiftlab/data/` | Source adapters, schema mapping, validation, bounded extraction/manual import, join/quality audit, lineage. | Raw immutable files plus manifests -> canonical processed tables; actual schema must first be probed. |
| `features/` | Physics transforms, validity flags, train-fitted imputation/scaling/asinh. | Canonical flux/uncertainty/metadata -> allowlisted arrays plus fitted preprocessing artifact. |
| `splits/` | HEALPix partitions, cohorts, source selection, adaptation allocation. | Exact identity/position audit -> disjoint manifests, inclusion probabilities, selection reports. |
| `models/` | B0/B1/B2/B3/P1 adapters and persistence metadata. | Training arrays + validation settings -> points, optional quantiles or distributions with explicit output type. |
| `calibration/` | Residual/CQR/group intervals, density-ratio fitting, weighted training integration; optional CDF recalibration. | Frozen predictor + designated calibration/adaptation partitions -> separately identified artifacts. |
| `evaluation/` | Point/interval/density metrics, paired spatial bootstrap, comparison tables. | Predictions and explicitly authorized evaluation labels -> typed results and failure flags. |
| `cosmology/` | Population masses, mean redshift, distribution discrepancy, geometric efficiency. | Normalized probability contract + fixed cosmology and grids -> population metrics and curves. |
| `reporting/` | Figures, tables, aggregate exports. | Recorded results/manifests -> traceable outputs; no fabricated display data. |
| `cli.py` | Explicit command entrypoints with config/run identifiers. | Separate fit/tune/calibrate/evaluate access; dry-run where relevant and bounded local paths. |
| `configs/`, `experiments/` | Smoke/pilot/core resource limits and versioned run plans. | No uncontrolled notebook state or unbounded Cartesian sweeps. |
| `tests/unit/`, `tests/science/`, `tests/integration/` | Synthetic physical/statistical correctness; offline tiny end-to-end run. | No survey data required for core correctness tests. |
| `data/raw/`, `data/processed/`, `data/manifests/` | Immutable originals, versioned Parquet, auditable acquisition/splits. | Large survey files ignored by Git; small public metadata policy decided separately. |
| `artifacts/` | Local fitted models, calibration objects, results, figures. | Ignored by default; deliberate small release exports only after review. |
| `research/`, `docs/`, `paper/` | Protocol, decisions, limitations, learning notes, phase evidence, manuscript. | Researcher-verifiable explanations and claims grounded in recorded outputs. |
| `web/` | Optional React/TypeScript/Vite static interface. | Versioned bounded aggregate exports after Phase 08; no live backend required. |

## Dependency policy

Python 3.11 or 3.12, selected after ARM64 smoke tests in Phase 01. Prefer uv with a resolved committed lockfile; use a documented venv/locking alternative if needed. NumPy, SciPy, pandas or Polars (choose one default), PyArrow, DuckDB, scikit-learn, Astropy, astropy-healpix, Matplotlib, pytest, Ruff. CPU histogram gradient boosting avoids making XGBoost a mandatory dependency. PyTorch is needed for the proposed compact P1 MLP; its environment feasibility is a later gate. XGBoost, MAPIE, MPS, and P2 are optional and require compatible APIs and justified semantics.

No version numbers are pinned in Phase 00. No dependencies were installed or imported to test scientific behavior. Full original research repositories are reference material, not automatically adopted dependency trees; see [literature evidence](../research/literature_matrix.md).

## Interface contracts to implement later

Models expose `fit`, `predict_point`, optional `predict_distribution`, and trusted-local save/load with metadata. Interval-only models expose interval/quantile products without an invented PDF. Distribution metadata identify support, bin edges/masses, CDF convention, point functional, normalization, and any native continuous-density output.

Planned CLI: `schema`, `fetch`, `validate`, `prepare`, `split`, `train`, `calibrate`, `evaluate`, `population`, `report`, `export-web`, `reproduce`. These commands are not implemented. No training command may silently open the final evaluation labels.

Every run must record config snapshot; dataset/split hashes; code revision and dirty state; dependency-lock hash; machine/backend; all seeds; elapsed time and peak RSS where measurable; prediction/calibration artifacts; metrics; failures. A result row includes `run_id`, split/cohort, method, metric, units, value, object/block counts, interval, and status. Missing/failed values are explicit, never fake zeros. No untrusted pickle loading.

Offline reproduction after acquisition verifies input hashes before rebuilding small results. Exact stochastic equality is not promised across backends; supported determinism and numerical tolerances must be documented and tested.

## Resource architecture

No paid services or required free account. CPU reference, one or two workers, <=4 GB process RSS aim, batch inference, bounded neighbor queries, float32 features where appropriate, lazy Parquet projection, no dense all-object distances. Initial data/artifact cap 5 GB. Pilot <=30 minutes/model, individual core run two-hour soft cap, initial total experiment budget 10–20 hours. Benchmark at smoke/pilot size before scale; cap breaches require clean stopping and a documented reduction, not silent swapping or budget expansion.

## Tests by gate

Phase 01: packaging/CLI/import/schema-contract checks on synthetic fixtures. Phase 02: exact IDs, duplicates, units, signed flux, invalid ivar/transmission. Phase 03: identity/group disjointness and selection correctness. Phases 04–06: model output contracts, normalization, quantile/rank edge cases, synthetic shift/ratio correctness. Phase 07: normalized population masses, delta-source and foreground-zero efficiency, monotonicity and resolution. Phase 08: authorized test manifests, all planned endpoints, paired block comparisons and full provenance. These are planned checks, not passing-test claims.

## Phase 01 implementation note

Python 3.12 was selected and tested on ARM64; runtime/dev dependencies are resolved in `uv.lock`, and hatchling 1.33.0 is the verified pinned build backend. Offline sync/build/import checks pass. Physics, splitting, modeling, calibration, evaluation metrics, cosmology, and UI remain unimplemented. `reproduce` currently verifies probe/schema/manual-import bundles only. The original Phase 00 dependency discussion above is historical planning, not a claim that versions remain unresolved. See the handoff for actual source failures and measurements.


## Phase 02 implementation boundary

`data/pilot.py` adds bounded spatial/program extraction, verified source-before-join SQL, immutable per-batch resume, and offline query/join revalidation. `data/quality.py` adds explicit DR1 BGS/LRG and DR9 mask/identity decisions. `features/physics.py` propagates extinction corrections and measurement validity; `features/preprocess.py` supplies train-role-guarded JSON state for F0/F1/F2. `pipeline.py` writes versioned Parquet, identity/quality ledgers, exposure denylists, EDA and resource evidence. The CLI adds `pilot-fetch` and implements `prepare`; `reproduce` now verifies/recomputes the pilot products offline. Original <=100-row `fetch` remains probe-only; core acquisition is disabled.

No split, model, calibration, metric/cosmology engine, research findings, or UI is implemented. Data Lab ELG-only spectroscopic quality and OBJTYPE remain unavailable, and the reference is explicitly restricted accordingly. See the [Phase 02 addendum](../research/phase02_protocol.md) for the implemented physical/feature/selection contracts.


## Phase 02 continuation note

`data/campaign.py` and `pilot-continue` add bounded continuation with an immutable start/deadline, preserved parent/prefix and recursively verified failure lineage. `data/pilot.py` supports inherited batch references. `pipeline.py` resolves mapping paths from verified batch records, so processing/reproduction handles inherited prefixes. The completed 10,000-row pilot and acceptance evidence are in the [campaign 02 handoff](phase02_campaign02.md). No scientific formula, quality rule, model module or Phase 03 split was added in this continuation.


## Phase03 implementation boundary

`data/frame.py` and `frame-fetch` add the separately bounded fresh unexposed frame adapter. The original pilot query guard remains<=250; the shared factory permits<=1000 only for the new core frame. `splits/design.py` implements metadata-only spatial allocation and train-covariate selection. `splits/bundle.py` writes role/identity/covariate/private-label/selection artifacts and verifies them with closed-label guards. `split` is implemented and `reproduce` recognizes the new kinds. No predictive model, fitted ratio/calibrator or cosmology module is added.

The new code has104 passing offline tests; real fresh acquisition failed, so actual final-test manifests and real split counts are not produced. See the [blocked Phase03 handoff](phase03.md); this is not a completed observational benchmark. Earlier architecture notes are historical per-phase boundaries, not claims that `split` remains unimplemented.


## Official-route investigation boundary — Phase03, 2026-12-26 UTC

The [bounded route investigation](phase03_routes03.md) verified remote FITS headers and documented a supplement candidate. Its metadata-only request/audit recipes are evidence scripts; no production adapter or model module was added. Complete combined schema/join/bounded-subset verification is still a dependency before any new fresh frame and real split/selection manifests. Existing source/split code and closed-test rules are unchanged.


## Supplement04 verification boundary — 2026-12-26 UTC

The [supplement campaign](phase03_supplement04.md) adds actual FITS schema, exact exposed-object joins and bounded lookup evidence through campaign-specific scripts. No production adapter changed. The live source-index check was not executed; the [source-subset protocol](../research/phase03_source_subset_protocol.md) records that dependency and the coarse-cell TARGETID ordering requirement. Real fresh-frame/spatial-selection outputs and bulk resource feasibility remain pending.


## Source-path verification after the user continuation

The [latest handoff](phase03_supplement04_resume.md) adds successful live source metadata key/partition lookup and offline replay to the supplement proof. These remain campaign-specific prototypes. No production acquisition adapter or real fresh-frame/split output was added, and bulk source filtering/batching/resources still require verification. Both stage outcomes and local failures are preserved.

## Phase03 implemented official data path — 2026-12-28

The native official-route adapter supplements the earlier DataLab/manual interfaces. Its frozen execution contract is `configs/phase03_fits05_compressed.json`; the old interfaces and failed attempts remain preserved. It uses existing NumPy/Astropy plus Python HTTPS/gzip, with no new dependency or service. The source is the pinned DR1/iron/v1 global redshift table, accessed by bounded ranges; the supplement is Ironv1.1 DR9 observed-targets NSIDE4 shards. Source composite metadata locates complete bounded NSIDE8/program intervals. Main/GALAXY/primary/TGT filtering and exact TARGETID ranking/cap precede the photometry LEFT JOIN and later fixed QA.

```mermaid
flowchart TD
  A[Official FITS objects and pinned headers] --> B[Reserved HTTPS ranges and immutable byte archives]
  B --> C[Full bounded source interval: fixed predicates, TARGETID sort, source cap]
  C --> D[Exact supplement join with unmatched and duplicate checks]
  D --> E[Immutable canonical fresh frame and native replay]
  E --> F[Fixed physical transforms and metadata identity/pilot quarantine]
  F --> G[Seeded whole-group allocation before redshift-quality eligibility]
  G --> H[Fixed BGS/LRG QA and eligible roles]
  H --> I[Train-only magnitude design]
  I --> J[Independent train/calibration selections and matched controls]
  H --> K[Fixed reference IDs and closed-label role artifacts]
  J --> L[Hash, seed, mechanism and access-guard verification]
  K --> L
```

`data/fits_io.py` owns scalar offsets/decoding, bounded transport, request reservations, object identity, compressed archives, cumulative budgets and cache replay. `data/fits_frame.py` owns official source boundaries/rank, live supplement headers/lookup, canonical mapping, immutable batch/checkpoint inheritance and native-byte replay. `data/frame.py` dispatches the transport; CLI `official-fetch` defaults to dry-run. The existing `splits/bundle.py` consumes only a completed frame and emits/validates the spatial/selection benchmark. Its default reproduction hashes raw/private bytes and reads only identity columns from closed label files. Full raw-frame decoding is an automated QA/replay operation, never a fitting interface.

Replay requires all pinned parent outcomes/checkpoints and range reservations/results, the original source-header artifacts, Phase01 canonical schema and Phase02 exposure bundle. Keep the archived data/artifact tree; the package alone is not a data release. Fixed transforms and candidate allocation use no learned whole-frame state. Only unselected eligible training covariates fit the selection design; future model/preprocessing/calibration/density-ratio work still needs its separate phase prompt. Raw physical ranges can contain held-out or unused outcomes, so later fitting must use frozen role loaders. The current [handoff](phase03_fits05.md) records actual implementation, acceptance status, resource accounting and limitations; it is the phase boundary authority alongside the unchanged master/protocol.


## Phase04 implemented development path

Frozen benchmark → existing train/validation role loaders and closed-read audit → selected-source-only PhotometryPreprocessor → B0/B1/B2/B3 bounded candidates → validation selection → JSON/NPZ state and validation predictions → offline numerical replay/aggregate report. models/baselines.py owns numerical adapters and serialization; models/experiment.py owns plan/roles/budgets/campaign/replay; evaluation/baselines.py owns named point, quantile and paired block development metrics. sklearn/threadpoolctl were already locked dependencies; no new installation. IDs/groups are alignment/diagnostics only. Test/callibration/adaptation outcomes stay closed. See [Phase04 handoff](phase04.md) for actual implemented scope and pinned numerical contracts.


## Phase05 implemented probability path

Frozen role loaders → selected-training-only PhotometryPreprocessor → models/density.py truncated-mixture MLP → native likelihood/CDF/quantiles and normalized bin masses → evaluation/density.py exact within-bin CRPS, named NLL/PIT/quantile diagnostics → models/probabilistic.py candidate/group/grid/closed-role campaign and replay. probability.py handles explicitly bounded CDF roundoff with masks. The one-observation original PIT omission is archived; v2 reuses every trained state and has a hash-bound v1 parent. No calibration/ratio/population/cosmology component is enabled. [Probability conventions](probability.md) and [Phase05 handoff](phase05.md) describe implemented behavior and real gate evidence.


## Phase06 implemented calibration and mitigation path

```mermaid
flowchart TD
  A[Frozen selected training X and z] --> B[Source-only preprocessing]
  C[Adaptation X only] --> D[Three whole-block classifier / Platt / held-out rotations]
  B --> D
  D --> E[Out-of-fold source ratios and raw/cap5/cap20 weights]
  E --> F[Weighted P1 fits and validation cap selection]
  B --> G[Moderate-source B3 quantile fits]
  F --> H[Immutable predictor and comparison-policy freeze]
  G --> H
  H --> I[Scoped calibration-label grant]
  I --> J[B2 residual and B3 global/group CQR thresholds]
  J --> K[Immutable threshold freeze]
  K --> L[Validation assessment and numeric replay]
  L --> M[Final comparison freeze / Phase06 stop]
```

`calibration/ratios.py` owns class-prior-corrected numeric classifiers, independent logistic probability calibration, fold maps, ratios and weight summaries. `models/density.py` supports globally normalized sample weights. `calibration/intervals.py` owns corrected ranks and interval states, including honest unbounded ranks and explicit sparse-group fallback. `calibration/access.py` owns purpose-scoped label grants and read auditing. `calibration/workflow.py`, `mitigation.py`, `fit.py` and `reproduce.py` own bounded plans, seals, Stage A/Stage B and no-predictor-refit replay. No new package, acquisition route or service is introduced. Source snapshots and exact historical fitted files remain immutable; compatibility replay reports newer source identity explicitly. See [method conventions](calibration.md). Final-test and adaptation redshifts stay closed.


## Phase07 implemented population and geometry path

```mermaid
flowchart TD
  A[Frozen comparison/model hashes] --> B[Validation-only access guard]
  B --> C[Identical IDs, sky blocks, cohorts and uniform evaluation weights]
  C --> D[Reference histogram / point histogram / valid density stack]
  D --> E[Exact piecewise-uniform population metrics]
  D --> F[Fixed flat-cosmology foreground-aware bin quadrature]
  F --> G[Source/lens-grid convergence and direct-reference checks]
  E --> H[Paired whole-block statistics and seed-mean metrics]
  G --> H
  H --> I[Numeric replay / figures / immutable numerical freeze / Phase07 stop]
```

`cosmology/population.py` owns mass contracts, histograms/stacks, exact within-bin W1 and block sufficient statistics. `cosmology/geometry.py` owns the unitful Astropy reference and dimensionless kernels/curve integration. `diagnostics.py` owns paired assessment summaries; `inputs.py` owns pinned existing comparisons and inference-only inputs; `access.py` forbids nonvalidation value reads; `workflow.py` owns bounded execution, freeze and replay. No model/calibrator training or new data/service/dependency is introduced. [Conventions](population_geometry.md) distinguish point histograms, densities, intervals, geometric proxy and their numerical/uncertainty limits.


Phase07 provenance correction: a Phase06-specific seal helper supplies phase06 unless its caller overrides the metadata. Phase07 now explicitly supplies phase07, checks full/profile tags in integration tests and rejects mismatched replay. Original v1 remains archived; corrected v2 scientific arrays/metrics equal v1. The same explicit override is required for the review manifest and any later caller. See research/phase07_metadata_repair.md; no estimator/numerical comparison changed.


## Phase08 implemented locked final path

```mermaid
flowchart TD
  A[Pinned models/comparisons/numerics] --> B[Synthetic tests and validation-only resource profile]
  B --> C[Immutable source/protocol/preflight and campaign opening]
  C --> D[Scoped test covariates, inference only, no-fit guard]
  D --> E[Seal 57 model and 15 calibrated outputs]
  E --> F[Prediction freeze verifies before one test-label read]
  F --> G[Sealed outcomes and fixed individual/population analysis]
  G --> H[Paired sky-block uncertainty, all seeds/cohorts and failures]
  H --> I[Exact cache replay, preservation/package audit, Phase08 stop]
```

`evaluation/final_access.py` isolates identity verification and prospective X/Y grants; default role loaders remain unchanged. `final_inputs.py` pins the accepted matrix, numerical plan and cohorts. `final_metrics.py` preserves nonlinear resampling and extended-real likelihood/interval status. `final_summary.py` averages per-seed metrics and paired contrasts. `final_workflow.py` forbids fits, seals predictions before labels and replays cached outcomes; it reuses unchanged Phase07 population/geometry methods. `final_report.py` renders the prespecified local tables/plots. No service, data source or dependency is added. The holdout is now exposed; further development must preserve that fact.


## Phase09 implemented static presentation path

```mermaid
flowchart TD
  A[Pinned accepted Phase08 aggregates and prior freezes] --> B[Allowlisted projection and immutable JSON manifest]
  B --> C[SHA256 checked lazy cohort and feature packets]
  C --> D[Seven static React and TypeScript views]
  D --> E[Accessible SVG charts and exact tables]
  D --> F[Saved figure, report and config downloads]
  B --> G[Exhaustive source equality and deterministic replay]
  E --> H[Chromium keyboard, theme, responsive and axe checks]
  G --> I[Local build, source archive and Phase09 seal]
  H --> I
```

`reporting/export.py` owns pinned input manifests, path/field guards, status-preserving aggregate projection, immutable exports and no-rescore replay. CLI export-web defaults to dry-run; report locates an existing verified report; reproduce verifies the public export. No fitting/access defaults changed. `web/src/data.ts` checks packet bytes/hash/evidence/provenance before rendering. Hash routes and fixed selectors choose saved records; native SVG and exact tables supply accessible alternatives. Synthetic packets stay visibly labeled and cannot be mixed with measured evidence. Vite copies only current v2 into a relative-path standalone build with third-party license notices. No backend, raw values, object examples or runtime external API is involved. See [handoff](phase09.md) for boundaries and missing outputs.


## Phase10 presentation/release audit path

Frozen Phase09 aggregates and Phase08 gates feed scripts/phase10_manuscript.py, producing a traced text/table projection and original figure copies. The independent CSV/pointer checker and bundled PDF renderer validate the presentation without scientific fitting. scripts/phase10_release.py stages only reviewed source/docs/tests/metadata, builds pinned Hatchling wheel/sdist and byte-checks all members. Fresh offline source-only tests use the installed wheel; an isolated historical-source replay uses only sealed caches/frozen inference states under no-fit/read/write/network guards. Compact evidence, source/figure/claim hashes, checksums and local reviewer archives lead to the Phase10 author-review seal. Core src modules, result schemas, dependency locks and scientific behavior do not change. No publication/deposit backend is added.
