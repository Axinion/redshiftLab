# Decisions, assumptions, and amendments

Date: 2026-12-25 UTC. Governing document: [master v1.0](../RedshiftLab_Master_Project_Plan.md). Protocol: [v0.1, prospectively approved by the researcher](protocol.md). The initial Phase 00 register is retained below. No final test exists; Phase 01 verified metadata and synthetic imports, while real catalog acquisition remains blocked.

**Status vocabulary:** “established” records user authorization or an observed engineering fact; “draft default” is a reversible prospective choice awaiting protocol review/development validation; “open” requires evidence by the named gate. None denotes scientific success. Future changes must append dated amendments, not erase history.

## Phase 00 decision register

| ID | Status | Decision or question | Reason/evidence | Resolution gate |
|---|---|---|---|---|
| D00 | Established | Preserve the master in the new `RedshiftLab/` project folder; do not initialize nested Git or modify other projects. | User authorized Phase 00. Existing parent workspace is a Git root with unrelated untracked projects; no RedshiftLab implementation was found. Master copied unchanged, 38,062 bytes, SHA-256 `e210ebc023637359504fa2de8342072ea3583e9867154350319799d89ac8ef88`. | Re-read/hash-check at every phase entry; retain versions if user revises it. |
| D01 | Draft question narrowed | Treat this as a DESI-specific empirical reliability benchmark/method replication, not new selection-weighting/conformal methodology or a first lensing connection. | Literature L01/L02/L09 overlap the broad contribution; L03/L04/L12 overlap calibration. Search does not prove novelty or that no closer study exists. | Researcher Phase 00 review; refresh closest literature before manuscript claims. |
| D02 | Documentation finding; live check open | Revise the illustrative query only after verifying actual service schema/joins. Prefer documented photometry coordinates/uncertainty spellings; avoid unnecessary target-table joins. | Source D02 identifies mismatches/unsupported assumptions in the logical template; dynamic explorer did not expose complete live schema. No executable SQL was written or run. | Phase 01 metadata/tiny-row probe or equivalent manual-import blocker report. |
| D03 | Draft refinement of master proportions | Reserve target adaptation from the training allocation: approximately 55/15/10/15/5 train/validation/calibration/test/adaptation, using whole disjoint blocks. | Four-way master proportions omit a dedicated adaptation allocation. This preserves validation/calibration/test budgets and avoids test-covariate fitting. Validation target labels are shared development supervision and disclosed. | Researcher review; Phase 03 feasibility/count/block audit before freezing. |
| D04 | Draft support default | Initial label eligibility `(0.001,1.5]`; model/grid support `[0.001,1.5]`, roughly 150 bins, explicit normalized bounded model. | Align restricted estimand and numerical support. This refines the master's illustrative 0–1.5 grid, not a measured optimal range. Boundary/tail/resolution diagnostics are mandatory. | Phase 02 development evidence; support frozen before Phase 03/final evaluation. |
| D05 | Draft calibration groups | Photometry-only bright/faint/invalid-r partition; median threshold from training-pool covariates. Operational 200/group calibration minimum with flagged global fallback. | Deployable assignment is essential; small groups need explicit handling. Count minimum is a planning guardrail, not a coverage/precision guarantee or scientific success threshold. True-z is diagnostics-only. | Researcher review and Phase 03 counts; exact policy frozen by Phase 06. |
| D06 | Draft resolution of H2 ambiguity | Primary controlled experiments shift training/calibration sources and keep the target reference test fixed. Shifted-test and natural-cohort tests are separate secondary analyses with their own fixed references. | Master H2 describes shifted tests while section 6 fixes the test under source selection. Keeping these experiments distinct prevents composition changes being mistaken for method effects. | Phase 00 review; exact selection formulas/realizations frozen Phase 03. |
| D07 | Draft replication choice | Phase 04 B1 is an unweighted neighbor-histogram method replication from L01 on DESI. Weighted training/calibration comparisons wait until Phase 06. | Fits existing B1 architecture and phase dependencies without importing a full historical pipeline. Original supplementary acquisition/compute has not been audited. | Phase 04 must record equation/method correspondence, all differences, tests, validation settings, and actual outputs. No exact-reproduction claim without original inputs/settings. |
| D08 | Draft probability/interval conventions | Bin masses have an explicit piecewise-uniform scoring representation. CQR uses an explicitly labeled nonnegative-score variant; quantile order repair and unbounded-rank policy must be frozen. | Avoid density/mass unit confusion and interval-to-PDF fabrication. Separate native continuous NLL, bin-mass NLL, common-grid NLL, continuous PIT, and randomized bin-label PIT. | Phases 05–06 scientific correctness tests before evaluation. |
| D09 | Draft radiation convention | Fixed reference H0=70, Om0=0.3, explicitly Tcmb0=0 K for simplified matter+Lambda geometry. | The master leaves radiation convention unresolved; Astropy documentation D10 explains this setting. This is a computational convention, not measured cosmology. | Phase 07 resolved-version behavior, analytic cases, and convergence tests. |
| D10 | Draft uncertainty interpretation | Paired evaluation-block bootstrap conditional on fixed fitted artifacts; report per-seed variation separately and use shared block draws across methods/seeds. | A bootstrap of predictions does not include refitting uncertainty, and repeated seeds are not extra independent skies. No object-iid primary uncertainty. | Phase 03 blocks; Phase 08 computation/instability report. |
| D11 | Open scientific/data choices | Exact class-specific label quality, photometric masks, primary flag behavior, cohort overlaps, acquisition sampling, PHOTSYS mapping, and sufficient blocks/counts. | Not inferable from documentation alone. `ZWARN=0` is insufficient evidence for all labels. Preserve the master default flags until verified; do not silently replace them. | Phase 01 schema, Phase 02 label/QA evidence, Phase 03 cohort freeze. |
| D12 | Open release choices | Software license, author/citation metadata, catalog reuse/export permissions, and exact acknowledgment text at release. | Data-source licensing is distinct from choosing a code license. No author affiliation or archival DOI is invented. | Before any redistribution/public release; submission policies checked at Phase 10. |
| D13 | Established policy; draft checkpoints | Versioned freeze: Phase 00 question, Phase 02 design details, Phase 03 held-out IDs, Phase 06 method/contrast policy, Phase 07 numerical validation, Phase 08 one planned final campaign. | The master permits pilot refinement but prohibits test-driven tuning. Identical deterministic reruns are integrity checks, not permission for iterative test selection. | Every handoff records exposure and amendments; later changes require independent holdout or exploratory labeling. |
| D14 | Draft quantile refinement | Include 0.025/0.975 when B3 reports 95% central intervals. | The master's quantile list is illustrative and lacks those endpoints while requiring 95% coverage. This supplies necessary endpoints, not an added model family. | Phase 04 feasibility and quantile-crossing policy; final freeze Phase 06. |
| D15 | Established Phase 00 boundary | Documentation and read-only reference verification only. Package, locks, configs, CLI, scientific tests, ignore rules for future data, and data probes remain Phase 01 or later. | User's phase-specific authorization and master roadmap. There are no datasets/checkpoints/secrets in the new project to protect with ignore rules yet. | Separate Phase 01 prompt after protocol review. |

## Open assumptions with evidence required

