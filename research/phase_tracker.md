# Phase tracker

Updated: **2026-12-31 UTC**. Governing source: [master v1.0](../RedshiftLab_Master_Project_Plan.md). Current protocol: [approved prospective v0.1](protocol.md).

**Current status: Phase10 local manuscript and MIT release candidate prepared for author review. Automated checks pass:167 source-only Python tests, four frontend tests, exact original-source cached replay of57 models/72 records/93 population estimators, byte-identical clean static/PDF/manuscript rebuilds, CFF schema validation and exact frozen aggregate agreement. Frozen results, deferred comparisons and failure history remain preserved. Public-release readiness remains conditional on full official survey acknowledgments, human scientific review and manuscript distribution/submission rights. Stop at the Phase10 review gate; no public posting, DOI, Git publication, submission, deployment or outreach sending has occurred.**

## Phase 00 approval / Phase 01 start

2026-12-25 UTC: user message: “I approve the Phase 00 protocol. Proceed with Phase 01 using the master specification: establish the scientific scaffold and run a tiny verified data probe. No bulk downloads. Stop at the Phase 01 acceptance gate.” Accepted prospective defaults remain subject to their documented later evidence requirements. The master is unchanged.

## Historical Phase 00 handoff

## Authorization and repository assessment

The first request authorized context initialization only. The subsequent prompt explicitly authorized Phase 00: establish context, verify literature/sources, prepare protocol, and stop at its gate. Work stayed within that authorization.

The parent `/Users/mihirpandya/Documents/ChatGPT/Projects` is an existing Git root with unrelated untracked projects. No RedshiftLab directory or matching tracked implementation existed at initialization. A new `RedshiftLab/` documentation folder was created inside it. No nested Git repository, commit, remote repository, deployment, or changes to unrelated projects were made. The detected RedshiftLab stack is **planned Python**, not an installed/working application.

## Phase 00 acceptance evidence

| Criterion from master | Evidence | Status |
|---|---|---|
| Inspect repository and establish persistent context. | Local master, README, AGENTS, architecture, decisions, limitations, AI log, and this tracker. | Prepared; master integrity verified. |
| Narrow the question and define hypotheses/estimands. | Protocol sections 1–3; literature overlap conclusion and decisions D01/D06. | Draft ready for review; no novelty/discovery claim. |
| Establish literature matrix and verify sources. | 13 primary studies, all six seed references cross-checked using available primary/publisher/author records; executed search log; official-source register. | Verification evidence recorded with access/depth limits. Not an exhaustive review or a live-data check. |
| Define primary metrics and split/selection protocol. | Protocol sections 3–10: fixed-target primary contrasts, dedicated adaptation, deployable groups, support/scoring, uncertainty, and freeze rules. | Draft ready for review; pilot-dependent choices explicitly open. |
| Define architecture and implementation dependencies. | Planned module/CLI/dependency/test contracts in architecture document. | Design only; no package/lock/config or code implemented. |
| Record decisions/status and preserve master separately. | Decisions/limitations/AI logs plus hash/equality evidence. | Prepared. |
| User reviews protocol. | No review/acceptance has been received after drafting these deliverables. | **Pending — final Phase 00 acceptance condition.** |

The source gate is evidence appropriate to protocol preparation: bibliographic/documentation checks. The planned SQL/import probe, software compatibility, sample counts, and scientific correctness tests belong to later authorized phases. They are not represented as passing checks here.

## Files created

All paths below are new files inside this project; no pre-existing project file was edited.

| File | Actual output |
|---|---|
| `RedshiftLab_Master_Project_Plan.md` | Byte-preserved copy of supplied master. |
| `AGENTS.md` | Persistent source-reading, scope, leakage, resource, and phase guardrails. |
| `README.md` | Honest project status and document entry points. |
| `docs/architecture.md` | Planned scientific/software dependencies and interfaces. |
| `research/protocol.md` | Prospective restricted estimand, hypotheses, contrasts, partitions, shifts, metrics, budgets, freezes. |
| `research/literature_matrix.md` | Primary-source screening, novelty boundary, method-replication plan, search log. |
| `research/source_register.md` | Official-source findings, retrieval limits, and Phase 01 verification obligations. |
| `research/decisions.md` | Established context, reversible draft defaults, unresolved assumptions, amendment rules. |
| `research/limitations.md` | Scientific validity/resource/external-validation risk register. |
| `research/ai_log.md` | Actual AI assistance and pending human checks. |
| `research/phase_tracker.md` | Acceptance evidence and this bounded handoff. |

