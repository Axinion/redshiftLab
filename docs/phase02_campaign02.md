# Phase 02 continuation — campaign 02

Status: **10,000-row pilot complete; implementation acceptance checks pass; stopped for researcher review at the Phase 02 gate**. The researcher explicitly authorized completing the frozen 10,000-source-row pilot through a documented bounded campaign, preserving the existing snapshot/failures, rerunning validation, and stopping at the Phase 02 gate. No Phase 03 work is authorized.

## Preservation and sampling

The original [partial handoff](phase02.md), 2,750-row sealed index, processed run and historical failures remain intact. A [before inventory](../research/evidence/phase02_campaign02/preservation_before.json) records hashes of 191 original raw/processed/log files. The new index references the verified parent and its 21 original batches directly; no old row is downloaded again or copied into a replacement raw bundle. Verification recursively checks the parent, its 20 persisted failures, and exact inherited-prefix equality. The initial campaign's additional log-only failure remains documented separately; no old counter is reset or relabeled.

The [campaign config](../configs/pilot_campaign02.json) fixes a separate new campaign identity and budget. The original [sampling plan](../configs/pilot_plan.yaml), config, quality rules, source schema, source ordering and 250-source-row limits are unchanged. Continue at the next sky/program stratum, retaining empty queries and retrying failed ones without replacement. The overall frame remains a deterministic convenience pilot with unknown inclusion probabilities, not a survey prevalence estimate.

## Prospective bounds

At most 7,250 new source rows to reach 10,000 total; at most 75 new distinct logical strata; one sequential worker; at most 40 newly failed source invocations. Each request retains the 20-second timeout, retry=1 and 1 MiB response bound. The logical dataset response budget remains 64 MiB, including inherited bytes. A conservative upper bound is 230 new transport attempts. Five seconds separate failed invocations. The immutable campaign-start bundle fixes a 2,700-second deadline that cannot reset across resumptions. A new request is not started without room for the configured two attempts. Stop at success or the first exhausted bound. The 5 GB data/artifact cap remains unchanged.

## Implementation and verification

`pilot-continue` reads the bounded campaign config, verifies parent/config/plan/schema lineage and reuses the original prefix. It persists an immutable start and outcome. Parent and current failures are separate, recursively verifiable histories. Only transport failures are retried; schema, identity, row-bound and join errors halt the campaign. Subsequent verification reconstructs each batch's actual SQL/mapping and exact prefix. A completed campaign is not silently restarted.

The continuation regression checks cover bounds/type/lineage rejection, dry-run with no writes/network, prefix reuse without a request, intermittent-failure recovery, immutable deadlines, completed-run behavior and tamper detection in an ancestor's failure history. The original scientific/physics tests remain applicable because no physical or quality formula changed.

After acquisition, create a new processed run, rerun full-data quality/identity/join/feature/exposure audits and offline reproduction, record resources and preservation evidence, then stop. Earlier states are not overwritten. No final test, model, calibration, population estimator or cosmology calculation belongs to this campaign.

## Reproducible commands

From the project directory, the read-only plan is:

```bash
.venv/bin/redshiftlab pilot-continue --config configs/pilot.yaml --plan configs/pilot_plan.yaml --schema data/raw/phase01-schema-rest-20261225/schema.json --campaign configs/pilot_campaign02.json --dry-run
```

Authorized acquisition uses the same arguments with `--execute`. Campaign identity/deadline come from the frozen config and immutable start, not from a fresh run ID on each retry. No operation overwrites the sealed parent. Offline verification after completion is:

```bash
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle data/raw/phase02-pilot-v2
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle data/processed/phase02-physics-v2
REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib XDG_CACHE_HOME=.cache .venv/bin/python -m pytest -q
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests
```

Both real-data paths above now exist and reproduce offline. Completed/sealed runs remain immutable. Researcher review does not itself authorize Phase 03; that phase still requires a separate explicit prompt.


## Actual outcome and gate evidence — 2026-12-25 UTC