| Assumption | Evidence needed | Consequence if false |
|---|---|---|
| The anonymous query/manual-import route can deliver required bounded fields. | Live metadata/probe, service limits, equivalent provenance for manual input. | Document acquisition blocker; no fabricated access and no completed-science claim. |
| Pilot/core populations span enough sky blocks/classes for fixed partitions and subgroup analysis. | Counts, intersections, footprints, and source/target overlap summaries. | Adjust prospective design before freeze or report analyses infeasible. |
| Brightness selection depends on included observables for the chosen feature set. | Explicit deterministic mapping and synthetic selection checks. | Reclassify the shift; do not apply pure-covariate-shift guarantees. |
| Required dependencies and compact model fit ARM64/RAM/time limits. | Phase 01 dependency smoke tests; later measured resource profiling. | Use compatible small alternatives or reduce matrix transparently; no paid-resource workaround. |
| The grid is adequate for primary scores and geometric endpoint. | Validation-only refinement and analytic/numerical error tests. | Refine within budget before test; disclose residual discretization. |
| Data source labels/support justify chosen analysis range/cuts. | Literature plus development quality/sensitivity audit. | Amend restricted estimand before test freeze; do not claim deployment coverage. |

## Amendment template

Record: date/phase; previous protocol/version; changed decision; evidence/reason; affected comparisons/artifacts; whether any final outcomes/covariates were exposed; scientific/resource implications; researcher review/authorization; replacement version/hash where applicable. User approval is not inferred from elapsed time or a completed file write.

No master text was amended in Phase 00. The draft refinements above remain visible for review; acceptance must not be represented as already given.

## 2026-12-25 — Phase 00 approval and Phase 01 decisions

The user explicitly approved protocol v0.1 and authorized Phase 01 only. The Phase 00 draft defaults were accepted prospectively; pilot-dependent scientific decisions still require their stated evidence/freeze gates. No master text changed.

| ID | Decision / evidence | Status and boundary |
|---|---|---|
| D16 | Use Python 3.12 (actual 3.12.9 ARM64), uv's resolved lock, pandas, and CPU. Pin the actually observed hatchling build backend at 1.33.0. Optional ML/accelerator dependencies deferred. | Imports, offline sync, wheel/sdist, lint/format, and 51 offline tests pass. No Python 3.11 or model-performance claim. |
| D17 | Scope CLI implementation to bounded schema/probe/manual import/validation and bundle revalidation; later scientific commands explicitly refuse execution. | Phase 01 only. Larger planning configs cannot acquire data. Default catalog request is five rows; hard maximum remains 100. |
| D18 | Adopt the documented official `/query/schema` JSON metadata route and `/query/query` SQL endpoint after TAP timed out. Use only the public anonymous protocol identifier, never personal/saved credentials. | Live metadata confirms 107/103 columns and required names/types. All catalog routes attempted remain unverified due errors. No fabricated source access or query-success claim. |
| D19 | Resolve format ambiguity by inspecting response content and validating CSV, rather than rejecting HTML MIME labels alone. Retain bounded rejected bodies and failed-validation raw responses. | Regression checks added. The first earlier rejected catalog body was not retained; its contents/count are unknown. Subsequent catalog/minimal diagnostics returned 502. |
| D20 | Keep identity/measurement checks and provenance in Phase 01, while deferring physical transforms, scientific quality cuts, spatial splits, and models. | Synthetic engineering checks only; no astronomical findings. The real acquisition gate remains open before scaling in Phase 02. |
| D21 | Use the master's explicit acquisition-blocker branch for Phase 01 handoff. | Scaffold checks pass and detailed blocker evidence is recorded. Phase 02 still needs separate authorization; no bulk fallback or full-catalog download was attempted. |

The live schema omits direct photometry PHOTSYS and zpix OBJTYPE. Required uncertainty aliases and photometry coordinates are verified as metadata. Do not silently insert unsupported fields or a target join. Actual boolean row rendering, filter/join execution, global cardinality, class quality thresholds, and source sampling remain unresolved. See [Phase 01 handoff](../docs/phase01.md).


## Phase 02 prospective decisions (2026-12-25 UTC)

The researcher approved Phase 01 and authorized Phase 02 only. Access was resolved before pilot extraction with an immutable five-row live matched bundle. Freeze a 10,000-source-row pilot, 250 source rows per Main/program/NSIDE8 stratum, sequential requests, a deterministic shuffled list of sky blocks, and no global random sorting. Extract source rows before a left photometry join; count unmatched rows and reject one-to-many joins. This is a deterministic convenience pilot with unknown inclusion probabilities, not a prevalence estimate. All queried coarse sky blocks and all earlier probe objects are development-exposed and must be excluded from future final testing.

Published DR1 BGS/LRG quality is available from Data Lab: Main GALAXY, primary, ZWARN=0, good coadd fiber status, restricted redshift, and DELTACHI2>40 for BGS bright/faint or >15 for LRG. ELG quality requires [O II] signal-to-noise, absent from the verified schema. Retain all raw rows and baseline audit rows, but exclude ELG-only/unclassified objects from the reference-quality cohort rather than inventing a substitute criterion. Record memberships and overlaps. This is an explicit limitation of the pilot reference population requiring researcher review at this gate, not evidence that ELG quality has been validated.

Derive PHOTSYS from the documented DR9 release codes: 9010/9012 south, 9011 north. Unknown codes are flagged and excluded from the DR9 cohort. Permissive optical mask excludes bits 1,10,12,13 (bright star, fitting bailout, large galaxy, cluster); strict sensitivity also excludes 0,2–7,11. Require positive optical observation counts, not positive flux. WISE bright-star masks invalidate affected WISE measurements, not whole rows. Quarantine all repeated imaging identities and repeated (release, brickid, brick_objid) keys rather than picking an arbitrary record.

Extinction-correct flux and inverse variance consistently; retain negative flux. AB magnitudes/colors exist only where corrected flux is positive and the measurement is valid. Any pilot asinh/imputation/scaling fit is tagged pilot_development, uses only explicitly supplied fit IDs, and cannot serve as the later core training transform. No Phase 03 split, model, or calibration is constructed.


### Phase 02 query-plan correction, before remaining extraction

The inline source subquery repeatedly timed out for NSIDE8=102/dark after 1,250 source rows were retained. An independently saved five-row check succeeded using a PostgreSQL MATERIALIZED CTE for the same indexed sky partition, followed by the identical target-ID ordering and source/outer limits. New batches use this optimization; existing batches retain their exact original SQL. Each batch records the actual query and strategy, both are reconstructed offline. The scientific sampling plan, predicates, seed, sky order, source caps, and join are unchanged. No failed partition is skipped. Failed requests and bounded resumptions are logged; network time is reported separately from physics runtime.


Operational acquisition guard: at most 20 persisted failed source requests across resumptions, each with at most one transport retry; then stop with partial evidence rather than retry indefinitely. Successful batches are reused without network access. The 96-stratum plan bounds distinct logical queries; retries/resumptions are counted separately in the handoff. A 250-row real physics smoke check passed before full-pilot processing. No missing partition is replaced with a convenient alternative.


### Phase 02 outcome and stop