No `src/`, datasets, synthetic fixtures, executable scientific scripts, dependency environment, tests, lockfile, trained model, experimental figure, metric table, manuscript findings, or UI was created. Those missing outputs are intentional phase boundaries.

## Decisions requiring researcher review

The narrowed question is a DESI-specific benchmark rather than claimed methodological novelty. The fixed-test interpretation resolves H2's source/target ambiguity. The 55/15/10/15/5 allocation supplies adaptation by carving 5% out of the original training allocation. Photometry-only groups replace any unusable true-z calibration assignment. Restricted support, selection formulas, nonnegative CQR convention, radiation convention, quantile levels, and conditional-bootstrap interpretation are explicit draft defaults. See the decision log for reasons and later freeze gates.

Exact schema, joins/PHOTSYS mapping, primary-flag choice, quality cuts, acquisition design, counts/blocks, feature availability, package versions, runtime/RSS, and license/export applicability remain open evidence requirements. No question blocks review of Phase 00; none is silently marked resolved.

## Verification and reproducible commands

Checks are documentation integrity checks, not unit/scientific tests. An initial link check identified the tracker link before this file existed; the complete post-write check resolves that expected missing deliverable. No scientific test suite exists or was run.

The original Phase 00 check observed 11 Markdown files before implementation. That inventory is historical; current package checks and commands are in the [Phase 01 handoff](../docs/phase01.md). Master preservation remains reproducible with:

```bash
shasum -a 256 RedshiftLab_Master_Project_Plan.md
cmp RedshiftLab_Master_Project_Plan.md /Users/mihirpandya/Downloads/RedshiftLab_Master_Project_Plan.md
```

Expected SHA-256: `e210ebc023637359504fa2de8342072ea3583e9867154350319799d89ac8ef88`.

Read-only workspace inspection command:

```bash
git -C .. status --short --untracked-files=normal
```

The final documentation check result is recorded below after execution. External links were verified as described in the source/literature registers; local-link checking does not assert every external URL is reachable.

## Resources and evidence status

Documentation occupies less than 0.2 MB of file content. No data/artifact quota, experiment-compute run, paid resource, dependency installation, or model backend was used. Source verification used network requests for documents/metadata only. No scientific runtime/RSS benchmark or free-disk profiling was performed; those remain later-phase work. Document-generation utility timings are not model performance measurements.

## Phase roadmap status

| Phase | Status |
|---|---|
| 00 — Research protocol & initialization | Approved by the researcher at Phase 01 authorization. |
| 01 — Scientific scaffold & data probe | Delivered: 51 offline checks pass, metadata verified, catalog blocker documented. |
| 02 — Dataset & physics pipeline | Approved by the researcher at Phase03 authorization; original snapshots preserved. |
| 03 — Splits & selection benchmark | Implemented/tested; real-data gate blocked, no final-test ID freeze. |
| 04 — Baselines & replication | Not started. |
| 05 — Probabilistic inference | Not started. |
| 06 — Calibration & selection mitigation | Not started. |
| 07 — Population & cosmology | Not started. |
| 08 — Final experiments & analysis | Not started. |
| 09 — Optional research explorer | Not started; cannot block research completion. |
| 10 — Manuscript & release | Not started. |

## Historical Phase 00 handoff boundary

After researcher review, record acceptance or requested amendments here. A separate Phase 01 prompt is required to begin packaging/locking, CLI/config/scientific-test scaffolding, and a tiny verified metadata/SQL/import probe. No bulk download or model training belongs to that phase. This handoff does not authorize it.

## Final documentation check

Executed on 2026-12-25 UTC using the exact Python check documented above: **PASS**. The local master equals the supplied original byte-for-byte and matches the recorded SHA-256; all relative Markdown links resolve; the project contains exactly 11 Markdown files and no other file types. Literature IDs L01–L13 are complete and unique. File content is below 0.2 MB. Parent Git status shows the new RedshiftLab folder alongside the same pre-existing unrelated untracked entries; no commit was created. These results establish documentation integrity only, not scientific correctness or live data access.

## Historical Phase 01 gate and stop (superseded by approval below)

