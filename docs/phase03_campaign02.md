# Phase 03 campaign 02 handoff

**Stopped at the Phase 03 acceptance gate; the real-data gate remains blocked.** This explicitly authorized continuation exhausted its eight bounded access diagnostics without a validated response. No fresh frame was started, so real spatial/selection manifests, counts and final-test identities remain unavailable. Phase 04 has not started. The [master](../RedshiftLab_Master_Project_Plan.md), [approved protocol](../research/protocol.md) and [original Phase 03 handoff](phase03.md) are preserved.

## Authorization and prospective bounds

The user authorized a documented bounded campaign to resolve fresh access and complete the existing spatial/selection benchmark while preserving all pilot exclusions and failure history. The [campaign config](../configs/phase03_campaign02.json) and [decision log](../research/decisions.md) were recorded before the first HTTP diagnostic. This is a separate authorized campaign referencing the exhausted original outcome, not a reset of that campaign.

Access was gated on verified spectroscopy and matched-photometry responses using only an already-exposed pilot identity. The diagnostic budget was eight HTTP attempts, 20 seconds per request, five-second connection timeout, 64 KiB response body cap, no automatic retry or redirect, one request at a time, and 300 seconds from an immutable start. Experimental query-manager POST requests tested transport only; a timeout does not establish POST support. Standard TAP GET/POST were also checked.

Had access succeeded, the [prospective frame plan](../configs/phase03_acquisition_campaign02.json) retained the original 196 candidate cells/order, bright/dark strata, exact exclusions, 1,000-row source-before-join caps and 100,000-row total. Its separate bulk limits were 20 failed invocations, three consecutive transport failures, one hour, 128 MiB logical responses and 1 MiB per response. These bulk limits were **not exercised**: no fresh-frame start exists. The consecutive-failure bound is a campaign rule, not a newly implemented CLI capability. No bulk execution is warranted by the plan's successful offline dry-run.

## Actual acquisition evidence

All eight one-row diagnostics timed out with curl exit code 28, no HTTP response status and zero response-body bytes. Requests covered query-manager spectroscopy/photometry GET with and without the documented public anonymous header, query-manager form POST, and TAP GET/POST. No private credentials were accessed. No astronomical row was recovered, including from these already-exposed IDs. These observations establish a session-specific access blocker; source occupancy, service-wide availability, authentication requirements and POST support remain unknown.

The elapsed span from immutable access start to the last diagnostic was **207.21 seconds**, within 300 seconds; summed request time was approximately 160.19 seconds. The access-attempt cap was exhausted, so further catalog requests were stopped. Bulk acquisition and split execution never began. See [acquisition evidence](../research/evidence/phase03_campaign02/acquisition.json), the immutable outcome at data/raw/phase03-campaign02-outcome and its eight hash-linked diagnostic bundles. Query text, request parameters, curl status/error, response bytes and received headers are preserved; the timeouts received no headers/body.

Two local setup failures occurred before any HTTP request: choosing the first pilot batch encountered an empty response, and the diagnostic script initially addressed a flat manifest as nested metadata. Both were corrected before diagnostic 00. The original access-start timestamp was retained, no raw bundle was overwritten and no budget was reset. The immutable outcome preserves these operator notes and the final diagnostic script. No synthetic or pilot row was substituted for fresh data.

## Preservation and verification

The [before inventory](../research/evidence/phase03_campaign02/preservation_before.json) and [after check](../research/evidence/phase03_campaign02/preservation_after.json) verify **641 pre-existing raw/processed and historical log files byte-for-byte**. This includes all original pilot snapshots/exposure artifacts, the exhausted Phase 03 start, all 40 unsuccessful invocations, three previous health diagnostics and the old failure-only outcome. Their manifests and old budgets remain intact. The old failure outcome SHA256 remains a909a819bac88dd9be9755fffe96691f0fe27ffdef81a2825d7a51cd5c72bb76.

All 10,000 pilot rows remain development-exposed. All 37 reserved NSIDE8 cells, exact target/imaging/brick keys and earlier-probe exclusions remain protected. The new prospective frame plan changes only run ID and failed-invocation budget; every other sampling/quality/exposure field matches the original plan. No fresh/test outcome was inspected, no test threshold was fitted and no data was reassigned.

