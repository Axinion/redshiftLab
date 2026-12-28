# Phase 03 spatial and selection protocol

Version 0.1, 2026-12-26 UTC. Phase 02 was explicitly approved; the researcher authorized Phase 03 only. The [master](../RedshiftLab_Master_Project_Plan.md) and approved [protocol v0.1](protocol.md) remain unchanged. This addendum fixes implementation choices and distinguishes engineering checks from the still-required real split/identity freeze.

## Eligible frame and exclusion boundary

All 10,000 Phase 02 source objects are exposed development data. None may be relabeled as final test. Preserve their exact target IDs, positive imaging IDs, release/brick/object keys, earlier-probe identities and all 37 reserved NESTED NSIDE8 cells. Exclude these from every fresh role as a conservative rule. At NSIDE16 all four children of each reserved cell remain excluded. Do not interpret imaging ID 0 as a physical shared object; zero/invalid identities are separately rejected.

A fresh bounded 100,000-source-row acquisition is a necessary dependency. The [acquisition config](../configs/phase03_acquisition.json) defines a deterministic convenience frame from ten-degree point grids in RA80–260/Dec0–70 and RA0–50 or300–350/Dec−20–30, unique NSIDE8 cells, with pilot cells removed, sorted then shuffled by seed20261225. These are declared rectangles, not an assertion of the DESI footprint. Keep fixed bright/dark order, Main/GALAXY/primary source records, ascending exact target IDs, source-before-join limits, and the Phase 02 BGS/LRG eligibility policy. Unknown acquisition probabilities preclude survey-prevalence claims.

The plan caps source rows100,000, per-query source rows1000, response bytes1 MiB, logical response bytes128 MiB, unsuccessful invocations40, wall time3600s and workers1. Each transport has timeout20s and at most one retry. An immutable start fixes the deadline across resumptions. Queries/failures/interrupted invocations are immutable. Query variants may reduce the materialized source projection and use a correlated photometry lookup capped at two matches; duplicates still halt, never arbitrary first-row selection. No failed or empty stratum is replaced. Do not expand these caps or fetch a global catalog to conceal an access failure.

## Spatial assignment before label-dependent eligibility

Use NSIDE8 NESTED groups. The exposed-pilot comparison found 21 occupied reference cells at NSIDE8 versus28 atNSIDE16, with minimum cell counts67 versus2. Coarser grouping is a conservative spatial unit choice, not proof of independence or adequate future counts. No unexposed/test outcome informed this choice.

Exact identity validation, shared imaging-key quarantine, coordinate validity and pilot exclusions occur before allocation. Assign the identity-clean spatial candidates using only group IDs and pre-quality group counts. Require at least ten occupied groups. A seeded shuffle reserves two groups per role; allocate remaining groups largest-count first to the least-filled target share. Target whole-group fractions are55/15/10/15/5 for train/validation/calibration/test/adaptation. One group has one role, and IDs/imaging/brick keys cannot cross roles. Fractions are approximate after fixed eligibility.

Freeze the allocation before automated redshift/quality eligibility. Apply the unchanged reference rules, including `0.001 < z_spec <= 1.5`, without outcome-driven repartition if resulting counts are inadequate. Require at least two eligible groups per role for this implementation gate. If infeasible, report it rather than borrowing test data or trying seeds against outcomes. The retrospective label-restricted reference is not a deployment selection rule.

## Label and covariate access

Automated fixed QA and archival copying are permitted. Human-readable final-test redshift distributions, residuals, predictions and outcome metrics are closed. Role identities/groups are separate from photometric covariates and private labels. Predictor covariates are exactly the 15 approved flux/inverse-variance/transmission fields; target IDs align rows but never enter model arrays. Diagnostic PHOTSYS/magnitude/missingness live in separate design files. Target bits and spectroscopy remain private diagnostics and never predictor or deployable calibration-group inputs.

Default fitting/design loaders refuse test covariates. Label loaders currently expose train/validation only; calibration/test/adaptation labels are closed. Adaptation fitting may use only its designated covariates. Default benchmark verification hashes raw/private files and reads only identity columns from closed label artifacts; it recomputes allocation, thresholds and selections without parsing test label values. File permissions and API guards enforce a research workflow, not adversarial/cryptographic filesystem isolation. A later explicitly authorized phase must add any required label access; current code does not silently open final test.

## Controlled selection and fixed references

Use the [frozen split config](../configs/phase03_split.json). Learn the positive-flux corrected r-magnitude median, IQR and q75 **only from eligible unselected training covariates**. Abort on insufficient valid training magnitudes or zero IQR; do not substitute test/calibration thresholds. Let `t=(m_r-m50)/IQR`:

| Condition | Acceptance probability |
|---|---|
| Moderate | `0.25 + 0.75*expit(-2*t)` |
| Severe | `0.05 + 0.95*expit(-4*t)` |
| Support gap | `1` for finite magnitude≤training q75, `0` for larger finite magnitude. |
| Invalid/nonpositive r flux | `1` in every condition, with an explicit validity category. |

Use seeds17,43,101 with separate reproducible RNG streams for role, condition and biased/control draw. Training and calibration source selection are independent. For each realized biased sample, draw a uniform without-replacement control of identical size from that same parent role. Validation/test/adaptation remain unchanged across all seeds, features and conditions. Record every parent ID, probability, selected/control indicator, expected/realized size and source group count. Mathematical probability floors are not empirical overlap guarantees.

Primary deployable groups are r-bright/r-faint at the training median plus invalid-r. Below200 selected calibration objects in a group, freeze a global fallback and disclose counts; do not claim group-validity guarantees. Secondary cohorts are missing WISE, north/south PHOTSYS and overlapping BGS/LRG/ELG diagnostics. Membership overlaps remain explicit. ELG-only redshift quality is still unverified because [O II] inputs are absent; ELG overlaps qualify only through the unchanged BGS/LRG routes.