The package/lock/CLI/config/test scaffold is implemented. 51 offline tests, lint/format, offline environment synchronization, offline wheel/sdist construction, package inventory, and schema/synthetic bundle revalidation pass. Real metadata is verified; real catalog access is blocked, documented with exact queries, timestamps, caps, failures, and hashes. This satisfies the master's **verified probe OR documented acquisition blocker** condition, without claiming that data acquisition succeeded.

Current outputs, changed-file inventory, measurements, commands, scientific limitations, and source evidence are in [docs/phase01.md](../docs/phase01.md) and its linked evidence files. The master is preserved unchanged. Human review of this Phase 01 handoff remains outstanding. No Phase 02 action is authorized; resolve acquisition access and obtain a separate phase prompt before pilot extraction/physics implementation.


## Phase 01 approval / Phase 02 start

2026-12-25 UTC: user message: “I approve Phase 01. Proceed with Phase 02 using the master specification. Resolve data access before a bounded pilot extraction, implement the physics pipeline, and stop at the Phase 02 acceptance gate.” This supersedes the historical no-authorization statements above. The successful access bundle is `data/raw/phase02-access-check-20261225`; it contains five real matched rows, not the pilot. The master remains unchanged.


## Phase 02 gate and stop — 2026-12-25 UTC

Real data access was resolved before pilot extraction. The frozen 10,000-row plan stopped at 2,750 rows after 20 persisted failed source invocations, plus one initial log-only failure before that mechanism. A source-equivalent query-plan optimization allowed some progress; no stratum was skipped or replaced. The prefix and failures are immutable and explicitly partial. The planned extraction is not complete.

Physics, exact identities, local join/quality audits, F0/F1/F2 development-only preprocessing, EDA, exposure denylists, resource evidence and offline reproduction are implemented. 1,353 reference rows pass the documented BGS/LRG and permissive imaging policy; 1,288 pass strict imaging sensitivity. Duplicate/invalid imaging identities are excluded without arbitrary first-row selection. All 77 tests, lint/format, offline sync/build, and real raw/processed reproduction pass. The master and dependency lock are unchanged.

The complete [handoff](../docs/phase02.md) lists outputs, changed files, checks, measurements, source evidence, scientific limitations and reproduction commands. Acceptance is pending because the frozen sample target was not reached and the restricted BGS/LRG reference needs researcher review before core extraction. Future continuation must preserve the sealed prefix and failure history and document any new acquisition campaign. No further acquisition, Phase 03 split, model/calibration/cosmology experiment or scope expansion was begun after this gate.


## Phase 02 continuation authorization — campaign 02

The researcher explicitly authorized a documented bounded continuation to complete 10,000 source rows while preserving the existing snapshot/failures and rerunning validation. Campaign 02 is now in progress under the prospective decision/config. Historical Phase 02 handoff remains unchanged. Phase 03 remains unauthorized.


## Phase 02 campaign 02 completion and stop

Campaign 02 reused all 2,750 sealed parent rows and acquired exactly 7,250 new rows in the unchanged sampling order. It completed in 527.52 seconds, with 49 new successful logical batches and two new failed source invocations. Parent/failure lineage remains recursively verified; all 191 original inventoried files are unchanged. The original 20 persisted plus one initial log-only failures remain distinct from the two new ones.

The combined raw and new processed snapshots verify/reproduce offline. The final cohort has 5,327 reference objects, 4,964 strict-mask objects, unique retained identity keys, finite aligned features, and complete development exclusions. All 90 tests and package checks pass after correcting the inherited first-mapping path. Benchmarks, failed-attempt history, source versions, limitations and commands are in the [handoff](../docs/phase02_campaign02.md). The master and lock are unchanged.

The acquisition shortfall is resolved and the Phase 02 implementation gate evidence is ready for review. The BGS/LRG restriction and known missing ELG/OBJTYPE inputs remain explicit scientific limitations before core extraction. No Phase 03 split, model or later experiment was started. Await separate authorization.


## Phase 02 approval / Phase 03 start

User: “I approve Phase 02. Proceed with Phase 03 using the master specification: establish spatial splits and the selection benchmark, preserve all pilot exclusions, and stop at the Phase 03 acceptance gate.” Phase 02 is accepted; Phase 03 is in progress. Fresh unexposed data are a necessary dependency because pilot data cannot become final test. See prospective Phase 03 configs/decision. No Phase 04 model training is authorized.


## Phase03 gate and stop — 2026-12-26 UTC

