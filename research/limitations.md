# Limitations and risk register

Phase 00, 2026-12-25. These are anticipated limits and unresolved issues, not observed experimental failures. All future findings remain conditional on the [protocol](protocol.md).

| Risk/limitation | Effect on interpretation | Safeguard and next evidence |
|---|---|---|
| Spectroscopic selection and unknown missingness | A labeled DESI sample cannot certify accuracy for all photometric galaxies; controlled resampling cannot identify the original survey selection function. | Restricted sampled-cohort estimand; exact cuts/sampling lineage; overlap diagnostics. No full-sky claim. |
| Reference-label errors | Spectroscopy is not infallible, and success rates can vary with class, redshift, and observables. | Class-aware quality literature, measured cut sensitivity, excluded-count audit in Phase 02. |
| Schema/joins | Template fields can mismatch services; one-to-many joins can inflate counts or leak repeated objects. | Phase 01 live mapping; exact IDs and imaging-key dedupe; deterministic audited metadata policy before splitting. |
| Unverified live access | Documentation and an explorer page are not a successful query or a usable dataset. | Tiny authorized probe/manual import; report actual blocker. No data were acquired in Phase 00. |
| Spatial dependence and footprint effects | Nearby observations and shared survey systematics can invalidate iid uncertainty and exchangeability assumptions. HEALPix membership alone does not solve independence. | Disjoint blocks, occupancy/count reports, paired block bootstrap, resolution sensitivity; explicitly limit coverage claims. |
| Natural-shift confounding | PHOTSYS, sky, depth, targeting, and population composition can change together. | Label natural comparisons descriptive; freeze their populations and avoid causal claims. |
| Label-dependent/conditional shift | Observable reweighting cannot generally correct selection on hidden factors or changed conditional redshift distributions. | Explicit stress tests, restricted claims, no arbitrary-shift guarantees. |
| Support gaps and unstable weights | Missing support cannot be restored by weighting; clipping trades bias against variance. | Support/weight-tail/ESS reports, retained fractions, validation-only cap policy, honest failure/abstention. |
| Sparse calibration groups | Finite conformal ranks, empirical precision, and exchangeability differ; an operational minimum alone proves none of them. | Deployable group rules, counts/blocks, flagged fallback/unbounded outcomes, no unsupported group guarantee. |
| Density/interval confusion | Good interval coverage may coexist with poor density or n(z); endpoints cannot define a calibrated PDF. | Distinct output contracts/metrics; normalization and CDF tests; separate density recalibration if later authorized. |
| n(z) stacking | Generic source-population posterior outputs need not recover the target distribution. | Treat stacking as a tested estimator; use held-out labels within the restricted population and discuss prior/conditional mismatch. |
| Restricted redshift support | A true-z cut limits external validity; boundary discretization or hidden truncation can bias metrics. | Explicit restricted estimand, normalized model, boundary masses, out-of-support flags, convergence tests. |
| Simplified lensing proxy | No source-shape selection, shear weights, full kernel, parameter fitting, or survey-systematics model. | Fixed cosmology and analytic cases; no Rubin/Euclid compliance or S8 claim. |
| Metric and model selection | Many cohorts/endpoints create opportunities for favorable reporting; validation on target-like labels also supplies real supervision. | Small primary contrast families, equal validation budgets, full endpoint/failure reporting; exploratory labels and no invented success threshold. |
| Bootstrap uncertainty | Fixed-fit block resampling omits retraining, acquisition-selection, and independent-survey uncertainty; few blocks and 200 replicates may be unstable. | Per-seed reporting, paired resampling, explicit conditioning, Monte Carlo checks; missing CIs rather than fake precision. |
| Limited original-paper reproduction | Reusing a method on DESI with different cuts/features/splits does not reproduce original numerical results. | L01 method correspondence and deviations; original-data reproduction only after a verified affordable plan. |
| Low-compute feasibility | Dense neighbor operations, model tuning, distribution outputs, and resampling can exceed 8 GB RAM or time budget. | Smoke/pilot profiling, bounded batches, few workers, selective matrix, stop/checkpoint on cap breach. No measured feasibility claim yet. |
| Incomplete literature coverage | Focused primary-source review is not exhaustive; native ADS access was incomplete and several resolver routes failed. | Log search terms/access limits; refresh close prior work before novelty claims. Alternative primary records were used for the six seeds. |
| Dependency/repository compatibility | Public code and current documentation do not establish ARM64 compatibility, correct semantics, or reproducibility. | Resolve/lock/test later; do not automatically install old research stacks. |
| No independent external validation | Internal spatial or cohort shifts do not establish transfer to another survey. | State this explicitly; independent-survey acquisition is outside core v1. |
| Researcher understanding | AI-generated code/prose can obscure unverified physical/statistical assumptions. | Human protocol review, derivations/interpretation notes, and verification of actual conclusions; AI-use log. |
| Context/version loss | Downloads is not sufficient durable project memory, and mutable sources can change. | Local master with hash, AGENTS pointer, versioned protocol/decisions/source dates; read at every phase entry. |
| Rights and publication feasibility | A public data source does not settle every derived export, software license, or submission requirement. | Check applicable terms/acknowledgments before release; no DOI, fee exemption, or acceptance promise. |

