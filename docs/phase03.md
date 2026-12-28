# Phase 03 handoff

**Status: stopped at the Phase 03 gate, which remains blocked on fresh unexposed data access. The implementation/tests pass, but no real final-test identity manifest is created.** The researcher approved Phase 02 and authorized spatial splits and the selection benchmark, preserving all pilot exclusions and stopping at the Phase 03 gate. The final acquisition outcome is recorded below. No Phase 04 work is authorized.

## Implemented scope

The [Phase 03 protocol](../research/phase03_protocol.md) freezes a fresh unexposed frame, NSIDE8 whole-group allocation, 55/15/10/15/5 target fractions, train-only r-magnitude thresholds, three fixed selection seeds, matched-size random controls, source/adaptation overlap diagnostics and a fixed South-source→North-target natural comparison. These choices do not use final-test outcomes.

All existing 10,000 catalog rows are pilot-exposed. Their 37 NSIDE8 cells, exact target IDs, positive imaging IDs, brick/object keys and earlier probe exclusions remain protected. The [preservation inventory](../research/evidence/phase03/preservation_before.json) records 459 original raw/processed files. The [pilot regression](../research/evidence/phase03/pilot_regression.json) verifies the original 10,000-row/5,327-reference-object processed snapshot under the updated code without changing it.

New code:

| Module | Actual behavior |
|---|---|
| [frame.py](../src/redshiftlab/data/frame.py) | Bounded fresh core-frame acquisition/resume and hash/query/schema/ID revalidation. One immutable start/deadline, original failure history and exact query variants. |
| [design.py](../src/redshiftlab/splits/design.py) | Whole-group seeded count balancing, training-only threshold fitting, moderate/severe/gap probabilities, independent source/control draws and overlap/oracle-ESS diagnostics. |
| [bundle.py](../src/redshiftlab/splits/bundle.py) | Immutable role/identity/feature/label artifacts, cohort registry, selection manifests, exposure checks, default closed test/adaptation interfaces and offline benchmark reproduction. |
| [CLI](../src/redshiftlab/cli.py) | Adds `frame-fetch`, implements `split`, extends `reproduce`; later model/calibration/cosmology commands remain disabled. |

The reusable query factory preserves the original <=250-row pilot guard while allowing the separately bounded <=1000-row Phase 03 frame. Physical formulas, Phase 02 quality cuts, the dependency lock and the master are unchanged.

## Blinding and benchmark rules

Identity/coordinate/pilot/shared-imaging exclusions precede role allocation. Allocation uses only identities, spatial groups and pre-quality counts, with at least two whole groups per role. Fixed automated spectroscopic eligibility follows; no outcome-driven seed or role redesign is permitted. The reference stays explicitly restricted to the available BGS/LRG quality routes. No ELG-only [O II] quality is invented.

Role covariates contain only the 15 approved photometry fields plus alignment IDs. Positions and target/spectroscopic metadata do not enter predictor arrays. Design metadata are separate. Test covariates are closed to default fitting/design loaders; calibration/test/adaptation labels are closed. Adaptation fitting may access only its designated covariates. Private label artifacts use restrictive file permissions. These are application/workflow guards, not adversarial filesystem security.

Default benchmark verification hashes raw/private data and reads only IDs from closed label files. It recomputes whole-group allocation, training-only magnitude thresholds, exact selection/control identities/probabilities and summaries without parsing final-test label values. Synthetic integration checks spy on private-file reads and test that closed files are accessed only through their identity columns.

Moderate/severe selection floors/slopes are .25/2 and .05/4. The support gap excludes finite r magnitudes above the training q75; invalid/nonpositive-r objects have probability1 in every condition. Independent RNG streams separate seeds17/43/101, role, condition and biased/control sampling. Uniform controls match realized biased sample sizes within the same source role. Validation/test/adaptation identities remain fixed. Sparse calibration groups (<200) receive a disclosed global fallback; no group-coverage guarantee is inferred.

No predictive model, density ratio, calibrator or cosmology computation is fitted/run. Future selected-source preprocessing must fit only its selected training IDs; pilot states are not reused. Source/adaptation occupancy and known artificial-acceptance ESS are diagnostics, not mitigation findings. Real learned thresholds and real selection counts require the unexposed frame and are unavailable until it succeeds.