The fresh frame was necessary because all existing rows/37 sky cells are pilot-exposed. Its frozen campaign stopped at40 unsuccessful catalog invocations (38 failures, two explicit interrupted optimization attempts) and zero validated fresh rows. The first stratum was never replaced and occupancy remains unknown. Three separate query/TAP/occupancy diagnostics also failed; no full-catalog or unverified alternative sample was substituted.

Whole-group allocation, exact exclusions/duplicate quarantine, train-only r-selection design, independent train/calibration draws and matched controls, fixed reference roles, cohorts/overlap, closed label loaders and offline reproduction are implemented.104 offline tests and all package checks pass, including synthetic end-to-end replay, label-mutation independence and private-read guards. The existing real Phase02 snapshot still reproduces;459 original files and the master are unchanged.

There is no completed fresh frame, actual real role/selection count table, real learned magnitude threshold or final-test ID manifest. These are explicitly unavailable, not fabricated zeros. Synthetic profiles/tests do not close the real-data gate. The [handoff](../docs/phase03.md) records all outputs, limitations, resources, failure provenance, changed files and commands. Stop at the blocked Phase03 gate; no Phase04 authorization is inferred.


## Phase 03 continuation authorization — campaign02

The user explicitly authorized a documented bounded campaign to resolve fresh access and complete the existing Phase03 scope while preserving all pilot exclusions/failure history. The prior exhausted attempt remains immutable. Campaign02 first gates access on bounded diagnostics using exposed objects, then may acquire the unchanged unexposed frame and produce/verify real split/selection artifacts. No Phase04 work is authorized.


## Phase03 campaign02 outcome and stop — 2026-12-26 UTC

The authorized continuation froze a separate eight-attempt/20-second/300-second access gate before any HTTP diagnostic and preserved the exhausted first campaign. All eight exact exposed-ID query-manager/TAP GET/POST checks timed out without response headers/body, over207.21 seconds from the immutable start. No new source object or test outcome was inspected. Bulk acquisition, actual spatial/selection construction and final-test-ID freezing never began; their missing quantities remain unavailable, not zero-valued manifests.

All641 original raw/processed and historical log files are byte-identical, including both pilot snapshots/exclusions and the old40-invocation failure history. The master equals the supplied original; dependency lock and production source hash are unchanged.104 tests pass in17.11 seconds, package checks pass, and the10,000-row/5,327-reference pilot reproduces offline. See [campaign02 handoff](../docs/phase03_campaign02.md) for immutable diagnostic/outcome references, configurations, setup-error notes, resources, limitations and reproduction commands. Stopped at the blocked Phase03 acceptance gate. No Phase04 model fitting or other later-phase work began.


## Phase03 official routes03: authorization, evidence and stop — 2026-12-26 UTC

The user explicitly authorized a bounded investigation of alternative official data routes, preserving pilot exclusions/failure history and verifying schema/provenance before acquisition. A separate prospective plan froze30 minutes,16 direct HTTP attempts and32 requested research operations. Both count caps were reached; the investigation sealed after646.25 seconds. No earlier budget was reset.

Anonymous AWS and European metadata ranges succeeded. The actual full136-column AWS zcatalog header was reconstructed from13 aligned blocks, and the European primary header matched the AWS primary only.16 current extraction fields are absent. An official supplement was identified, but live combined-field semantics/joins and exact bounded subset access remain unverified. No catalog row or fresh/test outcome was requested, no real role/threshold/selection manifest was built, and actual counts remain unavailable.

All726 inventoried historical raw/processed/artifact files and the master are byte-preserved. Production source/lock and scientific sampling/split rules are unchanged.104 tests pass in16.96 seconds, lint/format pass and the original10,000-row/5,327-reference pilot reproduces. See [handoff](../docs/phase03_routes03.md) for source citations, immutable range/outcome lineage, schema gaps, resource/evidence/commands and the concrete remaining verification steps. Stopped at the blocked Phase03 gate; no Phase04 work began.


## Phase03 supplement04 authorization, measured outcome and stop — 2026-12-26 UTC

The user authorized a bounded campaign to verify official DR9 supplement live schema,joins and extraction path while preserving pilot exclusions/failure history and stopping at the Phase03 gate. A prospective plan froze45 minutes,256 HTTP attempts,12 failures/3 consecutive per route,16 research operations,16MiB aggregate and five full rows on prespecified exposed IDs. An explicit metadata-navigation refinement retained all original budgets and the immutable deadline.