## Current blockers and non-blockers

No blocker prevents reviewing Phase 00's documentation. **Researcher review is still required for acceptance.** Actual source schema/access, class cuts, sample counts, software compatibility, and resources are open later-phase gates; they have not been presented as verified implementations. A future acquisition failure can leave an engineering milestone, never completed observational science.

The project remains a proposed research protocol with no findings. Synthetic correctness checks, once authorized, will demonstrate implementation properties only and must not be reported as empirical astronomical results.

## Phase 01 update — 2026-12-25

The scaffold and live metadata are now verified, including every required source field. Real catalog access remains blocked after bounded joined and minimal-unjoined requests returned errors including HTTP 502. Documentation/schema success is not a data-acquisition result. The first format-rejected response was not retained, so its contents/count are unknown; no scientific claim can rely on it. Later rejected bodies/invalid raw responses have explicit retention paths. All 51 offline checks pass using synthetic fixtures, but physical/model/calibration/cosmology correctness remains later work. The Phase 01 handoff uses the master's acquisition-blocker branch and does not authorize Phase 02 or scaling.


## Phase 02 limitations — current addendum

The Phase 01 acquisition blocker was resolved with real matched rows, but the service remains intermittent. Raw batch resume, explicit failure evidence and a cumulative failed-request cap limit this operational risk; fresh remote queries may not reproduce identical bytes after service/data changes, so the immutable local snapshot is the reference.

The pilot is deterministic and spatial/program-stratified with TARGETID ordering and unknown inclusion probabilities. Its proportions, apparent support and class balance cannot establish survey-wide prevalence or selection completeness. The BGS/LRG reference excludes ELG-only objects lacking [O II] quality data. OBJTYPE is absent; Main/GALAXY/primary/ZWARN/coadd quality is a documented proxy, not exact equivalence to a clustering catalog. Spectroscopic labels still have error. Missing WISE is retained and flagged; positive-flux-only magnitudes have a different eligibility set than signed flux features.

PHOTSYS derives from release codes, not a fitted photometric homogenization. Errors omit extinction-map, zero-point and interband covariance uncertainty. Duplicate audits establish local identity handling, not global absence of blends/near duplicates. All exposed blocks and exact identities must be excluded from a later final test; no held-out test has been built or inspected. Pilot-fitted preprocessing is engineering-only and cannot be reused for core inference. No model or cosmology performance/compute feasibility follows from this phase. Researcher review of this restriction and the handoff remains necessary before further authorization.


## Phase 02 campaign 02 update

The 10,000-row acquisition shortfall is resolved by the explicitly authorized bounded continuation; the original partial snapshot and failure history remain unchanged. The final reference has 5,327 BGS/LRG objects after the unchanged rules. Complete-pilot duplicate, unit, validity, exposure and offline-reproduction checks pass. The original reference restriction, missing ELG [O II]/OBJTYPE, spectroscopic error, unknown sampling probabilities, TARGETID/sky/program selection bias and approximate measurement-error treatment remain limitations, not blockers silently erased by the larger count. This is a composite of timestamped immutable batches, not a globally simultaneous remote snapshot. No held-out final-test/model/cosmology result exists. The inherited mapping-path failure was corrected and retained in the new campaign evidence. Core extraction and Phase 03 still need separate authorization.


## Phase03 update — 2026-12-26 UTC

Fresh unexposed source access is a current blocker:40 unsuccessful catalog invocations yielded no validated row, and query-manager, TAP and occupancy health diagnostics also failed. These are session observations, not proof that the underlying sky cell is empty or that an account is required. Original data/exclusions remain unchanged. Do not manufacture a final test from pilot data or an unverified alternative.