## Checks and evidence boundaries

The [offline checks](../research/evidence/phase03/checks.json) cover packaging, all earlier tests and new query-bound/exclusion, spatial disjointness, threshold-role, probability-floor/gap, invalid-r, exact-ID, independent RNG, matched-control, label-mutation independence, private-read and tamper tests. The end-to-end acquisition/split/replay fixture is explicitly synthetic and cannot establish astronomical counts or a real final test.

The [pilot resolution comparison](../research/evidence/phase03/pilot_group_resolution.json) uses only exposed data: 21 occupied reference cells at NSIDE8 (minimum67) versus28 atNSIDE16 (minimum2). Choosing coarser groups does not establish independence. The [synthetic design resource profile](../research/evidence/phase03/synthetic_design_profile.json) operates on 100,000 generated IDs/magnitudes and 18 selection draws, generating no redshifts. It measures design computation only, excluding real parsing/QA/full I/O. Its role counts are synthetic, not actual split counts.

## Reproducible commands

From the project directory, these are read-only plans/checks:

```bash
.venv/bin/redshiftlab frame-fetch --config configs/core.yaml --plan configs/phase03_acquisition.json --schema data/raw/phase01-schema-rest-20261225/schema.json --dry-run
.venv/bin/redshiftlab split --input data/raw/phase03-frame-v1 --config configs/phase03_split.json --dry-run
REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib XDG_CACHE_HOME=.cache .venv/bin/python -m pytest -q
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests
UV_CACHE_DIR=.cache/uv UV_PYTHON_DOWNLOADS=never uv sync --locked --offline
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle data/processed/phase02-physics-v2
```

`--execute` on `frame-fetch` uses the frozen campaign and remaining original budget, never a reset. After a completed fresh frame exists, `split --execute` can create the configured immutable benchmark. A dry-run is not evidence that the input exists or that actual final-test identities were frozen. Never substitute the exposed pilot or synthetic fixture to obtain a passing real-data gate.


## Final actual outcome — 2026-12-26 UTC

The bounded campaign stopped at **40 unsuccessful catalog invocations: 38 gateway/timeout failures and two explicit operator interruptions** while optimizing query structure. Every invocation remains linked to an immutable query/config/plan manifest, and the original start/deadline was never reset. All attempts concern the first planned sky/program stratum; it was never silently replaced. **Zero fresh rows were validated. This is an access failure, not evidence that the partition or survey contains zero objects.** No failed body/occupancy is reconstructed.

The campaign's wall span was **1,836.22 seconds (30.60 minutes)** from its immutable start to the last failed invocation, including resumptions, optimization pauses, metadata diagnostics and client gaps. It exhausted the unsuccessful-invocation cap before the one-hour deadline. At most80 catalog transport attempts follow from the configured two-attempt bound; exact attempt counts for the two interrupted invocations are unknown. Three separately recorded diagnostics also failed: a constant one-row query, one-row TAP metadata request, and a bounded source-existence query. These diagnostics contain no redshift values or identifiers. See [acquisition evidence](../research/evidence/phase03/acquisition.json) and the immutable failure-only outcome bundle at `data/raw/phase03-frame-v1-outcome`.

The official catalog data-model documentation was inspected as a fallback check, but an equivalent matched DR9 error/transmission/mask/identity contract was not verified. No multi-GB catalog was downloaded and no different sample or missing field was silently substituted. The observed failures do not establish a universal outage or mandatory registration.