The actual shard header declares183 columns and the required photometry fields. Eight documentation/repository reads and80 successful direct HTTP requests verified14 header blocks,61 identity-only reads and five exposed records, transferring51,393 bytes. All five exact target/imaging/composite keys and160 photometry values match the saved pilot. Independent Astropy decoding, strict coordinate checks and offline binary-search replay pass. This verifies one RELEASE9010 shard/probe, not global completeness or the fresh frame.

The next source-metadata command was not executed because automatic approval review hit a usage limit. Its script creation/request did not run; there is no source-index result. The original deadline elapsed before the user's generic continuation was processed. No budget was reset and no later network request was attempted. Offline validation/handoff continued, distinguishing successful remote evidence, the execution-review failure and the interruption.

All104 offline tests, lint/format and the original10,000-row/5,327-reference pilot reproduction pass.862 historical files and master/source/lock hashes are unchanged; every pilot exclusion is retained. See [handoff](../docs/phase03_supplement04.md) for actual outputs, reproducible checks, new failure/lineage evidence, resources and limitations. Real role/group/selection counts, learned thresholds and final-test manifest remain unavailable. Stopped at the blocked Phase03 gate; Phase04 is untouched.


## User-directed source-only follow-up and final Phase03 stop — 2026-12-26 UTC

The user said continue after the original execution-review failure. A separate prospective20-minute/96-additional-request source-only follow-up preserved the sealed expired campaign and shared all original cumulative row/request/identity/byte caps. Automatic review succeeded again through the normal require_escalated path. Two local failures were retained: trailing NUL string padding caused a decode assertion; an accidental default-sandbox retry failed DNS with no data. Correct decoding/escalation then completed the check without replacing raw evidence or exceeding cumulative limits.

Live header/ETag binding,87 metadata tuples, all five known source keys and both exposed partition boundaries verify and replay offline. The source tuples contain only IDs, survey, program and HEALPix; no outcome/photometry was read. The13,542-record physical interval is metadata, not an eligible cohort count. Follow-up90 requests(89 successful/one DNS failure) transferred7,935 bytes and sealed in332.74 seconds. Cumulative170 requests,149 navigation requests,413 budgeted identity/metadata values and59,328 bytes remain below original caps; the five original exposed full rows are the only full records.

All1,619 baseline files, including the original campaign/outcome and earlier histories, remain byte-identical. Production code/lock/master and all pilot exclusions are unchanged. The recent104-test/lint/format/pilot suite remains passing, with new independent metadata decode/binary-search/boundary replay also passing. The [latest handoff](../docs/phase03_supplement04_resume.md) records exact lineage, failures, measurements, limitations and commands. A bounded profiled production acquisition adapter, fresh frame and actual spatial/selection manifests remain the next Phase03 dependencies. Stopped at its acceptance gate; it is not declared passed, and Phase04 has not begun.


## Phase03 campaign05 completed core gate and stop — 2026-12-28 UTC

The explicitly authorized official-route campaign completed100000 source rows in132 logical batches (103 nonempty,29 empty), preserving the4000-row corrected prefix and all historical records. Native source/rank/join replay and independent Astropy checks pass.96145 objects match photometry;3855 unmatched and186 ambiguous raw rows are audited/quarantined.59951 satisfy the unchanged BGS/LRG reference;57255 satisfy strict-mask sensitivity. Pilot overlap is zero and all37 reserved cells/exact key exclusions are preserved.

Frozen role objects/groups: train32564/29, validation9017/8, calibration5719/5, test9374/8, adaptation3277/3. All18 train/calibration selection variants and equal-size controls reproduce for seeds17/43/101; train-only median/IQR/q75 and fixed reference hashes verify. Default prohibited label/test-covariate loaders reject access; private verification reads IDs only. No raw/test redshift EDA or model fitting occurred.

The natural-direction registry is only partially supported: South train20651/19 groups, South calibration4486/4, North test2000/2, North adaptation1283/1, North validation0. No target-domain validation claim, direction flip, reseeding or borrowing is permitted. A prospective decision is needed before using this secondary comparison; the primary controlled-construction gate passes without hiding this limitation.

