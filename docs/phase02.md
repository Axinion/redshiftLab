# Phase 02 handoff — physics implemented; acquisition gate pending

2026-12-25 UTC. The researcher approved Phase 01 and authorized Phase 02 only. The [master](../RedshiftLab_Master_Project_Plan.md) is unchanged. **Stopped at the Phase 02 gate: the physics/audit implementation passes, but the frozen 10,000-row extraction is incomplete. Phase 02 is not declared accepted and Phase 03 has not started.**

## Actual outputs and acceptance evidence

Data access was resolved before extraction with five real matched rows. A second five-row check verified a source-limited LEFT JOIN; a third verified a query-plan optimization. The frozen [pilot plan](../configs/pilot_plan.yaml) requested 10,000 raw Main/GALAXY/primary rows in bounded sky/program strata. Intermittent HTTP 502/timeouts exhausted the cumulative cap of 20 persisted failed source invocations. One earlier failed source invocation predates that failure-bundle mechanism and is retained in the acquisition log: 21 observed failed invocations in total, not 20. No failed stratum was skipped or replaced. A separate five-row asynchronous transport diagnostic also failed before a job token or data was received; it was not used for the pilot.

The immutable local [partial raw index](../data/raw/phase02-pilot-v1/manifest.json) contains **2,750 source rows**, from 21 successful logical batches, 11 nonempty. Its status is explicitly `partial`, requested count 10,000, completeness false. The source/query/config/schema/mapping/response hashes and exact ordering are verified offline. The 20 persisted failures have their own immutable manifests and are referenced by the partial index. Logs and metadata are summarized in [acquisition evidence](../research/evidence/phase02/acquisition.json).

| Phase 02 requirement | Measured evidence | Gate status |
|---|---|---|
| Resolve real access before bounded extraction | Successful five-row access and grammar bundles preceded the pilot. | Met for this session; service remains intermittent. |
| Reproducible pilot and documented sampling | Frozen sky/program plan, exact SQL, source-before-join limits, immutable resume and offline prefix seal. 2,750/10,000 planned rows. | **Partial: planned extraction not complete.** |
| Quality cuts and EDA | Baseline 2,112; published BGS/LRG reference 1,353; strict-mask reference 1,288. All raw rows retained, overlapping reasons and ordered flow recorded. | Implemented on observed prefix. |
| No unresolved duplicate/leakage issue in processed cohort | Unique targets; all invalid/ambiguous imaging keys excluded; 1,353 distinct reference target/imaging/brick keys. Exposure manifest and denylist prepared; no final test exists. | Met locally; future global core audit/split still required. |
| Units, invalid values and fit isolation tested | Analytic extinction/error/SNR/AB/color, negative/zero flux, missing/overflow, fit-role, serialization, join, partial-failure and tamper tests. | Passing. |
| Resource benchmark | Actual real smoke and partial-pilot processing, disk/RSS/wall-time evidence. | Recorded, comfortably within this phase's limits. |
| Researcher review / next phase | Restricted reference and acquisition shortfall need review. | **Pending; no Phase 03 authorization inferred.** |

## What is implemented

`pilot-fetch` executes only a validated pilot profile/plan against the verified source schema. Its sequential source batches are at most 250 rows, response cap 1 MiB/request, aggregate response cap 64 MiB, timeout 20 seconds and at most one transport retry. The distinct logical plan has at most 96 strata; retries/resumptions are separately counted. No full catalog, spectrum, core extraction, or new dependency download occurred. The MATERIALIZED CTE optimization preserves the scientific predicates, source ordering and limits; each batch's actual strategy/query is reconstructed offline.

`pilot-seal` operates offline and only after the persisted failure cap, preserving a verified observed prefix without claiming the original count was achieved. Completed and sealed runs cannot be overwritten. Finishing acquisition later needs a documented new campaign/continuation decision; it must preserve this prefix and failure history rather than resetting the cap or editing the sealed index.

`prepare` produces versioned exact-ID Parquet, physical flux/error/SNR/magnitude/color tables and validity flags, a separate quality/identity ledger, reference-ID row alignment, float32 F0/F1/F2 feature tables, JSON preprocessing states, EDA, exposure/identity denylists and resource/hash manifests. Asinh scales, imputation and robust scaling are fitted only on explicitly designated fitting IDs. Pilot states are development-only and refuse core partition roles. No spectroscopy, target bits, IDs, positions, program or PHOTSYS enters the feature arrays.

`reproduce` verifies all referenced raw/failure bundles, reconstructs SQL/mappings/join audits, and recomputes the canonical/physical tables, quality counts and feature states/arrays offline. It is a Phase 02 correctness/reproducibility check, not scientific replication of a model result.

## Observed identity, quality and missingness details

All 2,750 source rows joined to one photometry record; that does **not** imply usable DR9 imaging for every row. There are 230 records with RELEASE=0 and LS_ID=0. They fail imaging identity/release/measurement requirements. One positive imaging identity occurs on two different targets; both rows are quarantined. The conservative raw duplicate counter includes the zero-ID group, so its 232 ambiguous rows overlap those 230 already-invalid rows. They must not be described as 232 duplicated galaxies. The [identity supplement](../research/evidence/phase02/identity_audit.json) separates these cases and verifies uniqueness in the reference cohort. Source versus imaging HEALPix agrees for every returned row.