The campaign reached **10,000 source rows**, reusing all 2,750 parent rows and acquiring exactly 7,250 new rows. The combined index contains 70 logical batches: 21 inherited and 49 new. A stratum with only 69 qualifying objects was retained as such; the final request was capped at 181 rows to stop exactly at 10,000. No empty or failed stratum was skipped. All source rows joined to exactly one returned photometry record; usable imaging is assessed separately.

Acquisition took **527.52 seconds (8.79 minutes)** with **two new failed source invocations**. Successful responses record 50 transport attempts; the two retryable failed invocations each used at most two attempts, so the new campaign used at most 54 of its conservative 230-attempt bound. The new response bodies total **2,921,761 bytes**. The parent history remains 20 persisted failures plus one initial log-only failure; combined observed failed source invocations total 23, of which 22 have immutable failure bundles. The earlier failed asynchronous diagnostic is not a pilot-source invocation and is not folded into those counts. See [acquisition evidence](../research/evidence/phase02_campaign02/acquisition.json).

| Acceptance requirement | Actual evidence | Status |
|---|---|---|
| Complete the frozen bounded pilot | 10,000 exact-ID source rows; status success, complete_cap=true; same config/schema/plan and original prefix. | Pass. |
| Preserve original snapshot/failures | All 191 inventoried raw/processed/log files unchanged, including the sealed parent and historical failures. Recursive parent/failure verification passes. | Pass. |
| Reproducible joins, identities and quality | 10,000 unique targets; 5,327 reference-quality objects; no repeated target, positive imaging ID or brick key in the reference. | Pass locally; no global-catalog uniqueness claim. |
| Physics, invalid values and feature isolation | Full-data units/SNR/error/magnitude checks, finite aligned F0/F1/F2 float32 arrays, fit-ID hashes and development-only roles; no forbidden predictors. | Pass. |
| Leakage safeguards | Full raw identity denylist plus queried/imaging/probe exposure reserves; all 37 exposed NSIDE8 cells excluded from future final-test eligibility. No final split exists. | Pass at this phase; Phase 03 must consume these exclusions. |
| Offline reproduction and tests | New raw/processed snapshots and original processed snapshot reproduce; 90 tests, lint/format, offline sync and wheel/sdist checks pass. | Pass. |
| Resource measurement | 2.38-second full prepare, 215.5 MiB peak child RSS, about 13.67 MB data/artifacts; one worker, no new package or paid resource. | Within phase limits. |
| Researcher acceptance / next phase | Handoff and cohort limitations ready for review. | Await review; Phase 03 remains unauthorized. |

The [validation report](../research/evidence/phase02_campaign02/validation.json) records the individual assertions, source hash, exact counts and offline reproduction; the [executed supplementary audit recipe](../research/evidence/phase02_campaign02/validation_recipe.py.txt) is retained for inspection. The [preservation report](../research/evidence/phase02_campaign02/preservation_after.json) names the original inventory and confirms zero altered files. The master is byte-identical to the supplied original and the dependency lock is unchanged. Raw acquisition and final processed source hashes retain their respective versions; the final processed source hash matches the final tested implementation.

## Full-pilot audit and physical outputs

The baseline cohort has **8,020** objects; the available published BGS/LRG quality routes retain **5,327**; strict imaging sensitivity retains **4,964**. Reference counts are 3,428 south / 1,899 north, and 4,193 bright / 1,134 dark program. Target memberships overlap, so their counts are not disjoint. Four reference objects also carry an ELG membership bit but qualify through their BGS/LRG quality route; this does not validate the unavailable ELG-specific quality criterion.

There are **666 zero-imaging-ID records** and **six repeated positive imaging identities involving 12 rows**. All invalid/ambiguous records are excluded from the reference, without arbitrary first-row selection. The conservative raw duplicate flag totals 678 because it includes the zero-ID group; it is not evidence of 678 duplicated galaxies. Global combined-data checks include old/new overlaps. Source and imaging NSIDE64 indices agree for every valid returned coordinate.