All2461 historical files and the master/lock are unchanged.112 tests pass in19.52s, lint/format and pre-resume locked offline sync/build pass; final package/changed-file/resource evidence is linked from the [handoff](../docs/phase03_fits05.md). Acquisition took5560.72s from the original start,11088 attempts (11085 validated206, one operator interruption, two recovered connection closures),4957241268 body bytes plus1MiB conservative allowance and2885402028 archived response bytes. Peak acquisition RSS188841984bytes; benchmark construction546684928bytes and76.96s. At validation data/artifacts occupy3.005GB logical/3.243GB allocated file bytes, within5GB; final post-build accounting is separate. All older failures and both local campaign05 setup failures remain visible.

The complete [handoff](../docs/phase03_fits05.md), [acceptance evidence](evidence/phase03_fits05/validation.json), [fixed QA flow](evidence/phase03_fits05/fresh_quality_audit.json), [preservation proof](evidence/phase03_fits05/preservation_after.json) and final package inventory are the reviewable result. Core Phase03 acceptance evidence is ready, not a scientific hypothesis result or automatic human approval. **Stopped here; await a separate explicit Phase04 prompt.**


## Phase04 authorization and start

User: “move to next task” following the completed Phase03 gate. Advance to Phase04 baselines/replication only, preserving the frozen benchmark and every exclusion/failure. The core Phase03 gate is accepted for this development step; secondary South→North remains deferred. See research/phase04_protocol.md and configs/phase04.json for the prospective bounded plan. Stop at Phase04 acceptance; Phase05 is unauthorized.


## Phase04 completed gate and stop — 2026-12-28 UTC

The [handoff](../docs/phase04.md) records the frozen plan, resource profile, actual B0–B3/method replication, all candidate settings, validation point and quantile findings, per-seed/block summaries, safe numeric artifacts and replay. All120 offline tests, locked sync/build/source-byte checks, exact historical preservation and real24-model replay pass. Full campaign194.06s/255705088bytes peak RSS. F1 mean normalized RMSE: B0.159616,B1.057968,B2.049808,B3.051786; uncalibrated B3 mean90% coverage.878230. These are development findings only; no final test, new science sample, calibration, ratio, P1 or cosmology work. The retained package-inspection assertion was corrected without changing science outputs. Stop at Phase04 acceptance; researcher review pending and Phase05 unauthorized.


## Phase04 approval / Phase05 start

The researcher explicitly approved Phase04 and authorized Phase05 probabilistic inference and validation diagnostics only. Frozen benchmark and closed final test remain unchanged. See research/phase05_protocol.md/configs/phase05.json. Stop at Phase05 acceptance; no Phase06 authorization.


## Phase05 completed gate and stop — 2026-12-29 UTC

See [handoff](../docs/phase05.md) and [acceptance](evidence/phase05/validation.json). Original training131.45s/694910976bytes peak RSS; no-refit descendant85.17s and795.21s cumulative from original campaign start, below7200s, with both retained generations below250MB and working storage below5GB. Six selected five-component64/64 MDNs on paired F1/F0 controls produce normalized150-bin masses and named CRPS/NLL/PIT/native/grid quantiles, with300/600 sensitivity and all subgroup/block diagnostics. Validation F1 mean CRPS.027173(P1)/.040104(B1); P1 mean90% coverage.899560. These are tuning-set findings only. One CDF rounding omission in a nonselected candidate is corrected within1e-12, with masks/counts; all fitted states/CRPS/NLL/quantiles remain exact. All126 tests, exact69898-file preservation, six density replays and24 Phase04 compatibility replays pass. No test evaluation, calibration, reweighting, cosmology or new Git publication. Stop; Phase06 is unauthorized.


## Phase05 approval / Phase06 start

The researcher explicitly approved Phase05 and authorized Phase06 calibration and selection mitigation. The prospective plan is configs/phase06.json and research/phase06_protocol.md: spatially cross-fitted domain ratios,24 bounded weighted/unweighted P1 fits, three moderate-source B3 fits, then separate calibration thresholds after predictor freeze. Test/adaptation redshifts and test covariates remain closed; no new data or Phase07. Earlier stop statements are historical.


## Phase06 completed gate and stop — 2026-12-29 UTC

See [handoff](../docs/phase06.md), [acceptance evidence](evidence/phase06/validation.json) and the frozen comparison registry.131 offline tests,24 P1/15 calibrator/21 interval-record replays and prior Phase04/05 compatibility replays pass. All71,064 inventoried historical files and master/lock are byte-identical. Profile61.07s/251035648bytes peak RSS; Stage A199.90s/326844416bytes; Stage B46.51s/257867776bytes. One CPU thread, no network requests or dependency installation. Acceptance-phase outputs174502458bytes; final packaging accounting is separate.

