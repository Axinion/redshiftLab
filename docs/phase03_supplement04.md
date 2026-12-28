# Phase 03 official supplement campaign

**Live supplement schema, five-object joins and bounded photometry lookup are verified. Phase 03 remains at a blocked acceptance gate.** No fresh frame or real spatial/selection manifest was created. A planned source-index check was not executed because automatic approval review failed, and the original campaign deadline elapsed during the interruption. Phase 04 has not started.

The [master](../RedshiftLab_Master_Project_Plan.md) and scientific sampling/split rules are unchanged. Prior [route investigation](phase03_routes03.md) and both exhausted acquisition campaigns remain immutable historical evidence.

## Authorization and bounds

The user authorized a bounded campaign to verify the official DR9 supplement's live schema, joins and extraction path, preserving pilot exclusions/failure history and stopping at the Phase 03 gate. The [plan](../configs/phase03_supplement04.json) was frozen before network access: 45 minutes from an immutable start, 256 direct HTTP attempts, 20-second timeout/no retry, 12 unsuccessful attempts, three consecutive failures per route, 16 documentation/repository operations, 2 MiB per response, 16 MiB total and one worker.

Five exposed pilot objects were selected prospectively by exact positive imaging identity in the first available NSIDE4 shard. Full rows were restricted to those five objects. Navigation was capped separately at 160 requests and 2,048 identity values. No fresh rows, spectrum, full catalog, account, private credential, dependency installation, paid resource or later-phase experiment was authorized or used.

The [navigation refinement](../configs/phase03_supplement04_navigation.json) was recorded before a proposed source-index check. It allowed only an additional source identity/partition tuple under the same caps, deadline and five-row allowance. The original plan and reader version are preserved. No request using that refinement ran; no budget was reset.

## Actual file and schema