The [offline check record](../research/evidence/phase03_campaign02/checks.json) reports **104 tests passed in 17.11 seconds**, lint and formatting passed, locked offline environment synchronization passed, and wheel/sdist construction passed. The original real Phase 02 physics snapshot still reproduces: 10,000 source rows and 5,327 BGS/LRG reference objects. No production source or test file changed in this continuation. Existing synthetic split/replay/blinding tests remain engineering checks, not an astronomical benchmark result.

The master equals the supplied Downloads original byte-for-byte and retains SHA256 e210ebc023637359504fa2de8342072ea3583e9867154350319799d89ac8ef88. The dependency lock and source-tree hashes are unchanged. No new dependency, paid resource, model, calibration or cosmology computation was used.

## Gate assessment

| Master Phase 03 criterion | Actual evidence | Gate status |
|---|---|---|
| Spatial partitions and group/object disjointness | Existing implemented checks pass on synthetic fixtures; all real pilot exclusions remain intact. | Real fresh identity/group allocation unavailable. |
| Actual sample/cohort counts and final-test freeze | No completed fresh input exists. | Unavailable; no empty/fake final-test manifest created. |
| Selection variants, controls and overlap | Existing analytic/seed/control tests pass; prospective defaults unchanged. | Real thresholds, selected IDs and overlap summaries unavailable. |
| Seed/hash reproduction | Original real pilot reproduces; source/lock/master and 641 historical files preserved. | Real fresh split/selection replay still pending. |
| Resource feasibility | Access diagnostics fit their frozen bounds; offline checks pass. | Real fresh end-to-end acquisition/split RSS/time unmeasured. |

Actual role counts, learned real-data thresholds, selection counts and final-test manifest are null/unavailable in the evidence, not asserted zeros. The implemented whole-group policy, train-only threshold fitting, independent seeds/controls and closed test/adaptation interfaces are described in the [Phase 03 protocol](../research/phase03_protocol.md). The BGS/LRG quality restriction, missing ELG-only [O II]/OBJTYPE inputs, convenience acquisition, unknown inclusion probabilities and lack of guaranteed block independence remain unchanged scientific limitations.

## Local outputs and reproducible checks

New persistent configuration/evidence: the two campaign configs, before/after inventories, acquisition outcome, offline check record, resource report, documentation check and changed-file inventory under research/evidence/phase03_campaign02. New immutable raw bundles: one access start, eight diagnostics and one campaign outcome. Diagnostic/check/sealing scripts, logs, a frame-plan dry-run and offline builds are retained under artifacts/phase03_campaign02. Current-context documentation was updated; historical handoffs were retained. The [changed-file inventory](../research/evidence/phase03_campaign02/changed_files.json) distinguishes these from unmodified production code.

Read-only commands from the project directory:

~~~bash
REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib XDG_CACHE_HOME=.cache .venv/bin/python -m pytest -q
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle data/processed/phase02-physics-v2
.venv/bin/python -c "from pathlib import Path; from redshiftlab.provenance import verify_bundle; print(verify_bundle(Path('data/raw/phase03-campaign02-outcome'))['status'])"
~~~

The exhausted access diagnostic script and sealing script refuse existing run IDs; do not re-execute them as if this campaign had a fresh budget. The [resource report](../research/evidence/phase03_campaign02/resources_final.json) records logical storage and free disk; its small verification-process RSS is not a real-core benchmark. No global catalog or unverified alternate dataset was downloaded. No external message, commit, publication or deployment was made.

## Stop and unresolved dependency

The acceptance gate cannot close until a schema/provenance-verified, outcome-uninspected DR1/DR9 frame outside every preserved pilot exclusion is actually available. A future documented bounded continuation or a verified equivalent bounded official/manual subset must preserve both exhausted campaigns and audit exposure before constructing the real manifests. Reusing pilot data, relaxing quality or inspecting test outcomes cannot repair this dependency. **Stopped at the blocked Phase 03 gate; no Phase 04 work is authorized by this handoff.**