F1 moderate unweighted/weighted mean CRPS.028391/.028669; F0.034417/.035379. Cap5 wins only among weighted options, but weighting is worse in five of six cells. Moderate B3 mean90% coverage raw/global/group=.872611/.889246/.891908, with wider intervals.895 summed row/record instances have nonnested nominal levels; individual endpoints remain ordered/nonempty. This is reported, not repaired after assessment. All are development findings, not final-test/hypothesis results. Three adaptation/eight validation blocks, shared source representation and unverified exchangeability/conditional shift limit claims. Severe/gap fitted comparisons and natural direction remain deferred. Test/adaptation redshifts and test covariates stay closed. Stop at Phase06 acceptance; no Phase07 authorization.


## Phase07 explicit authorization and prospective scope

The researcher approved Phase06 and requested validation-only population reconstruction and fixed-cosmology geometric sensitivity. Follow research/phase07_protocol.md and configs/phase07.json. Reuse frozen models, selected caps and calibrators without fitting or reselection. Primary150-bin piecewise-uniform masses,300/600 sensitivity, identical populations/weights and fixed radiation-free H0=70,Om0=.3 cosmology. Calibration/test/adaptation/training redshift values stay closed, as do test covariates. Stop at Phase07 gate; no Phase08 or publication.


## Phase07 completed gate and stop — 2026-12-29 UTC

The [handoff](../docs/phase07.md), [acceptance](evidence/phase07/validation.json) and experiment registry describe93 normalized population estimators on9017 validation objects/eight blocks.136 tests and full numerical replay pass; no fitting/reselection/calibration.36 density stacks and57 point histograms produce9-cohort records,315 family/cohort summaries and480 paired contrasts. All71,428 historical files/master/lock and Phase06 comparison/calibration states are byte-identical. Profile27.87s/309657600bytes RSS; full97.27s/661782528bytes. One CPU thread, no data/network acquisition or runtime dependency changes.

F1 random P1/unweighted moderate/selected weighted absolute mean-z bias=.001225/.001360/.001940; geometric integral=.000783/.000978/.000922. F0 selected weighting worsens mean bias and geometric point estimate versus unweighted; both C2 geometric intervals include zero. These are development trade-offs, not hypothesis confirmation or parameter measurement. Quadrature8/16 agrees1.62e-14; densities and point histograms have different finite-grid sensitivity. The original broad-bin discrepancy and resource-count reconciliation are retained. Numerical choices freeze in data/raw/phase07-population-v1-numerics; original Phase06 comparison hash is unchanged. Final-test data stay closed; stop at Phase07 acceptance, no Phase08 authorization.


## Phase07 final phase-tag provenance correction

The final provenance audit found that the Phase07 run inherited phase06 from a shared seal helper despite its correct phase07 kind/config. Initial acceptance omitted that phase-field assertion. Preserve v1 profile/run/report/package, first acceptance, e5f667... source freeze and phase07-phase-tag-failure. Fix the explicit phase override and regression assertion; use configs/phase07_v2.json and a new source freeze. Recompute the same diagnostics without fitting, require every scientific metric/array to match v1, and retain both generations within the original200MB/7200s cumulative bound. Test remains closed. Earlier gate-passed statements describe the retained initial checkpoint; final gate waits for corrected provenance.


### Corrected Phase07 final gate

v2 completed94.00s/701857792bytes RSS after corrected profile27.82s/317849600bytes. All136 tests,93-estimator replay and71428-file preservation pass. All15,057 scientific arrays and metric JSONs match v1 exactly, with corrected phase07 tags. No refits, new choices, dependency/data changes or final test. Source SHA256f6976535a8e1d5791f6d1efb1dc93d980c7b72f64055b4c710c8392d53d91aeb; see validation_v2.json and the new numerical freeze. Original v1, its first acceptance/report/package/source and both failure histories remain unchanged. Cumulative wall clock at corrected scientific acceptance was1258.72s from the original freeze, below7200s; final package/storage evidence is separate. Stop at corrected Phase07 acceptance; no Phase08 or publication.


## Phase08 explicit authorization

