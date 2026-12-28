# Phase 03 supplement and source-path verification

**The supplement's live schema, five-object photometry joins and bounded lookup now pass, together with a live source-metadata index check. Phase 03 remains pending at its real spatial/selection acceptance gate.** No fresh science frame or final-test manifest was created. No Phase 04 work began.

This is the current handoff. It preserves the [original supplement campaign](phase03_supplement04.md), its expired deadline, approval-review failure and all earlier history. The user's subsequent “continue” was used for a separately documented source-only follow-up through the same approval path, without changing the remaining cumulative request, byte, identity or full-row caps.

## Verified scope

The original campaign inspected the official Iron v1.1 photometry supplement in NSIDE4 shard 100: **183 columns**, with all **32 mapped photometry fields** present. Exact TARGETID, LS_ID and release/brick/object identities match five prospectively frozen, already-exposed pilot objects. All **160 field comparisons** pass, including independent Astropy decoding and a stricter coordinate check. This is one RELEASE 9010 shard/probe, not global completeness or other-system validation. See the [schema contract](../research/evidence/phase03_supplement04/schema_contract.json), [join audit](../research/evidence/phase03_supplement04/join_probe.json) and [original verification evidence](../research/evidence/phase03_supplement04/validation.json).

Supplement lookup used exact eight-byte identities, code-supported ordering, sparse live checks and adjacent identity checks before full-record reads. No arbitrary first/nearest match was selected. Compared fields lack live TUNIT cards; units follow the [official DR9 Tractor definition](https://www.legacysurvey.org/dr9/catalogs/). No missing photometry was reconstructed.

The source-only follow-up verified two live header blocks and the ETag/size binding to the previously inspected complete DR1/iron/v1 source schema. It then read **87 distinct 25-byte metadata tuples** containing only TARGETID, SURVEY, PROGRAM and HEALPIX. All five frozen pilot source keys resolve exactly, with neighboring-key checks. Both boundaries of an already-exposed Main/bright NSIDE8=401 partition verify. Its physical interval contains **13,542 raw records according to metadata boundaries**, not a quality-selected reference count. No source redshift, SPECTYPE, primary flag value, quality outcome or photometry was read in this follow-up.

The candidate index uses the documented v1 order SURVEY, PROGRAM, HEALPIX, TARGETID from [desispec 0.60.2](https://github.com/desihub/desispec/blob/0.60.2/py/desispec/zcatalog.py), consulted Git blob eff632db0da4fe5d3bc4b80a8ecf9f0bde149c36. The live checks and exact lookup replay support this bounded probe; they do not exhaustively prove global ordering/cardinality or identify the exact producer commit. See [source header binding](../research/evidence/phase03_supplement04_resume/source_header_binding.json), [live source-path results](../research/evidence/phase03_supplement04_resume/source_path.json) and [offline replay](../research/evidence/phase03_supplement04_resume/validation.json).

## Separate bounded continuation and retained failures

The [follow-up plan](../configs/phase03_supplement04_resume.json) froze a new **20-minute** window and at most **96 additional HTTP attempts**, while retaining the original cumulative caps: 256 attempts, 160 navigation requests, 2,048 metadata/identity values, 16 MiB response bodies, five full exposed records, 12 unsuccessful invocations and three consecutive failures per route. No additional full row or fresh science object was permitted. The old 45-minute clock and sealed outcome were not rewritten.

Normal automatic approval review became available again and executed the source-only check. The first local assertion revealed trailing NUL padding in FITS strings. Its failed report, original script and diagnosis were preserved before explicitly decoding trailing NUL/space padding. An accidental retry under default sandbox permissions then failed DNS (curl 6, HTTP 000, zero bytes). That invocation and execution-mode deviation were retained and counted; subsequent network execution used require_escalated and succeeded. These were local decoding/execution failures, not evidence of source emptiness or a general service outage.

The original approval-review failure remains preserved, even though the later approved execution succeeded. Local failures are immutable bundles phase03-supp04b-local-failure01 and phase03-supp04b-local-failure02; their hashes are linked by the follow-up outcome. No failed report or prior raw response was overwritten to hide the correction.

| Accounting | Original supplement campaign | Source-only follow-up | Cumulative |
|---|---:|---:|---:|
| HTTP invocations | 80 | 90 | 170 / 256 |
| Successful invocations | 80 | 89 | 169 |
| Failed invocations | 0 | 1, local DNS/no body | 1 / 12 |
| Header reads | 14 | 2 | 16 |
| Navigation requests, including failure | 61 | 88 | 149 / 160 |
| Full exposed records | 5 | 0 | 5 / 5 |
| Direct catalog-response body bytes | 51,393 | 7,935 | 59,328 / 16 MiB |
| Fresh science rows / test outcomes | 0 | 0 | 0 |

There were eight documentation/repository operations in the original campaign and none added in the follow-up. Cumulative navigation values budgeted, including the failed request, are 413 / 2,048. The follow-up sealed in **332.74 seconds**, within its 1,200-second window. It stopped after successful verification rather than spending the remaining caps. The [outcome](../research/evidence/phase03_supplement04_resume/acquisition.json) links the sealed parent, start, every request/reservation and retained local failure.

## Preservation, checks and reproducibility

The original campaign preserved all **862** inventoried historical files. The source-only continuation preserved all **1,619** files inventoried at its start, including the original supplement campaign and its outcome. Both are verified byte-for-byte; see [original preservation](../research/evidence/phase03_supplement04/preservation_after.json) and [follow-up preservation](../research/evidence/phase03_supplement04_resume/preservation_after.json). All pilot target/imaging/brick keys, 37 reserved NSIDE8 cells and earlier-probe exclusions remain unchanged. Metadata-only navigation did not open new scientific measurements or change eligibility.

The most recent full offline suite passed **104 tests in 17.30 seconds**, with lint/format and original 10,000-row/5,327-reference pilot reproduction passing. Production source, tests, master and dependency lock did not change afterwards. The new metadata decoder and source lookup are additionally checked through independent NumPy decoding, exact cached binary-search branch replay, boundary/neighbor checks, complete request-manifest validation and cumulative-budget assertions. See [suite evidence](../research/evidence/phase03_supplement04/checks.json) and [source replay](../research/evidence/phase03_supplement04_resume/validation.json). No new dependency or package build was needed or claimed.

Read-only commands from the project directory:

~~~bash
REDSHIFTLAB_OFFLINE=1 .venv/bin/python research/evidence/phase03_supplement04/validation_recipe.py.txt
REDSHIFTLAB_OFFLINE=1 .venv/bin/python research/evidence/phase03_supplement04_resume/validation_recipe.py.txt
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle data/processed/phase02-physics-v2
~~~

Campaign-specific readers, probe scripts, logs and raw records remain local ignored artifacts. They are not a production acquisition adapter. Source/result manifests preserve the actual script versions and both local failures. The [changed-file inventory](../research/evidence/phase03_supplement04_resume/changed_files.json) and [resource report](../research/evidence/phase03_supplement04_resume/resources_final.json) distinguish the two stages and metadata-only resources from unmeasured fresh-core resources. No paid service, private credential, account creation, spectrum, full catalog, model, calibration/cosmology experiment, commit, external message, publication or deployment was used.

## Phase 03 gate and stop

The access-verification dependency now has real evidence: full photometry schema, exact five-object joins/lookup, source identity lookup and exposed-partition boundary lookup. The remaining work is a **bounded, profiled source-plus-supplement acquisition adapter and a fresh unexposed frame**, followed by actual spatial/selection manifests and replay. The [source-subset protocol](../research/phase03_source_subset_protocol.md) remains the design reference; its source-metadata lookup checks are now supported for this probe, while bulk extraction/integration is still unverified.

The physical source order is HEALPIX before TARGETID. It cannot replace the frozen coarse-cell ascending-TARGETID source sample: future extraction must apply Main/GALAXY/primary source predicates, order across the entire coarse cell, then take its source cap before LEFT JOIN and later fixed QA. Retain unmatched/duplicate audits and every pilot exclusion. Global completeness/ordering, secondary cases, other shards, source filtering, batch scheduling and 100,000-row runtime/bytes/RSS cannot be inferred from this tiny verification.

No real role/group counts, selection IDs, training thresholds, empirical overlap summary or final-test manifest exists. These remain unavailable, not synthetic/empty substitutes. Scientific BGS/LRG, missing ELG-only quality, unknown inclusion-probability and spatial-independence limits remain. **Stopped at the Phase 03 acceptance gate, which is not declared passed. Phase 04 has not started.**