Split/selection code passes104 offline tests, but real role/sample/block adequacy, natural-shift cohort feasibility, learned train thresholds, real empirical overlap and final-test-ID reproducibility are unmeasured. Synthetic profiles are not observational findings or real-core resource benchmarks. Coarser HEALPix grouping is no independence guarantee; whole-group fractions are approximate after predeclared QA. File/API label guards are workflow controls, not adversarial filesystem isolation. Existing BGS/LRG restriction, unavailable ELG-only/OBJTYPE inputs and unknown acquisition probabilities remain. Phase03 is not accepted and Phase04 has not begun.


## Phase03 campaign02 access limitation — 2026-12-26 UTC

The explicitly authorized continuation also failed its prospective access gate: eight bounded exact exposed-ID public diagnostics, including query-manager/TAP and GET/POST variants, all timed out with no headers/body. This narrows the observed operational blocker but does not establish its cause, service-wide status, authentication needs, POST support or fresh-cell occupancy. No bulk acquisition was attempted after that failed gate. Both campaigns and every pilot exclusion are preserved.

Real spatial/selection manifests, empirical role/block adequacy, training thresholds, final-test IDs and real-core resource feasibility remain unavailable.104 offline tests and the preserved real pilot reproduction validate existing engineering properties only. No production code, scientific selection/quality rule or later-phase experiment changed. The [current handoff](../docs/phase03_campaign02.md) records the bounded stop; Phase03 is not accepted.


## Phase03 official routes03 refinement — 2026-12-26 UTC

Alternative metadata transport is now verified, so the active blocker is more specific than the earlier Data Lab failures: actual redshift-file schema lacks16 extraction fields; the official supplement's live schema/joins and exact bounded subset selector are unverified. Working byte ranges do not establish row indexing, population equivalence or a safe global scan. No whole-file integrity or astronomical row validation follows from header checks. Source documentation also contains a HEALPix area inconsistency, recorded for file-level verification.

No pilot exclusion, quality rule, sampling order or final-test boundary changed. Real counts/thresholds/selection IDs, final-test manifests and real-core resources remain unavailable.726 historical files are byte-preserved, and104 tests/pilot reproduction pass. See [current handoff](../docs/phase03_routes03.md); Phase03 is still not accepted.


## Phase03 supplement04 measured boundary — 2026-12-26 UTC

Live supplement schema and bounded lookup now verify on five already-exposed RELEASE9010 objects in one shard; all32 mapped photometry fields match. The probe does not establish other shards/photometric systems, secondary-match equivalence, global ordering/uniqueness or all-source completeness. Live TUNIT cards are absent for compared fields; units use the official Tractor definition. Sparse identity diagnostics and code inspection support lookup but do not exhaustively audit the entire catalog.

The source-index command was not executed after automatic approval review hit a usage limit. Its source header/order/partition assertions remain untested, and the immutable campaign expired during interruption. Full source extraction, combined acquisition scheduling,100,000-row resource feasibility and real spatial/selection outputs remain unavailable. No test outcome or fresh object's scientific measurement was read;862 historical files and all pilot exclusions remain unchanged. See [handoff](../docs/phase03_supplement04.md).


## Source-only follow-up evidence refinement

The previously unexecuted source-metadata check now passes through a separately documented user-directed follow-up. Live header/ETag binding,87 tuples, five known keys and exposed-partition boundaries verify and replay. No source outcome or fresh measurement was read. This narrows the remaining dependency to production integration/batching/profiling and actual fresh-frame/split execution; metadata order is not exhaustively audited and full-source filtering remains unrun. The five photometry checks remain limited to one RELEASE9010 shard. Both local failures, the previous approval-review failure and the expired original campaign remain preserved. Current evidence is in the [latest handoff](../docs/phase03_supplement04_resume.md).

## Phase03 campaign05 validity limits

The fresh official source now enforces the master’s OBJTYPE=TGT predicate, which was unavailable in the preserved DataLab pilot proxy. The correction preceded the first valid canonical batch and any role allocation. The pilot remains development-only and every exact identity/imaging/brick/cell exclusion remains frozen. Source caps/order and unknown inclusion probabilities still make this a convenience benchmark, not a representative photometric sky or DESI prevalence sample.