The reference has 820 south and 533 north imaging objects, 1,131 bright-program and 222 dark-program objects. BGS/LRG membership overlaps, so membership counts are not disjoint. The reference retains one negative g flux, four negative W1 fluxes and six negative W2 fluxes. It also retains 32 objects with invalid/masked W1 and 16 with invalid/masked W2 measurements. These are observed-prefix diagnostics, not survey-wide rates or research findings.

The full [selection/measurement audit](../research/evidence/phase02/audit.json) records all rejection overlaps, ordered flow, class memberships and strict/permissive counts. The [EDA figure](../data/processed/phase02-physics-v1/pilot_eda.png) is labeled as an exposed convenience pilot. No predictive metric, interval/PDF, calibration, population estimator or cosmology result exists.

## Scientific limits and decisions

The [Phase 02 protocol addendum](../research/phase02_protocol.md) and [decision log](../research/decisions.md) distinguish source facts from our quality/sampling choices. The pilot uses fixed sky/program caps and ascending TARGETID, has unknown inclusion probabilities, and is additionally truncated by service failures. It is not a representative sampling frame. No population conclusion may be drawn from its proportions.

Published ELG spectroscopic quality needs [O II] inputs absent from the verified Data Lab schema. The reference therefore uses available BGS bright/faint and LRG criteria; ELG-only and unclassified rows remain in the raw/baseline audit. OBJTYPE is also absent, so the implemented flags are a documented proxy, not an exact DESI clustering selection. Before core extraction, the researcher must review this restriction or separately resolve the missing quality inputs within budget. PHOTSYS comes from verified DR9 release codes; no photometric homogenization is claimed. Transmission is treated as fixed, omitting extinction-map, zero-point and interband covariance uncertainty.

All observed pilot identities, invalid/rejected rows, queried coarse blocks and earlier live probe positions/identities are development-exposed. The [exposure manifest](../research/evidence/phase02/development_exposure.json) reserves 13 NSIDE8 cells and points to the exact identity denylist. A later NSIDE16 split must exclude all four children of each reserved cell and consume the identity exclusions. This is a future Phase 03 requirement, not a claim that a final split already exists. No final-test label was opened because no final-test set has been constructed.

## Measurements and checks

The real 250-row physics smoke retained 233 reference objects before full-prefix processing. Core physical transformation and preprocessing took 0.0129 seconds in that small in-process smoke, with about 85.5 MiB total process peak RSS; imports/plotting are outside its timed section. It is not a model benchmark.

The full 2,750-row `prepare` command, including imports, Parquet, plots and initial font-cache startup, took **14.10 seconds** in a fresh runner, peak child RSS **187,498,496 bytes (178.8 MiB)**, one worker. The pipeline's internal timing was 13.47 seconds and its sampled process peak 185,237,504 bytes; these are distinct measurement boundaries. The acquisition campaign spanned **843.06 seconds** between the first source request and last failure, including resumptions, diagnostics, concurrent coding and client gaps. Its 269.61-second sum of successful response times excludes failed requests. Neither is model-compute time.

At the final resource snapshot, data plus artifacts occupied **3,663,435 logical bytes**, below the 5 GB cap; free disk was **112.64 GB**. Environment/cache logical sizes were about 512/529 MB and may double-count hard links. No paid resource, new package, MPS/GPU backend or core model was used. These measurements do not validate the future model matrix's runtime or memory. See [prepare benchmark](../research/evidence/phase02/prepare_benchmark.json), [resources](../research/evidence/phase02/resources_final.json) and [smoke](../research/evidence/phase02/real_smoke.json).

**77 offline tests pass**, including all 51 Phase 01 tests. Ruff lint/format, locked offline environment synchronization, and offline wheel/sdist build pass. [Check evidence](../research/evidence/phase02/checks.json) records exact commands/results/timings; the suite completed in 14.42 seconds. Raw and processed real snapshots both reproduce offline. The processed runtime source-tree hash matches the final implementation. Master equality and unchanged dependency lock are verified in [integrity evidence](../research/evidence/phase02/integrity.json). No commit or nested repository was created.

## Reproducible commands

Run from the RedshiftLab directory. Existing immutable runs are for verification; use a new processed run ID only if deliberately rebuilding the same local partial snapshot.

```bash
UV_CACHE_DIR=.cache/uv UV_PYTHON_DOWNLOADS=never uv sync --locked --offline
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle data/raw/phase02-pilot-v1
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle data/processed/phase02-physics-v1
REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib XDG_CACHE_HOME=.cache .venv/bin/python -m pytest -q
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests
UV_CACHE_DIR=.cache/uv UV_PYTHON_DOWNLOADS=never uv build --offline --out-dir artifacts/phase02/rebuild-dist
```

Read-only plan:

```bash
.venv/bin/redshiftlab pilot-fetch --config configs/pilot.yaml --plan configs/pilot_plan.yaml --schema data/raw/phase01-schema-rest-20261225/schema.json --run-id review-only --dry-run
```

A deliberate local rebuild, without any new data access:

```bash
REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib XDG_CACHE_HOME=.cache .venv/bin/redshiftlab prepare --input data/raw/phase02-pilot-v1 --run-id phase02-local-rebuild --execute
```

Raw and processed data, environment, cache, build files and logs remain ignored local artifacts. Small metadata/evidence and source files are project deliverables; no public redistribution is performed. The [changed-file inventory](../research/evidence/phase02/changed_files.json) records the phase's source/config/document changes. No Phase 03 split, core acquisition, model, calibration or cosmology experiment is authorized by this handoff.