Overlap reports use training/source and dedicated adaptation covariates, with fixed training-quantile bins. Report zero probabilities, empty source bins occupied by adaptation, missing-r counts and artificial-acceptance oracle ESS. These are resampling diagnostics, not a fitted density-ratio model or mitigation result. No test covariate is used to estimate weights or design thresholds. No predictive model/preprocessor/calibrator is fitted in Phase 03; selected-source preprocessing belongs to its later authorized fitting phase.

Freeze the secondary natural direction South-source→North-target, with South calibration, North adaptation and a fixed North subset of final reference IDs. Validation supervision/access must be disclosed later. If actual counts/blocks make a direction unavailable, report that failure; do not flip direction based on outcomes. No causal attribution to PHOTSYS follows.

## Gate and missing-input rule

The real gate needs unexposed data, actual disjoint role/identity/group manifests, adequate recorded counts, deterministic seed/hash reconstruction and verified selection mechanisms. Synthetic tests establish code properties only. If acquisition fails, leave the actual role counts, learned real-data thresholds and final-test ID manifest explicitly unavailable. Do not create an empty/fake test manifest or split the exposed pilot to obtain a passing gate. Preserve all work and failures, report the blocker, and stop before Phase 04.


## Campaign02 access addendum — 2026-12-26 UTC

A separately authorized continuation preserved the original exhausted campaign and every scientific split/selection default. Its [new access config](../configs/phase03_campaign02.json) gated bulk on a validated source plus matched-photometry response, using at most eight exposed-ID diagnostics,20 seconds each and300 seconds wall time. All eight timed out; no fresh-frame start or real split execution occurred. The [prospective frame plan](../configs/phase03_acquisition_campaign02.json) retains original cells/order/source caps/exclusions and was not executed. Actual role counts, thresholds and final-test identities remain unavailable. See [campaign02 handoff](../docs/phase03_campaign02.md). Both campaigns are stopped; no budget reset, pilot substitution or Phase04 authorization follows.


## Official routes03 investigation addendum — 2026-12-26 UTC

The separately authorized [official-route investigation](../configs/phase03_routes03.json) verified metadata transport and an actual redshift schema, while preserving every scientific rule and pilot exclusion. Its full combined DR9 contract and bounded selector remain unverified; no catalog row or fresh frame was acquired. Both count caps are exhausted and the gate remains blocked. The [current handoff](../docs/phase03_routes03.md) records evidence and remaining requirements. This addendum changes no selection probability, split, quality rule, exposure boundary or phase authorization.


## Supplement04 verification addendum — 2026-12-26 UTC

The [bounded supplement campaign](../configs/phase03_supplement04.json) verified live photometry and exact joins/lookup for five already-exposed pilot objects. All scientific sampling, quality, split/selection and exposure rules are unchanged. Its documented source metadata refinement was not executed after an approval-review failure; the original deadline has elapsed. No fresh frame or real manifest exists. See [current handoff](../docs/phase03_supplement04.md) and [remaining source-subset protocol](phase03_source_subset_protocol.md). This is a stopped Phase03 campaign, not Phase04 authorization or an implicit new budget.


## User-directed source-only follow-up result

A separately bounded continuation preserved the original supplement campaign and shared its cumulative caps. Live source identity/partition lookup now verifies for the exposed pilot probe, without reading outcomes or new photometry. All scientific sample, QA, split, selection and exposure rules are unchanged. The [latest handoff](../docs/phase03_supplement04_resume.md) supersedes the earlier source-check status while retaining every failure. Production acquisition/profiling and actual fresh spatial/selection manifests remain pending. Stop at the Phase03 gate; no Phase04 authorization follows.


## Fresh official-FITS campaign05 transport addendum

The user authorized bounded fresh-frame acquisition and completion of the actual spatial/selection benchmark. configs/phase03_fits05.json preserves the original source cells/order,1000-row stratum caps,100000-row total,source predicates and all exclusion/quality/split rules. Native source partitions are streamed before ascending-TARGETID cap and LEFT JOIN; physical HEALPIX order is never substituted for that source sample. Canonical CSV remains<=128MiB. The separately frozen FITS transport budget is3GiB,12000 HTTP attempts,2h immutable acquisition deadline,1MiB/request,20s/no automatic retry,20 failures/3 consecutive and one worker, within5GB storage/RSS guardrails. Raw ranges,reservations,headers,source mapping and prior-outcome pins are immutable and offline replayed. Physical archives may include automatically parsed out-of-sample records; no fresh outcome EDA or test-driven design is permitted. No scientific resampling or model method changed.

### Campaign05 exact source-contract correction and measured transport continuation

The official source exposes OBJTYPE, so the master’s `OBJTYPE=TGT` predicate now applies before the unchanged GALAXY/primary TARGETID cap. The earlier DataLab proxy omitted this unavailable input. Before any canonical batch existed, identity-only diagnosis found the proxy cap populated by negative SKY/blank IDs. That validation failure and raw ranges remain immutable; no role or outcome-driven design changed. The corrected v2 prefix has4000 canonical source rows. `phase03_fits05_compressed.json` inherits it and every request/failure, preserving the original deadline while explicitly amending cumulative physical8GiB/archive3GiB/24000attempt bounds after the first blinded profile. One unknown interrupted curl transfer is conservatively charged1MiB. Standard-library gzip/keep-alive change transport only; no dependency, scientific mask, selection seed, exposure or role rule changed. See the current decision log and immutable amendment/checkpoint/execution-source bundles.