Physical FITS ranges necessarily contain out-of-sample records. They are processed automatically for the fixed source predicate, exact rank/cap, join and QA checks; no fresh redshift EDA or test-driven design is allowed. Used-range ordering and local cardinality checks, together with official writer provenance, do not prove completeness/uniqueness of every unvisited catalog record. Photometric units rely on the official release definition where TUNIT cards are absent; no north/south homogenization or full calibration-uncertainty propagation is implied.

Whole-group disjointness does not establish independence or exchangeability across sky blocks. North/south comparisons may combine population, selection and instrumental effects; a covariate-shift-only assumption is unverified. Artificial acceptance probabilities and oracle ESS describe the sampled benchmark conditional on its acquired parent, not inverse survey-inclusion weights or evidence that weighting/calibration works. The support-gap condition deliberately violates positivity. ELG-only quality remains unavailable; matched BGS/LRG restriction, spectroscopic error, blends, unknown sampling and approximate flux errors remain explicit. Calibration groups below200 selected rows require the frozen global fallback; no conditional-coverage guarantee follows from this phase.

### Actual secondary-direction availability at the Phase03 freeze

The primary controlled benchmark passes its declared construction gate. The South→North registry has20651 South training objects/19 blocks,4486 South calibration/four blocks,2000 North test/two blocks and1283 North adaptation/**one** block. **There are zero North validation objects.** The registry must not be presented as a fully supported target-domain validation setup or a multi-block adaptation study. No direction flip, reseed, test borrowing or new tuning rule was introduced. Any later use requires an explicit prospective decision about tuning and adequacy; new data or a changed design is not authorized by this handoff. All five primary roles meet the predeclared two-block minimum, which remains an engineering construction threshold rather than a power/exchangeability guarantee.


## Phase04 development limitations

Only three moderate matched random-control source realizations are fitted with F0/F1. The same eight-block validation pool selects bounded hyperparameters and supplies development scores/conditional block summaries; it is not independent final confirmation. Seeds share a sky and pool. Two candidates cannot establish hyperparameter optimality. B3 has raw crossing and repaired90% undercoverage; it is interval-only and uncalibrated. B1 is a method replication on DESI, not a historical numerical result reproduction. No conclusions about weighting, biased sources, density reliability, population/cosmology or final-test performance follow. North validation remains empty/North adaptation has one block and that secondary comparison is unrun. Numeric tree export is pinned to sklearn1.10.0, checked against its predictions and rejects incompatible library versions. Periodic Python signal guards may wait for native operations to return.


## Phase05 density-development limitations

P1 restricts component centers/support and scales[.005,.5]; the floor/ceiling constrain flexibility and are numerical choices, not physical uncertainties. Component count is not a discovered population/mode count. Several fits hit the80-epoch cap. Candidate selection and stopping both use validation; B1 was selected with histogram risk while P1 uses CRPS. Development rankings/conditional block intervals are not independent confirmation. Near90% marginal coverage does not establish conditional calibration; missing-WISE validation has only194 objects and North validation is empty. B1 zero-bin NLL remains infinite with all rows retained. Primary150-bin scores and native scores differ; finer grids are sensitivity checks, not validation of later cosmological numerical accuracy. The retained original PIT omission was floating-point roundoff in one nonselected candidate; the corrected CDF range projection is bounded1e-12 with counts/masks, without mass smoothing, refitting or reselection. No Phase06 or final-test finding is available.


## Phase06 calibration and mitigation limits

Only three adaptation sky blocks are available: each rotating classifier/Platt/held-out subrole has one target block. Estimated ratios can be unreliable across blocks despite fitted probability calibration; balanced priors change the training mixture, and ESS does not establish overlap or remove conditional shift. Known artificial acceptance probabilities do not identify the full unknown survey/acquisition selection. Severe/support-gap fitted comparisons remain prospective; zero-probability support cannot be recovered with finite weights. South-to-North remains deferred with no North validation and one North adaptation block.

Calibration uses five independent sky blocks and fixed selected/matched-control samples; block dependence and source/reference selection differences prevent unconditional exchangeability claims. Group minimum200 with global fallback supplies no guarantee for the sparse group. Nonnegative CQR can overcover and widen unnecessarily; intervals are kept separate from densities. Validation tunes stopping/caps and is reused for diagnostics. The eight-block paired intervals condition on fitted models/ratios/calibrators and omit fitting uncertainty; averaging three seeds does not triple the independent sky sample. Weighted conformal and CDF recalibration are not implemented.

The domain procedure conditions on one shared source-only representation fitted before its rotations. Classifier/Platt group exclusion does not mean the preprocessing fit excludes the held-out source covariates. No redshift enters that representation or ratio fit. A fully fold-refitted representation would be a different prospectively specified comparison.

Measured Phase06 interval geometry: individual endpoints are ordered and nonempty; separately calibrated nominal levels sometimes do not nest (895 summed row/record instances across21 records). No endpoint repair or threshold reselection was made after validation. See artifacts/phase06-review-v1/interval_audit.json; this sum is not895 independent objects.


## Phase07 population/geometric limits

The reference is the sampled quality-selected BGS/LRG validation cohort with uniform object weights, not survey prevalence or a lensing source population. Spectroscopic errors are not propagated. Fixed-source conditional mismatch, unknown selection and limited support remain. Stacking can fail; CQR changes intervals only and does not recalibrate n(z). All population and geometry findings reuse validation after earlier model/cap selection.

Primary results are piecewise-uniform150-bin distributions, even for point histograms; their lensing proxy is not the exact delta-source curve of those points. Source-refinement g sensitivity is up to.00825 for point histograms, versus8.58e-5 for density stacks at150→300. Direct reference and source/lens-grid sensitivities remain reported. Exact finite-representation calculations do not imply negligible discretization error. Eight-block percentile intervals are conditional on fitted states/observed frame, not simultaneous curve bands, retraining uncertainty or a cosmic-variance model. The fixed radiation-free cosmology is illustrative background geometry, not shear/full kernel/S8 or survey accuracy compliance. Optional tomography/relative errors and deferred fitted comparisons remain unexecuted.


## Phase08 locked final assessment

Phase08 locked evaluation checks pass for the frozen completed comparisons: 9,374 test objects / eight sky blocks, 57 models + 15 calibrated intervals, 93 population estimators, 138 offline tests and exact numerical replay. All 72,470 historical files/master/lock and the frozen comparisons are preserved. The final holdout was opened once after prediction freeze and is now exposed; no test-driven changes or new fits occurred. Weighting shows calibration/CRPS trade-offs; severe/gap/natural-transfer fits remain deferred. Stop at Phase08 review; no Phase09, commit, push or publication. See docs/phase08.md and research/evidence/phase08.

The Phase08 pre-opening access and resource/plot failures are preserved. Scientific production source remained unchanged after test exposure; exact replay used cached outcomes only. Paired uncertainty is conditional on eight skies (North: two); seeds are not independent skies. B1 zero observed-bin mass remains infinite NLL. CQR coverage/width and selected-weighting CRPS/population trade-offs do not establish universal debiasing or coverage. No independent human validation, novelty, survey representativeness or cosmological measurement is claimed.


## Phase09 presentation limits

The explorer is a local view of accepted frozen aggregates, not a new evaluation, external validation or complete aspirational experiment matrix. Eight test blocks (North: two), conditional fixed-fit intervals, sampled labeled BGS/LRG selection, unknown selection/conditional shift, nonnested calibrated levels and visible point-histogram discretization limits remain. No support-gap/severe/natural-transfer fits, new catalogs, object examples or repaired findings were added. SNR/color distributions missing from the frozen aggregate products are explicitly unavailable.

Exact aggregate/source equality and packet hashes establish presentation integrity, not independent scientific reproduction or authenticated publisher identity. Initial loading withholds evidence claims until provenance resolves. Browser coverage is local Chromium at desktop/mobile widths in light/dark mode, with axe/keyboard/visual review; no Safari/Firefox/assistive-technology certification is claimed. Public deployment/redistribution, full publication acknowledgments and root project license/CITATION/DOI remain unresolved release work requiring Phase10 authorization. No new manuscript or release was created.


## Phase10 review and publication limits

The manuscript/release candidate does not complete deferred severe/support-gap/natural-transfer fitted comparisons or provide external-survey/lensing-source validation. Its clean tests and exact cached replay are automated checks by the same assistant, not an independent person, fresh data acquisition or full model-retraining replication. The final holdout stays exposed and must not guide tuning.

Mandatory full survey acknowledgment insertion/review and human scientific verification are unrecorded; manuscript distribution/submission rights and actual service identifiers/dates remain undecided/unassigned. The MIT code license does not relicense data or third parties. No public-ready clearance, tagged-PDF accessibility certification, journal acceptance or archival DOI is claimed. Null/infinite/cohort/failure statuses and the original source hashes remain explicit.