The reference retains six negative g, six negative W1 and 23 negative W2 flux measurements. It also retains 170 objects with invalid/masked W1 and 81 with invalid/masked W2 measurements; these band-specific counts can overlap. Missing WISE does not remove an otherwise eligible optical reference object. All F0/F1/F2 features are finite float32 with shapes 5,327×9, 5,327×15 and 5,327×28. Their fit role is pilot_development; these states cannot be reused for a core partition. IDs, redshifts, quality flags, target bits, position, program and PHOTSYS remain outside predictor arrays.

Versioned outputs are [processed manifest](../data/processed/phase02-physics-v2/manifest.json), exact-ID raw/physical/quality/feature Parquet, JSON preprocessing states, reference row ledger, [quality/measurement audit](../research/evidence/phase02_campaign02/audit.json), [development exclusions](../research/evidence/phase02_campaign02/development_exposure.json) and [EDA figure](../data/processed/phase02-physics-v2/pilot_eda.png). The earlier 2,750-row outputs remain unchanged. These plots/counts are exposed development diagnostics, not tests of the scientific hypotheses.

## Correctness fix, checks and resources

The first physics attempt stopped before output creation because it assumed the first mapping file used the new run ID. Continued data deliberately inherit that batch from the parent. Preparation and reproduction now resolve the verified first batch record; the extended integration test exercises complete continued-pilot processing. No physical formula, quality threshold, sampling rule or raw byte changed. The [failed attempt benchmark](../research/evidence/phase02_campaign02/prepare_attempt01.json) and log remain, and pre-fix check/build artifacts were archived before final checks were rerun. This preserves the failure rather than presenting the first attempt as successful.

Final tests: **90 passed in 16.83 seconds**. Lint, format, locked offline synchronization and offline wheel/sdist construction pass; the final wheel contains byte-matching current campaign, acquisition and pipeline modules. The [check record](../research/evidence/phase02_campaign02/checks.json) and [original-snapshot regression](../research/evidence/phase02_campaign02/baseline_reproduction.json) contain exact results.

The full prepare command took **2.384 seconds**, peak child RSS **226,000,896 bytes (215.5 MiB)**, in a fresh runner with a warm font cache. The complete verification process peaked at 240,697,344 bytes (229.5 MiB). The phase's earlier 14.10-second smaller-run measurement included initial font-cache construction, so these are not directly comparable scaling measurements. Final data/artifact logical storage was **13,672,431 bytes**, free disk **113,868,800,000 bytes**, below the 5 GB working cap. Environment/cache are separate local infrastructure and may share hard links. See [prepare benchmark](../research/evidence/phase02_campaign02/prepare_benchmark.json) and [resources](../research/evidence/phase02_campaign02/resources_final.json). No model/core-runtime extrapolation is validated.

## Remaining scientific limits and stop

ELG-only quality still requires missing [O II] inputs, and OBJTYPE is unavailable from the verified Data Lab schema. The reference is explicitly BGS/LRG-restricted, not an exact DESI clustering catalog or a validated all-class galaxy sample. Review this restriction before core extraction. Unknown inclusion probabilities, TARGETID ordering, equal stratum caps, spectroscopic reference error, omitted extinction/zero-point/interband uncertainty and photometric-system differences remain as documented in the [protocol addendum](../research/phase02_protocol.md). The composite snapshot retains each batch's retrieval time; it is not claimed to be a globally simultaneous database snapshot or representative of the photometric sky.

The requested acquisition shortfall is resolved. Phase 02 implementation acceptance evidence is ready for researcher review. No further acquisition, Phase 03 split, model fitting, calibration, population/cosmology experiment, publication, commit or deployment was performed. The master remains unchanged.


The [continuation file inventory](../research/evidence/phase02_campaign02/changed_files.json) identifies new/modified source, tests, configs, documents and small evidence. Raw/processed data, acquisition logs and builds remain local ignored artifacts. Original historical handoff/evidence files were not overwritten.