The persisted failure budget was exhausted at 2,750/10,000 source rows. One earlier failed source invocation has log-only evidence, so total observed failed source invocations are 21 (20 persisted); report both counts. A separate bounded asynchronous transport diagnostic also failed with HTTP502 before a job token/data was received. No further network attempt is made. The verified prefix is sealed with status partial and completeness false, then processed/reproduced offline. This is not acceptance of a reduced target or completion of the original plan. The gate remains pending; any later acquisition campaign/continuation must be explicitly documented and preserve this history.

The actual raw audit has 230 zero LS_ID/RELEASE records and one repeated positive imaging identity on two targets. The conservative duplicate flags include both kinds, hence 232 ambiguous rows, overlapping the invalid-identity reason. The identity supplement makes this distinction; no claim of 232 duplicated galaxies is valid. The final reference's target/imaging/brick keys are unique. All source/imaging HEALPix indices agree. No final test was constructed.


## Phase 02 campaign 02 authorization and prospective bounds

2026-12-25 UTC: researcher explicitly requested “Continue Phase 02 with a documented, bounded acquisition campaign to complete the 10,000-row pilot. Preserve the existing snapshot and failure history, rerun validation, and stop at the Phase 02 acceptance gate.” This authorizes a new campaign, not a silent reset of the historical failure count. The original 2,750-row sealed snapshot, processed run, 20 immutable failures and initial log-only failure remain unchanged; a before/after hash inventory checks preservation.

Campaign `phase02-pilot-v2` references the 21 existing batch bundles, then resumes the identical frozen sampling plan at the next stratum. No prior data is re-downloaded, no failed/empty stratum is skipped, and no quality or scientific selection rule changes. Complete at 10,000 total source rows (at most 7,250 newly acquired), with at most 75 remaining distinct strata, 40 newly failed source invocations, 45 minutes wall time and one sequential worker. Existing per-request timeout 20s/retry=1, 250-source-row batches, 1 MiB response and 64 MiB aggregate logical data bounds remain. At most 230 new transport attempts follow from 75 possible successes plus 40 failures, each at most two attempts. The immutable campaign start fixes the deadline across resumptions. Data/artifact cap remains 5 GB. Stop at the earliest cap or success; no cap expansion without a documented new decision.

The completed raw index will reference the parent manifest/hash and reused prefix; verification must recursively verify that parent and every historical failure, exact prefix equality, new source queries, identities and counts. New physics/EDA outputs use a new run ID; the old processed snapshot is retained. Final validation repeats quality, duplicate, physical/feature, exposure, reproducibility and resource checks over all 10,000 rows. No model or Phase 03 split is authorized.


### Continued-pilot mapping-path correctness fix

The completed 10,000-row raw snapshot verified successfully. The first physics rebuild stopped before output creation because the pipeline assumed the first mapping lived in `<new-run>-b000`; continuation deliberately inherits that batch from the parent. Resolve both preparation and reproduction mapping paths through the verified first batch record, and add end-to-end continued-pilot preparation/reproduction to the regression test. No source data, physical formula, quality policy, or sampling rule changes. Preserve the failed attempt's log/benchmark, then rebuild a new immutable processed run.


### Campaign 02 outcome and acceptance gate

The fixed campaign completed exactly 10,000 source rows, including the unchanged 2,750-row prefix, within 527.52 seconds and two newly failed invocations. It used 49 new successful logical strata and 2,921,761 response bytes, within all frozen bounds. All 191 original raw/processed/log files remain byte-identical. Original and new failure histories are separately linked; there are 23 observed failed source invocations across both campaigns (22 persisted, one initial log-only). No stratum was replaced or old row re-downloaded.

Global combined-data QA excludes 666 zero-ID records and all 12 rows sharing six positive imaging keys; the retained reference's target/imaging/brick identities are unique. The reference has 5,327 objects; strict imaging sensitivity has 4,964. All 90 tests, full-data physical/feature/exposure assertions, offline reproduction and resource checks pass after the recorded mapping-path correction. This is Phase 02 engineering evidence, not a hypothesis result or a new claim of all-class label quality. Stop for researcher review; no Phase 03 authorization is inferred.


## Phase 03 authorization and prospective freeze — 2026-12-26 UTC