The researcher approved Phase07 and requested the locked final evaluation/analysis, preserving frozen comparisons and failure history. This supersedes historical Phase08 stops. Freeze the Phase08 implementation/analysis protocol and pass synthetic/validation checks before final-test value access. Seal all primary predictions before a scoped test-redshift read. Reuse every frozen model/cap/calibrator/numerical choice; no fitting, reselection, new cohorts/models or acquisition. One registered campaign allows deterministic integrity replay, not iterative test-driven development. Carry severe/gap/natural-direction deferrals explicitly. Stop at Phase08 acceptance; no Phase09, publication or Git push.


## Phase08 final gate

Phase08 locked evaluation checks pass for the frozen completed comparisons: 9,374 test objects / eight sky blocks, 57 models + 15 calibrated intervals, 93 population estimators, 138 offline tests and exact numerical replay. All 72,470 historical files/master/lock and the frozen comparisons are preserved. The final holdout was opened once after prediction freeze and is now exposed; no test-driven changes or new fits occurred. Weighting shows calibration/CRPS trade-offs; severe/gap/natural-transfer fits remain deferred. Stop at Phase08 review; no Phase09, commit, push or publication. See docs/phase08.md and research/evidence/phase08.


## Phase09 explicit authorization and completed gate — 2026-12-31 UTC

The researcher approved Phase08 and explicitly requested Phase09, preserving frozen results, deferred comparisons and failures. This supersedes historical Phase09 stops. Phase09 checks pass: the seven-view static explorer preserves frozen Phase08 results, deferred comparisons and failure history. All 148 Python tests, four frontend tests, 28 browser page audits and eight interaction checks pass; deterministic export replay and exact aggregate agreement pass. All 73,506 historical files were checked; prior data/artifacts/master/lock are byte-identical and CLI dispatch is the sole prior source change. No new catalog-value access, scientific fitting, deployment or Git publication occurred. The final holdout remains exposed. Stop at Phase09 acceptance; await separate Phase10 authorization. See docs/phase09.md and research/evidence/phase09/final_validation.json.

The measured v2 aggregate export is 17,483,464 bytes / 52 files; initial JSON is 178,477 bytes. Exact source checks retain all nine cohorts, original infinities and paired uncertainty. No object examples were exported. Original v1, guard stops and all browser/tooling failure generations remain local. See the handoff for scope, real-source hashes, commands, changed-file groups, resource bounds and release limitations.


## Phase10 explicit authorization and local preparation gate — 2026-12-31 UTC

The researcher approved Phase09 and authorized manuscript/release preparation, preserving frozen results, deferred comparisons and failures. They supplied author name Mihir Pandya and explicitly selected MIT; affiliation/ORCID are omitted. Phase10 local manuscript and MIT release candidate prepared for author review. Automated checks pass:167 source-only Python tests, four frontend tests, exact original-source cached replay of57 models/72 records/93 population estimators, byte-identical clean static/PDF/manuscript rebuilds, CFF schema validation and exact frozen aggregate agreement. Frozen results, deferred comparisons and failure history remain preserved. Public-release readiness remains conditional on full official survey acknowledgments, human scientific review and manuscript distribution/submission rights. Stop at the Phase10 review gate; no public posting, DOI, Git publication, submission, deployment or outreach sending has occurred.

The selected manuscript is16 pages with18 primary references,55 scalar trace records and31,077 exact aggregate metric/paired CSV rows. Source-only testing found and fixed an omitted synthetic-origin.txt packaging fixture; all old science/test source remains unchanged. The exact cached replay uses the original scientific source checkpoint, not a retrospective release hash. See final_validation.json for the review seal, current package/checksum identities, preservation/resource results and open human/publication requirements.


## GitHub checkpoint authorization through Phase10

The researcher explicitly requested committing and pushing Phase09 and Phase10 work to the existing GitHub repository, keeping local data/model artifacts excluded and preserving all frozen results and failure history. This supersedes historical Git stops for this source checkpoint only; it authorizes no new science, dataset/model release, DOI, journal/preprint submission, deployment or outreach sending.

The checkpoint retains the Phase10 author-review status, all frozen comparisons/source identities and local failure generations. Publication preflight is separate from the scientific gates. It verifies staged bytes, synthetic/frontend tests and exclusions without refitting, new catalog access or modifying sealed results. Generated output/ is now ignored alongside data/artifacts/caches; original manuscript source and bounded aggregate figures remain review documentation.