The [official DR1 supplement documentation](https://data.desi.lbl.gov/doc/releases/dr1/vac/lsdr9-photometry/) identifies Iron v1.1. The verified object is observed-targets/tractorphot/tractorphot-nside4-hp100-iron.fits in that release, accessed through the official AWS mirror. All responses bind to one ETag and advertised object size **524,640,960 bytes**. The whole object was not downloaded and no whole-file checksum is claimed.

Fourteen aligned header requests verified PRIMARY plus the complete TRACTORPHOT header: **183 columns, 2,117 bytes per record, 247,803 declared records**, FILENSID=4, FILENEST=true and FILEHPIX=100. Record count is file metadata, not an acquired or quality-selected cohort count. The [live schema](../research/evidence/phase03_supplement04/live_schema.json) records formats, byte offsets and header provenance.

All **32 mapped photometry fields** required by the existing extraction are present, including the 16 fields absent from the redshift file. Explicit aliases are Tractor TYPE to canonical morphology and OBJID to canonical brick_objid. TARGETID and LS_ID are exact int64 fields; imaging keys remain exact integers.

The compared FITS fields lack TUNIT cards. AB nanomaggy flux, inverse-variance, transmission and coordinate meanings come from the [official DR9 Tractor specification](https://www.legacysurvey.org/dr9/catalogs/), rather than invented header units or inference from values. The [schema contract](../research/evidence/phase03_supplement04/schema_contract.json) distinguishes documented units from live type/name verification.

## Joins and bounded extraction

Construction-code inspection supports TARGETID ordering: the consulted photometry writer uses the matching routine whose desitarget 2.6.1 implementation returns sorted-key indices. That dependency version is declared in the live file. The writer's consulted Git blob is e00138d440b8223104a6370db09f5e6d8af81313; the matching routine's blob is 3285d0b579fe17d2faaa2d08091dd04a9bf6e6e9. This is a code-based ordering basis, not identification of the exact file-producing writer commit.

Seventeen spaced identity checks, binary-search lookups and immediate-neighbor checks used **61 distinct eight-byte TARGETID reads**. Those responses contain no photometry, positions or labels. All sampled identities are strictly ordered. Five exact matches were then extracted using only their known record ranges, with If-Match binding. No arbitrary first/nearest row was chosen. The [join audit](../research/evidence/phase03_supplement04/join_probe.json) links every lookup and full-row manifest.

For all five objects, TARGETID, LS_ID and release/brick/object identities match the immutable pilot exactly. All 32 photometry fields match within the documented decimal-CSV versus binary-float tolerance. There are five unique target IDs, five unique positive imaging IDs and five unique composite imaging keys. All five are RELEASE 9010 in one shard; other photometric systems, shards and secondary-match cases were not verified.

The independent offline audit decodes each cached record with Astropy, reproduces all **160 field comparisons**, checks the binary-search branches and validates the coordinate differences with a stricter 1e-9 degree limit. The maximum observed coordinate difference is approximately 5.68e-14 degrees. It verifies actual byte ranges, source hashes and neighboring identities without new network access. No global catalog ordering, uniqueness or join completeness follows from this small probe.

## Actual campaign accounting and interruption

| Measurement | Actual result |
|---|---|
| Direct HTTP attempts | 80: 14 header, 61 identity-only and 5 exposed full-row requests. |
| Remote failures/retries | Zero failed HTTP invocations; no retries. All 80 returned validated HTTP 206 responses. |
| Requested research operations | Eight, including official documentation and repository reads. |
| Downloaded bodies | 51,393 bytes: 40,320 header, 488 identity and 10,585 exposed-record bytes. |
| Direct-request elapsed sum | Approximately 23.82 seconds. |
| Immutable start to last direct response | 258.27 seconds; the last direct response was 2026-12-26 18:49:22 UTC. |
| Fresh objects/test outcomes acquired | Zero; the five full-record objects were already pilot-exposed. |

The next command would have created and executed a source-metadata verification script. **Automatic approval review could not complete because its usage limit was reached; the action was not executed.** This was a review infrastructure failure, not a finding that the request was unsafe or a remote-service error. No source request reservation, source metadata response, source-index report or script file was created by that command. The [review-failure record](../research/evidence/phase03_supplement04/approval_failure.json) preserves the distinction.

When the user's continuation was processed, the immutable deadline of **2026-12-26 19:30:04 UTC** had elapsed. Network work was closed without retrying or resetting the start. Offline validation and handoff continued. Closure time therefore includes the interruption and exceeds 45 minutes; successful direct requests all occurred within the original cap. The approval failure is not counted as an HTTP invocation or evidence of an empty source partition.

## Gate status and remaining dependency

The photometry subtask has real evidence: live schema, exact joins to exposed pilot identities and a reproducible bounded lookup. Source navigation has only a documented implementation-level basis: pinned DESI v1 code sorts by SURVEY, PROGRAM, HEALPIX and TARGETID. That differs from newer code; it must still be checked against live source metadata. The [remaining source-subset protocol](../research/phase03_source_subset_protocol.md) records concrete verification steps and the distinction between physical HEALPIX order and the frozen coarse-cell TARGETID sampling order.

No complete new source frame, source-plus-supplement acquisition adapter, 100,000-row resource profile, actual role/group/selection counts, real learned thresholds or final-test manifest exists. Those outputs remain unavailable, not zero-valued substitutes. Single-object lookup does not establish that full acquisition meets the original response/time budgets. Global duplicate/unmatched audits and all scientific quality rules still apply to a future real frame. **The Phase 03 spatial/selection acceptance gate remains blocked; Phase 04 is untouched.**

## Preservation, checks and reproducibility

All **862 inventoried pre-existing raw/processed and historical artifact files** are byte-identical, including previous starts, outcomes, failures and processed exposures. Every pilot exclusion is preserved: the 10,000 exposed rows, all 37 reserved NSIDE8 cells, exact target/imaging/brick keys and earlier probes. The [exposure-access record](../research/evidence/phase03_supplement04/exposure_access.json) distinguishes identity-only navigation from scientific measurements. No new object's photometry or label was opened, and no eligibility rule changed.

The [checks](../research/evidence/phase03_supplement04/checks.json) record the current offline suite, lint/format and original real pilot reproduction. The [validation](../research/evidence/phase03_supplement04/validation.json) and [preservation](../research/evidence/phase03_supplement04/preservation_after.json) provide measured assertions. Production source, dependency lock, master and scientific configurations remain unchanged; no package build or dependency synchronization is claimed as newly run. Existing synthetic split tests are engineering checks, not a real final-test freeze.

New local outputs comprise the campaign/refinement configs, immutable start and request reservations/results, refinement and outcome bundles, actual schema and five-object audit, source-operation and approval-failure records, offline validation recipe and current-context documentation. Reader/probe scripts and headers remain ignored artifacts. See [changed files](../research/evidence/phase03_supplement04/changed_files.json) and [resources](../research/evidence/phase03_supplement04/resources_final.json). No model, scientific hypothesis result, commit, external message, publication or deployment was produced.

Read-only offline reproduction from the project directory:

~~~bash
REDSHIFTLAB_OFFLINE=1 .venv/bin/python research/evidence/phase03_supplement04/validation_recipe.py.txt
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle data/processed/phase02-physics-v2
REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib XDG_CACHE_HOME=.cache .venv/bin/python -m pytest -q
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests
~~~

The network scripts belong to this closed campaign; rerunning them cannot establish a new budget. Future source-path work needs a separately documented bounded continuation after the execution-review issue is resolved. **Stopped at the Phase 03 acceptance gate.**