The user approved Phase 02 and explicitly authorized Phase 03 spatial splits/selection benchmark, preserving all pilot exclusions and stopping at the Phase 03 gate. Existing 10,000 rows are all development-exposed and cannot be relabeled as a final test. Necessary dependency: acquire a new bounded 100,000-source-row frame (the master's initial core planning size), outside all 37 exposed NSIDE8 cells, with exact target/imaging/brick exclusions applied before role assignment. This is within the authorized split task; no model/core experiment is run. Original raw/processed bytes and the master are inventoried/preserved.

Freeze the acquisition before any fresh label inspection: documented convenience rectangles RA80–260/Dec0–70 and RA0–50 or300–350/Dec−20–30, ten-degree grid, converted to unique NESTED NSIDE8 cells, excluding all exposure cells, sorted then shuffled with seed20261225. Bright/dark source-before-LEFT-JOIN queries, ascending target IDs, at most1000 source rows, response cap1MiB, timeout20s/retry1, one worker. Stop at100,000 source rows, all candidate strata,40 failed invocations,128MiB logical responses or3600s, whichever first; immutable start fixes deadline across resumptions. Never skip a failed/empty stratum or query a full catalog. Rectangles are a defined convenience frame, not an assertion of the survey footprint.

Use NSIDE8 for conservative coarser spatial holdout, with a pilot-only NSIDE8/16 occupancy comparison recorded. Exclude the entire pilot coarse cell from every role, not only test. Assign roles using exact identities/positions and pre-quality raw group counts; no redshift value or label-dependent allocation. Whole-group seeded count balancing targets55/15/10/15/5 train/validation/calibration/test/adaptation. Fixed eligibility is then applied automatically; no outcome-driven repartition if post-quality counts differ. All shared imaging identities are quarantined before assignment, no arbitrary first row. Final-test/adaptation redshifts and metadata stay in private label artifacts; default loaders refuse them. Automated fixed QA is allowed; no human-readable final-test redshift EDA, predictions or metrics.

Freeze approved brightness-selection defaults: training-pool median/IQR andq75, moderate floor.25/slope2, severe floor.05/slope4, support gap aboveq75, invalid/nonpositive-r category probability1. Three selection seeds17/43/101, independent train/calibration draws, matched-size uniform controls per condition and role. Validation/test/adaptation IDs remain fixed across variants. Primary r-bright/r-faint groups use the training median; calibration minimum200 flags global fallback when sparse. Natural secondary direction is South-source→North-target with source-domain calibration and dedicated North adaptation; no flip based on test outcomes. No ratio model/weights or predictive model is fitted. Report probability/occupancy/oracle-ESS diagnostics only on source and adaptation covariates, never test labels.


### Phase 03 source projection optimization

The first fresh-frame partition returned four gateway/timeout failures without a verified row. Pause the active request (recorded as an unsuccessful interrupted invocation, attempt count unknown <=2) and materialize only the verified spectroscopy columns used in the output rather than all107 source columns. Predicates, target-ID ordering, source/join limits, field mapping and sampling plan remain identical. Record compact/wide query variants and reconstruct the exact SQL offline. The original start/deadline and five unsuccessful invocation records remain; no budget reset or partition replacement. This is a transport/query-memory optimization before any fresh outcome inspection.


The compact source projection still returned gateway failures before any fresh row. Preserve those attempts and the second operator interruption. Replace the photometry join with a correlated LEFT JOIN LATERAL subquery capped at two matches per target, preventing a full photometry hash scan. For a unique photometry mapping this is equivalent; two matches suffice to trigger the existing duplicate-join halt, never arbitrary selection. Record the lateral query variant. The same source strata,1000-row cap, target-ID order, projected columns, config, deadline and total failure budget remain fixed. No fresh outcome is inspected and no partition is skipped.


### Phase03 actual outcome and stop — 2026-12-26 UTC

The fresh campaign exhausted40 unsuccessful catalog invocations:38 returned errors and2 were explicitly interrupted during query optimization. No fresh row/batch validated. Three separately bounded service/TAP/occupancy diagnostics also failed. This establishes an observed acquisition blocker, not zero source occupancy or a universal outage/account requirement. Preserve all attempts and immutable start/deadline; do not reset a cap or replace the first stratum. The official catalog-model fallback did not establish the complete matchedDR9 contract and was not downloaded/substituted.

All104 offline tests/package checks pass. Synthetic whole-group/selection/replay/label-guard and mathematical checks are engineering evidence only. Actual new role IDs/counts, train thresholds and test manifest remain unavailable. All459 original raw/processed files are byte-preserved, and the real Phase02 data still reproduce under the final refactored query factory. No pilot row was promoted to test. Stop at the blocked Phase03 gate; future acquisition requires a documented bounded continuation, and no Phase04 model is authorized.


## Phase 03 campaign02 authorization and pre-access bounds — 2026-12-26 UTC

The user explicitly requested a documented bounded continuation to resolve fresh data access, complete the spatial splits/selection benchmark, preserve pilot exclusions/failures, and stop at the Phase03 gate. Preserve the exhausted original start,40 unsuccessful invocations and failure-only outcome byte-for-byte; this is a separate authorized campaign, not a reset. A before inventory also covers the old acquisition logs and all existing raw/processed files.

Access gate: at most8 diagnostic HTTP attempts,20s each,300s wall budget, using only already-exposed pilot identities or metadata. Compare available documented transports before repeating a costly catalog query; never print fresh redshift outcomes. Bulk begins only after source and matched photometry responses validate. Preserve the original100,000-row frame,196 candidate cells/order,37-cell pilot exclusion and fixed quality rules. New catalog budget is20 unsuccessful invocations,3 consecutive transport failures,3600s and128MiB logical responses, one worker. Per-request responses remain<=1MiB. No global catalog, new dependency, paid resource, model fitting or Phase04 action is authorized. Any transport/paging optimization must preserve the same ordered source sample and exact join checks, with actual requests/hashes recorded.


### Phase03 campaign02 access outcome and stop — 2026-12-26 UTC

The eight bounded diagnostics all timed out (curl28, no HTTP status/header/body),207.21 seconds from immutable access start to last diagnostic. Exact exposed pilot IDs were used; no fresh row or test outcome was inspected. The spectroscopy/photometry access gate did not pass, so do not start the prospective100,000-row frame or create real manifests. None of the new bulk failure/row/wall budgets was spent or reset; the three-consecutive-failure bound remained an unexercised campaign rule rather than an added CLI capability. No source-code change was needed or made.

Seal a separate immutable access outcome with all eight diagnostic manifest hashes and the original exhausted outcome hash. Preserve641 inventoried historical data/log files, every pilot exclusion and the master.104 offline tests/package checks and original real pilot reproduction pass. Stop at the blocked Phase03 gate: actual real role counts, thresholds, selection IDs and final-test manifest remain unavailable. Timeouts do not imply zero occupancy, a general outage, unsupported POST, required authentication or failure of scientific hypotheses. No further access attempts or Phase04 work are authorized by this stop record. See [handoff](../docs/phase03_campaign02.md).


## Phase03 alternative official routes investigation — prospective bounds, 2026-12-26 UTC

The user explicitly authorized a bounded investigation of alternative official data access routes. Preserve both exhausted campaigns, every pilot exclusion and all historical data/log bytes. Freeze configs/phase03_routes03.json before research:30 minutes wall,32 web search/open/click operations,16 direct HTTP attempts with20-second timeout/no retry,2MiB/request and16MiB total metadata bodies, one worker. Catalog probes, if a contract verifies, are limited to5 already-exposed pilot identities per route/20 total; metadata/header checks precede rows. No fresh source rows, spectra, full catalogs, new dependencies or paid resources in this investigation. The current request is investigated without silently initiating another100,000-row campaign.

Check official release/database/archive documentation, metadata-only file schemas and other officially linked interfaces. A candidate needs pinned DR1 primary/quality/identity semantics plus complete matchedDR9 flux/error/transmission/mask/identity contract, exact join/cardinality audit and bounded reproducible subset access. Missing fields or different parent populations are not filled or treated as equivalent. Existing sampling/order/quality/exposure rules stay fixed. Report route-specific evidence and real gate status; no Phase04 work.


### Official routes03 outcome — 2026-12-26 UTC

The new investigation sealed within646.25 seconds at16 direct HTTP attempts and32 requested research operations, preserving both prior exhausted outcomes. Anonymous AWS/European aligned FITS header access succeeded;40,320 FITS metadata bytes were retrieved with no table rows. The complete actual AWS header has136 columns and lacks16 current extraction fields. An official matched-photometry supplement is a concrete follow-up candidate; live schema/joins and bounded selection must still verify. Do not relax field/quality/primary/exposure rules or interpret metadata access as a passing fresh-data gate.

The first HEAD's curl63 was a client size check of the advertised full object; preserve its HTTP200 headers and normalize captured HEAD output as headers, not catalog bytes. European HEAD and range metadata differ; use validated Content-Range/payload. Primary-header equality and ETag continuity are not whole-file checksum verification. No full catalog, spectrum or row probe was acquired. Preserve726 historical files, source/lock/master and every pilot exclusion.104 offline tests and original pilot reproduction pass. Stop at the blocked Phase03 acceptance gate; no later phase or new network budget follows. See [handoff](../docs/phase03_routes03.md).


## Phase03 supplement04 prospective bounds — 2026-12-26 UTC

The user authorized a bounded campaign to verify the official DR9 supplement live schema,joins and extraction path, preserving all pilot exclusions/failures and stopping at the Phase03 gate. Freeze configs/phase03_supplement04.json before network access:45 minutes,256 direct HTTP attempts,20-second timeout/no retry,12 unsuccessful attempts,3 consecutive failures per route,16 documentation/repository operations,2MiB per response and16MiB aggregate,one worker. These are separate prospective bounds, never a reset of exhausted campaigns.

Prespecify five positive-identity pilot objects in the first available NSIDE4 file using exact existing IDs/positions only. Full-row reads are restricted to those already-exposed objects after live schema/identity verification. At most160 identity-only navigation requests/2048 exact TARGETID values may establish a bounded selector; unknown photometry and labels remain closed. Verify order from official construction semantics and live identity diagnostics before binary search; stop on contradictions. No fresh-frame rows, full catalog, spectrum, new dependency, paid resource, model or later-phase work. Preserve all old raw/processed/artifact hashes and the master.


### Supplement04 navigation refinement, before source metadata reads

The pinned DESI0.60.2 v1 builder explicitly sorts the global catalog by SURVEY,PROGRAM,HEALPIX,TARGETID. This provides a concrete source-index path absent from current v2 code; do not confuse those versions. Prospectively document configs/phase03_supplement04_navigation.json before its first request: allow only the contiguous25-byte identity/partition tuple, sharing the existing160-navigation/2048-value caps and all original budgets/deadline. The original plan and pre-refinement reader are retained in immutable bundles. No new full-row allowance, fresh source row, unknown photometry or label access; no scientific sampling/quality/exclusion change. First validate live source header blocks/ETag against the earlier verified schema. This routine extraction-path check remains within the user's authorized campaign.


### Supplement04 verified probe and closure — 2026-12-26 UTC

The live Ironv1.1 shard declares183 columns; all32 mapped photometry fields were checked for five frozen exposed objects.80 successful HTTP206 requests transferred51,393 bytes, including61 identity-only lookups and five full records. Exact identities and all160 value comparisons pass, with an independent Astropy decode and cached binary-search replay. All objects are RELEASE9010 in one NSIDE4 shard; no global join/order/completeness claim is warranted. No fresh-object photometry or label was opened.

The planned source-metadata command did not execute: automatic approval review could not complete after a usage limit. This is separate from remote HTTP failure (none occurred). During the interruption, the original deadline19:30:04 UTC elapsed; the user's generic continuation did not reset it. Close network work, preserve the unused prospective source refinement and record the source-index dependency as unexecuted. Offline validation/handoff may finish after deadline; do not claim closure itself was within45 minutes. All executed direct requests were within it.

Preserve862 historical data/artifact files, all pilot exclusions, the master and source/lock hashes.104 offline tests and original pilot reproduction pass. Photometry lookup verification is complete for this probe; real fresh-frame/split/selection gate remains pending. No new network budget or Phase04 work follows from the handoff. See [current handoff](../docs/phase03_supplement04.md).


## User-directed source-only continuation after supplement04 closure

The user said continue after the automatic execution-review failure. Interpret that as authorization to finish the pending source-path check through the normal approval path with a separately documented20-minute window. Preserve the expired original start,outcome and all80 successful requests; do not revise their historical deadline or outcome. Freeze configs/phase03_supplement04_resume.json:at most96 additional HTTP attempts,while sharing the original256 total,160 navigation-request/2048-value,16MiB,12-failure/3-streak caps. No additional full rows,fresh source objects or labels. If automatic review remains unavailable,record the failed execution and stop; no alternate network tool is used to bypass it.


### Source-only continuation metadata decoder correction

Normal automatic approval review became available again; the first two live source header blocks matched the earlier pinned schema/ETag. The first25-byte metadata tuple used NUL-padded ASCII strings, causing the local space-only decoder's strict membership assertion to fail. Preserve the failed report, original script, header binding and diagnosis in an immutable local-failure bundle before correction. Strip trailing NUL/space padding explicitly and rerun with cached successful requests under the same continuation deadline and cumulative caps. No raw response, scientific predicate, ID, sample order or unknown outcome changes. This is not a remote service failure.


The corrected source decoder was accidentally retried in a default-sandbox command. Cached metadata replayed, then invocation083 failed DNS(curl6/HTTP000/zero bytes). Preserve it in the cumulative failure budget and a separate local execution-mode failure record; do not infer a general service problem. This deviated from the declared escalation mode; restore require_escalated for the next execution. No new data was obtained by that unreviewed invocation.


### Source-only follow-up verified and sealed

The approved rerun, with trailing NUL/space decoding corrected, verified live source metadata order for the bounded probe, all five known keys and both exposed coarse-partition boundaries.87 distinct25-byte tuples were read; no source outcomes, new full rows or fresh scientific measurements. Preserve both local failures and the earlier approval-review/expired-campaign history. The follow-up used90 of96 allowed additional invocations(89 successful,one DNS failure),7,935 body bytes and332.74 seconds. Cumulative170 HTTP attempts,149 navigation requests,413 budgeted values and59,328 bytes remain within original caps; no additional full row was permitted.

All1,619 follow-up-baseline files remain unchanged. Metadata lookup is verified, but global uniqueness/order, source filtering, full batch acquisition and100,000-row resources are not. Physical HEALPIX order must not replace the frozen coarse-cell ascending-TARGETID source sample. Stop at the Phase03 gate with actual real manifests unavailable; do not begin Phase04. See [latest handoff](../docs/phase03_supplement04_resume.md).


## Phase03 fresh FITS campaign05 authorization and prospective bounds

The user explicitly authorized implementation and bounded fresh acquisition through the verified official route, actual spatial/selection artifacts, preservation and Phase03 stop. Preserve all previous outcomes; freeze configs/phase03_fits05.json before fresh data. Keep original196 cells/order,bright/dark,1000-row source caps,100000 total,exact exclusions,quality and split/selection defaults. New transport limits:12000 HTTP attempts,20 failed invocations/3 consecutive,20s/no automatic retry,one worker,2h immutable acquisition deadline,1MiB/request and3GiB physical response bytes. Canonical selected CSV remains<=128MiB. Initial data/artifact storage remains5GB and target RSS4GB.

The physical response budget is explicitly larger than the exhausted SQL campaign because FITS access transfers bounded source partitions and cached full-record photometry pages; it is not a scientific sample increase or a reset of earlier budgets. Source partitions are capped200000 raw records and streamed1024 at a time; photometry pages256 records with64-page memory cache. No complete remote catalog/object is downloaded. Profile the first nonempty fresh stratum, retaining it as blinded acquisition input; continue only within the frozen budgets. No human-readable fresh redshift EDA, model, calibration or later-phase work. Implement and test exact sampling/joins,immutable range/reservation lineage,offline replay and label-safe verification before scale-up.


### Official source science-target correction, before any fresh canonical batch/role map

The first fresh stratum halted because all1000 lowest raw TARGETIDs were negative. A cached membership-only audit(no redshift values or prediction/test outcomes) found that those records have blank/SKY OBJTYPE,while science TGT records have nonnegative IDs. The old DataLab proxy lacked OBJTYPE; the newly available official source exposes it. Apply the master's explicit OBJTYPE='TGT' condition before the unchanged per-coarse-cell ascending-TARGETID cap. This resolves the intended science-target population instead of promoting sky noise or silently dropping invalid rows after the cap. No pilot exclusion, BGS/LRG quality threshold, spatial/selection parameter or role has changed. The native source membership is now explicitly more exact than the earlier proxy and that difference is disclosed.

Preserve configs/phase03_fits05.json,start,all ranges,halt and pre-correction reader code in phase03-fits05-target-contract. Revised configs/phase03_fits05_science.json uses a new run identity with the master's science-target predicate; canonical parent prefix is empty. Reuse and hash-link every successful parent range and count its requests/bytes/failures toward the same cumulative caps. Inherit the original start/deadline; no clock/budget reset or skipped stratum. Re-run source semantics tests,then resume the same first stratum.

### Phase03 campaign05 measured transport amendment — 2026-12-28 UTC

The master’s OBJTYPE=TGT correction was applied before the source cap, with zero canonical rows under the earlier proxy. The first valid blinded stratum sealed1000 source rows at130809856bytes peak RSS and77162146 cumulative physical bytes. Continued checkpoint sealed4000 rows/10 batches; all674 requests (including122 inherited) and225604390 recorded body bytes remain in `phase03-fits-frame-v2-checkpoint`. One operator-interrupted request is a retained failure; its curl temporary body/header are frozen separately. Unknown unrecorded transfer is bounded conservatively by1MiB rather than claimed zero.

Before further network work, `configs/phase03_fits05_compressed.json` freezes stdlib HTTPS keep-alive plus lossless gzip archival. Bounds:24000 cumulative attempts,8GiB physical response bodies including1MiB unknown allowance,3GiB archived response bodies, unchanged5GB working/RSS4GB guards,1MiB/request,20 failures/3consecutive, original7200-second deadline from02:33:09UTC. No new dependency/provider/paid resource. Original sample100000,196 cells/order,1000caps,TGT predicates, masks,role/selection seeds and all pilot exclusions are unchanged. The4000-row canonical prefix is inherited byte-for-byte; no outcome EDA or reseeding is allowed. The two old starts/plans/halts and previous campaigns remain immutable. Resource bounds are explicitly revised from the measured physical-profile bottleneck, rather than silently reset.

Campaign05 independent-decoder preflight: the first wrapper required three photometry shards in the4000-row checkpoint, which actually contains two. Its value-comparison loop completed, then the coverage-count assertion failed. Original recipe, failure log and final-validation recipe are sealed in `phase03-fits05-decoder-preflight-failure`. Corrected preflight covers one1024-row source range and two256-row photometry ranges; final full-frame validation retains its independent third-shard requirement. This check setup correction changes no acquired bytes, sample, role or outcome access.

Transport accounting clarification: `retries=0` means no hidden retry inside an HTTP invocation. Extractor recovery may re-enter the same unfinished logical batch with all prior successful ranges cached; every new HTTP attempt is separately reserved and counts against cumulative request/failure/deadline limits. Data/identity/schema contradictions halt rather than trigger a different stratum. The original documentation's shorthand “no automatic retry” referred to the HTTP client, not this bounded recorded batch recovery. A local default-sandbox process-inventory command was denied (`ps: operation not permitted`); no HTTP occurred. The subsequent normally reviewed checkpoint signal reached only the task-owned acquisition driver.

### Phase03 campaign05 core freeze and secondary limitation — 2026-12-28 UTC

Actual100000-source-row acquisition and native replay succeeded. Freeze `phase03-benchmark-v1` at manifest SHA256 f3aacc36f8f5dae5341fa60cfd2dc7961cfd67034c78383fa0a3844240d316af:59951 eligible objects in29/8/5/8/3 role blocks. All18 known-probability selections and same-size controls reproduce; no source/QA/selection/role seed was changed against outcomes. The two new connection closures (r04718/r06931) returned no captured headers/body and recovered on separately recorded invocations; preserve them with the earlier operator interruption, source-contract failure and preflight coverage-count failure.

Natural South→North counts are not uniformly adequate: North validation is empty and North adaptation has one block. Preserve and report that prespecified limitation. No post-quality reseed, direction flip, target-label exploration or borrowing is authorized. The controlled primary construction is verified; a later natural-direction tuning/adequacy decision remains unresolved and must precede any such experiment. No predictive/scientific finding follows from these acceptance diagnostics. Stop for researcher review at Phase03; no Phase04 implementation starts.


## Phase04 authorization and prospective baseline freeze

The user requested “move to next task” after the completed Phase03 handoff. This is treated as authorization to advance to Phase04 and acceptance of the core Phase03 construction for development. It does not authorize Phase05 or silently resolve the North validation/adaptation limitation. The primary baseline plan and scientific choices are frozen in configs/phase04.json and research/phase04_protocol.md before development-label access. All historical snapshots and failures are inventoried; no master/split/source-selection rule changes.

Use the three moderate matched random controls, all four baseline methods and paired F1/F0 inputs, bounded two-candidate grids, train-only preprocessing, validation tuning and conditional validation-block summaries. B1 matches the unweighted Eq.11 estimator with its Eq.7 validation risk on DESI; original-paper numerical reproduction is outside the approved plan. B3 uses ascending quantile rearrangement, reports raw crossing/pinball, and is not a PDF. Native quantile/point predictions are never clipped. Safe numerical HGB export is tested against the pinned library. No label access outside train/validation, final test covariates, raw outcomes, calibration/weighting/density-neural/cosmology experiment or new data acquisition.


### Phase04 actual outcome and gate

The frozen profile passed; its engineering projection was conservative (902.57s planned estimate versus194.06s measured core wall time). All six full cells completed with no failed model fits; selected k64/31 leaves are bounded-grid choices. All B1/B2/B3 validation normalized RMSE values improve over B0; other metrics and B3 undercoverage/crossing are preserved. No tuning grid was expanded, calibration applied or test role accessed. The original packaging filter assertion and correction are separately retained. Full replay/120 tests/preservation pass. See docs/phase04.md and research/evidence/phase04/validation.json. Stop for Phase04 review; Phase05 is unauthorized.


## GitHub source-control authorization after Phase04

The researcher explicitly requested committing and pushing to https://github.com/Axinion/redshiftLab.git. The remote was verified empty and the connected integration has write access. This authorizes a dedicated local Git history for the project and supersedes the earlier no-Git-initialization/commit boundary for this operation only. The shared parent repository and sibling projects stay untouched. Source/config/protocol/synthetic fixtures and bounded evidence summaries are included; local raw/processed data, model/artifact archives, environments, secrets and large preservation-before inventories remain ignored and unchanged. Scientific acceptance metadata remains historical; no Phase05 or data redistribution is authorized. See docs/version_control.md.


### GitHub publication access correction

The initial integration write returned403 Resource not accessible by integration. No remote file/commit was created by it. Contrary to the earlier restricted-network result, network-enabled gh auth status verified the existing Axinion keyring session. The earlier stale-login inference was incorrect. Use native Git push with the authorized existing session; no credentials are read into outputs/files. Source-only export tests passed120/120 in56.77s; code and raw scientific archives remain unchanged. A single-call upload-payload read was truncated by the tool and failed JSON parsing before any remote mutation; bounded chunk reads reconstructed the reviewed payload. Native Git is now the publishing transport, so no API payload is submitted.


## Phase05 prospective decisions and authorization

The explicit Phase05 prompt approves Phase04. Freeze configs/phase05.json and research/phase05_protocol.md before real P1 fits. Use existing NumPy/SciPy for a64/64 tanh3/5-component normalized truncated-Gaussian MDN; no optional torch installation. Bounded centers and scales[.005,.5] keep training/inference normalizers well-conditioned, a disclosed flexibility constraint. All12 candidates use the same six Phase04 random-control F1/F0 cells, train-only preprocessing and validation tuning/early stopping. Fixed150-bin primary scores plus300/600 sensitivity, exact within-bin CRPS, separately named NLL/PIT representations, honest zero-mass infinities. Calibration/test/adaptation labels and test covariates stay closed; natural direction stays deferred.

Old Phase04 source metadata remains historical. Its compatibility replay now reports recorded/current source hashes and exact_source_snapshot=false when newer code is used, while verifying input/state hashes and recomputed outputs. This supports continued functional replay without inventing an identical historical source tree. No old manifest is modified. New Phase05 replay pins its own full source snapshot.


## Phase05 CDF roundoff correction, before diagnostic replay

The first acceptance check found one omitted PIT observation in the nonselected F0/seed101/three-component candidate: floating accumulation produced a CDF just above1. Preserve phase05-density-v1, its models/checkpoints, original report/package, failed validation recipe/log and phase05-pit-roundoff-failure. This is a numerical diagnostic failure, not a refit or scientific-selection revision. Apply a declared1e-12 unit-range tolerance: larger violations raise, smaller deviations project to[0,1] with exported masks/counts. Do not rescale masses, smooth zero-density bins or alter labels/CRPS/quantiles.

configs/phase05_diagnostic_repair.json authorizes a no-refit descendant phase05-density-v2 within the original00:54:42.700526–02:54:42.700526UTC campaign on2026-12-29. The250MB artifact cap now counts both retained generations together. Every original trained parameter/checkpoint/fit-ID byte and selected component count must match; all non-PIT scientific metrics must reproduce exactly. Synthetic saturated-tail and beyond-tolerance checks pass, and the integration test forbids fit during the repair. Preserve the original source and source identity rather than relabeling it as the corrected code. Phase06 and final-test access remain unauthorized.


### Phase05 completed diagnostic repair and gate

The correction replay completed without any fit or reselection; original weights/checkpoints/fit IDs and non-PIT scores remain byte/numerically identical. Exactly one nonselected-candidate grid-PIT repair, no selected/native repair. All12 candidate histograms account for9017 observations. The original campaign clock is795.21s at descendant completion, without reset. All126 tests, six density replays,24 old-baseline compatibility replays and69898-file preservation pass. Original fitting source505be309... and corrected diagnostic source54c6afd5... remain distinct. See docs/phase05.md for actual metrics/resources. B1 and P1 use different validation selection losses, both reuse validation for diagnostics, several neural fits hit80 epochs and North validation is empty; do not claim an independent winning method or calibrated coverage. Stop for Phase05 review; Phase06 remains unauthorized.


## Phase06 prospective design and authorization

Explicit Phase06 approval supersedes historical stops. Use the unchanged benchmark, moderate biased sources and equal-count random references, F1/F0 and the three original seeds. No new architecture search. Ratios use only photometry and dedicated adaptation covariates, with whole-block independent domain fit/Platt/held-out rotations and balanced effective priors; explicitly correct prior odds. Use global training-weight normalization once, with raw/cap5/cap20 ablations and all validation outcomes retained. Only three adaptation blocks are available: reliability is uncertain, even after fitted probability calibration. Severe/gap diagnostics do not claim support recovery; future fits remain prospective.

Fit B2 residual and B3 nonnegative global/group CQR only after immutable predictor freeze; freeze all thresholds before Stage B assessment. Minimum200 group rows and global fallback are fixed without outcome tuning. Impossible finite ranks are unbounded. Intervals are not densities; weighted conformal/CDF recalibration are deferred optional methods. Validation reuse, spatial dependence and conditional shift preclude unconditional coverage guarantees. Final comparison freeze precedes any future final-test opening. Phase05 replay now reports source compatibility rather than requiring the newer full source tree to equal its historical tree; all original hashes/states remain untouched.


### Phase06 measured outcome and gate

The fixed campaign and scoped grants completed without a model/cap expansion, calibration-policy tuning or new data. Cap5 was the best weighted candidate in all six cells, yet weighting worsened CRPS in five; preserve this negative finding. Calibration coverage improved toward nominal with wider intervals but does not establish exchangeability or guaranteed shifted coverage. Geometry inspection finds895 summed row/record instances of nonnested separately calibrated levels; ordered individual intervals are retained without post-assessment repair. The representation is fixed on all selected-source X before domain folds; classifier/Platt exclusion is conditional on that shared transform. This was prospective, not full pipeline cross-fitting.

Acceptance passes131 tests, real numeric replay and exact71064-file preservation. Final comparison freeze identifies executed models/calibrators and explicitly prospective severe/gap/natural cells. It does not certify a completed full-project experiment matrix. Any additional fit or change requires scoped authorization/new prospective freeze before the final test. Stop; no Phase07 or Git publication.


Phase06 packaging verification retained a local invocation failure: --no-build-isolation used the runtime .venv without hatchling, although the backend is already correctly declared/pinned. Use the standard isolated offline build with the cached backend instead; preserve artifacts/phase06/build.log and data/raw/phase06-package-check-failure. No model/data/lock change, scientific refit or external download is involved.


## Phase07 explicit authorization and prospective scope

The researcher approved Phase06 and requested validation-only population reconstruction and fixed-cosmology geometric sensitivity. Follow research/phase07_protocol.md and configs/phase07.json. Reuse frozen models, selected caps and calibrators without fitting or reselection. Primary150-bin piecewise-uniform masses,300/600 sensitivity, identical populations/weights and fixed radiation-free H0=70,Om0=.3 cosmology. Calibration/test/adaptation/training redshift values stay closed, as do test covariates. Stop at Phase07 gate; no Phase08 or publication.


### Phase07 pre-freeze numerical test and profile refinement

A synthetic8-versus16-point comparison using very broad source bins exposed1.16e-8 fixed-order quadrature error. Preserve the original log/test in phase07-wide-bin-check-failure. The configured150/300/600 grids retain8-point quadrature, checked against16; broad-bin correctness uses16/32 and independent integration. This documents a numerical-order limit, not a scientific change. Source/lens grids, models and endpoints are unchanged. Before real execution, use the same200 bootstrap budget in the256-object engineering profile: bootstrap cost depends on block statistics rather than object N, so reducing to10 would give a misleading scaling estimate. No validation outcome informed this choice.


Phase07 post-run resource reconciliation: the original conservative projection assumed five nonempty cohorts; the frozen registry actually has six (missing-WISE is nonempty). Preserve the original gate and record profile_gate_reconciliation.json. Scaling with six remains below7200s; measured full execution97.27s is below both forecasts. No science design, model, cap or numerical grid changed.


### Phase07 acceptance and unchanged numerical choices

Validation integration/replay completed93 estimators without any fit or cap reselection. Keep all fixed150-bin/.01-step primary results and finer sensitivities; maximum density-stack source-refinement g changes8.58e-5 then2.16e-5, point-histogram maxima.00825 then.00405. Point histogram ranks are representation-dependent; do not describe all numerical error as negligible. Quadrature and positive redistribution bounds pass; numerical choices remain prospective choices, now reaffirmed in the immutable Phase07 numerical freeze.

Population endpoints show mixed trade-offs, with both selected-weighting geometric paired intervals containing zero. A different cap may improve another endpoint, but the original Phase06 selected cap stays fixed. CQR supplies no new population distribution.136 tests,93-estimator replay and71428-file preservation pass. All model/calibration/split states remain unchanged. No final-test opening, new fitting, dataset, publication or Phase08 follows from this gate.


## Phase07 final phase-tag provenance correction

The final provenance audit found that the Phase07 run inherited phase06 from a shared seal helper despite its correct phase07 kind/config. Initial acceptance omitted that phase-field assertion. Preserve v1 profile/run/report/package, first acceptance, e5f667... source freeze and phase07-phase-tag-failure. Fix the explicit phase override and regression assertion; use configs/phase07_v2.json and a new source freeze. Recompute the same diagnostics without fitting, require every scientific metric/array to match v1, and retain both generations within the original200MB/7200s cumulative bound. Test remains closed. Earlier gate-passed statements describe the retained initial checkpoint; final gate waits for corrected provenance.


### Corrected Phase07 final gate

v2 completed94.00s/701857792bytes RSS after corrected profile27.82s/317849600bytes. All136 tests,93-estimator replay and71428-file preservation pass. All15,057 scientific arrays and metric JSONs match v1 exactly, with corrected phase07 tags. No refits, new choices, dependency/data changes or final test. Source SHA256f6976535a8e1d5791f6d1efb1dc93d980c7b72f64055b4c710c8392d53d91aeb; see validation_v2.json and the new numerical freeze. Original v1, its first acceptance/report/package/source and both failure histories remain unchanged. Cumulative wall clock at corrected scientific acceptance was1258.72s from the original freeze, below7200s; final package/storage evidence is separate. Stop at corrected Phase07 acceptance; no Phase08 or publication.


## Phase08 explicit authorization

The researcher approved Phase07 and requested the locked final evaluation/analysis, preserving frozen comparisons and failure history. This supersedes historical Phase08 stops. Freeze the Phase08 implementation/analysis protocol and pass synthetic/validation checks before final-test value access. Seal all primary predictions before a scoped test-redshift read. Reuse every frozen model/cap/calibrator/numerical choice; no fitting, reselection, new cohorts/models or acquisition. One registered campaign allows deterministic integrity replay, not iterative test-driven development. Carry severe/gap/natural-direction deferrals explicitly. Stop at Phase08 acceptance; no Phase09, publication or Git push.


Phase08 pre-opening engineering history: retain the first access-guard stop and the second profile's failed storage projection. No final values were opened. The guard now permits test target_id-only design verification, and the corrected sky plot excludes invalid-position/excluded roles. The third bounded profile uses exact row-array counts plus fixed-cohort storage, retained output allowance, 25MB report headroom and unchanged hard caps. All science fits/comparisons/numerical conventions remain fixed; 138 offline tests pass before final registration. See research/phase08_protocol.md and the two immutable pre-opening failure/review bundles.


## Phase08 locked final assessment

Phase08 locked evaluation checks pass for the frozen completed comparisons: 9,374 test objects / eight sky blocks, 57 models + 15 calibrated intervals, 93 population estimators, 138 offline tests and exact numerical replay. All 72,470 historical files/master/lock and the frozen comparisons are preserved. The final holdout was opened once after prediction freeze and is now exposed; no test-driven changes or new fits occurred. Weighting shows calibration/CRPS trade-offs; severe/gap/natural-transfer fits remain deferred. Stop at Phase08 review; no Phase09, commit, push or publication. See docs/phase08.md and research/evidence/phase08.

The Phase08 pre-opening access and resource/plot failures are preserved. Scientific production source remained unchanged after test exposure; exact replay used cached outcomes only. Paired uncertainty is conditional on eight skies (North: two); seeds are not independent skies. B1 zero observed-bin mass remains infinite NLL. CQR coverage/width and selected-weighting CRPS/population trade-offs do not establish universal debiasing or coverage. No independent human validation, novelty, survey representativeness or cosmological measurement is claimed.


Phase08 packaging-only tooling note: the initial python -m hatchling build invocation failed because Hatchling is not installed in the science environment. Preserve artifacts/phase08/build.log and data/raw/phase08-package-invocation-history. Reused the existing locally cached Hatchling1.33.0/pathspec/trove_classifiers through the build process sys.path, with no package installation, network or production-source change. Both source distribution and wheel were built for byte/smoke checks; nothing was published.


## Phase09 aggregate-only presentation and acceptance

Explicit researcher approval authorized the optional seven-page static explorer, not new experiments or release. Use field-allowlisted frozen aggregates, bounded curve arrays and original figures, with zero object examples and no original catalog/role-value reads. All scientific fits, caps, comparisons, cohorts and numerical choices are immutable. Exact saved statuses include empty cohorts and infinite NLL. The UI averages saved g vectors only for presentation and uses saved nonlinear seed-mean metrics/paired bands. Preserve the already exposed holdout and severe/support-gap/natural-transfer deferrals.

The successful F1/all profile informed a documented export planning change from16MB to24MB to retain all837 population per-seed/cohort records, within unchanged150MB phase and5GB data/artifact caps. Keep successful v1; immutable v2 adds direct overview curves/grids for bounded lazy initial loading. Guard stops involved metadata under a predictions directory and an ambiguous aggregate raw_quantiles field; only explicit metadata paths and a renamed five-number summary are allowed. Actual prediction/ratio arrays remain denied.

React/TypeScript/Vite dependencies are exact and separate from unchanged Python/uv locks; native SVG avoids a large plotting runtime. No public deployment or third-party survey images. Official attribution pages were verified; project licensing, formal citation/DOI, full release acknowledgments and independent reproduction remain Phase10. Browser checks use installed isolated Chrome, not the user's profile. Preserve initial a11y/heading/mobile-label problems, selector-label fixes, route-focus correction and harness timing/native-select findings. Typeahead passes the native keyboard test; failed arrow-key automation is retained. Final source/index/build identities remain separate from the unchanged original science source. The master Downloads copy is absent at final validation; verify the repository copy against the recorded pre-phase hash.


## Phase10 local release candidate and truthful review gate

Explicit user approval authorizes manuscript/release preparation, not posting/submission/deposit. User confirmed Mihir Pandya and MIT; do not infer affiliation/ORCID. Keep package0.1.0 and unchanged scientific dependency locks, with a separate local candidate identity and exact archive hashes. pyproject changes are metadata only. All old scientific source, results, freezes, pilot exclusions and failures stay byte-identical.

Use exact frozen JSON as manuscript authority; preserve older rounded prose without treating it as numerical input. The narrowed title and hypothesis discussion state the executed controlled matrix and unperformed severe/gap/natural-transfer fits. Generate exact tables/claims from aggregates and reuse original figure bytes. Full survey statements are linked/paraphrased but not represented as complete mandatory acknowledgments. Do not post a candidate until author insertion/review and manuscript-rights decisions are complete.

Independent-process clean replay restores the original source checkpoint and reuses sealed exposed caches/frozen inference inputs with no-fit/read/write/network guards. It is independent of the editable workspace installation, not a separate person or an external acquisition/retraining campaign. State both facts. All167 source-only tests and four frontend tests pass after retaining/fixing the omitted text fixture in the explicit source allowlist. PDF/manuscript/static outputs rebuild byte-identically. Public release/DOI/venue/outreach actions remain unperformed; finish at the review gate, not a fabricated published or independently human-validated release.


## Phase09–10 source-only Git publication

The researcher explicitly requested committing and pushing Phase09 and Phase10 work to the existing GitHub repository, keeping local data/model artifacts excluded and preserving all frozen results and failure history. This supersedes historical Git stops for this source checkpoint only; it authorizes no new science, dataset/model release, DOI, journal/preprint submission, deployment or outreach sending.

The checkpoint retains the Phase10 author-review status, all frozen comparisons/source identities and local failure generations. Publication preflight is separate from the scientific gates. It verifies staged bytes, synthetic/frontend tests and exclusions without refitting, new catalog access or modifying sealed results. Generated output/ is now ignored alongside data/artifacts/caches; original manuscript source and bounded aggregate figures remain review documentation.