| Acceptance criterion | Evidence | Actual gate status |
|---|---|---|
| Whole-group/object disjointness | Implemented and tested on an explicitly synthetic end-to-end frame; exact pilot target/imaging/brick/sky exclusions and cross-block duplicate quarantine tested. | **Real-data identity freeze unavailable.** |
| Actual role/cohort counts | Fresh input required; all existing rows are pilot-exposed. | **Unavailable, not invented zeros.** |
| Seed/hash reproduction | Synthetic split/selection replay, closed-outcome mutation independence, immutable guards and artifact tamper tests pass. | Engineering pass; real final ID/threshold hashes missing. |
| Selection mechanisms | Analytic floors, monotonic brightness preference, explicit invalid-r policy, zero-probability gap, independent streams, matched-size controls and ESS/occupancy code verified. | Engineering pass; no real source-selection counts. |
| Pilot preservation/blinding | All459 original raw/processed files unchanged; 37 reserved cells remain excluded. No pilot row promoted to test; no real final-test labels opened. | Preserved. |
| Tests/package/reproducibility |104 offline tests, lint/format, locked offline sync and wheel/sdist pass; original real Phase 02 snapshot reproduces. | Pass within implemented scope. |
| Real resource and final-test gate | No fresh benchmark was built; real end-to-end time/RSS and actual test manifest do not exist. | **Pending; Phase 03 is not declared accepted.** |

The [prospective freeze](../research/evidence/phase03/prospective_freeze.json) explicitly records actual role counts, real magnitude thresholds, selection counts and final-test manifest as unavailable. It is not a final-test manifest. There is no actual benchmark under `data/benchmarks/phase03-benchmark-v1`, no real split diagnostic figure, and no private real final-test artifact. The synthetic fixture and its temporary figures are engineering tests only and are not promoted into research outputs.

## Verification, preservation and resources

**104 tests pass in16.94 seconds**; the fresh runner's complete pytest command took17.33 seconds. All90 earlier tests remain included. The [check record](../research/evidence/phase03/checks.json) gives exact commands/results. Wheel/sdist construction, dependency synchronization and checks run offline; no new dependency was installed.

The original actual 10,000-row pilot and5,327-reference-object processed snapshot still reproduce under the final code. All459 original raw/processed files are byte-identical, including both Phase 02 snapshots, their failures and exposure artifacts; see [regression](../research/evidence/phase03/pilot_regression.json) and [preservation](../research/evidence/phase03/preservation_after.json). The master equals the supplied original and retains SHA256 `e210ebc023637359504fa2de8342072ea3583e9867154350319799d89ac8ef88`; the dependency lock is unchanged.

The100,000-row **synthetic design-only** profile took0.338 seconds and peaked at75,169,792 bytes (71.7 MiB) for that process. It generated no redshifts and excludes real parsing, QA and full Parquet/label I/O. It does not validate full real-core resource usage. Actual fresh-benchmark time/RSS are explicitly missing. Final data/artifact storage was14,247,020 logical bytes, free disk116,326,400,000 bytes, below the5 GB data/artifact cap. No paid resource, model training or later-phase experiment was used. See [resources](../research/evidence/phase03/resources_final.json).

Failure provenance can be verified offline without claiming data acquisition:

```bash
.venv/bin/python -c "from pathlib import Path; from redshiftlab.provenance import verify_bundle; print(verify_bundle(Path('data/raw/phase03-frame-v1-outcome'))['status'])"
```

Source/error/query details are retained; HTTP failure evidence consists of diagnostic excerpts, not complete failed response bodies. A source JSON/index with fake rows or an empty final test was deliberately not generated.

## Remaining work and stop

To close this gate, obtain a schema/provenance-verified, outcome-uninspected DR1/DR9 frame outside every preserved pilot exclusion, then execute/reproduce the implemented split and selection pipeline and record actual counts/block adequacy. Any continuation must preserve this exhausted campaign and document its own bounded access plan; do not reset or expand the sealed limits silently. A blind manual/official-subset route needs the same source contract and an explicit exposure audit. Do not borrow pilot objects or relax quality/blinding to manufacture a holdout.

The BGS/LRG restriction, missing ELG-only [O II]/OBJTYPE, unknown acquisition probabilities, spectroscopic error, photometric-system differences and lack of independence guarantees remain explicit scientific limits. No target/test outcome was used to redesign roles or thresholds. No model, calibration, population/cosmology result, commit, external message or deployment exists from this phase. **Stopped at the blocked Phase 03 gate; Phase 04 has not started.**


The [changed-file inventory](../research/evidence/phase03/changed_files.json) records source/config/test/document changes and small evidence. Raw attempts, logs, builds and all original data remain local ignored artifacts; no source subset or scientific output was publicly redistributed.
