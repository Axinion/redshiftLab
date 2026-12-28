# Phase 03: alternative official access routes

**The bounded investigation is complete; Phase 03 remains blocked at its real-data acceptance gate.** Alternative file transport now works: anonymous metadata requests to the officially linked AWS and European DR1 mirrors returned valid FITS header ranges. The complete AWS redshift-catalog schema was inspected without reading a table row. It cannot alone supply the project's full matched DR9 contract. An official photometry supplement was identified, but its live schema, joins and bounded subset access remain unverified. No fresh frame, real split/selection manifests or Phase 04 work was started.

The [master](../RedshiftLab_Master_Project_Plan.md), approved scientific rules and both exhausted acquisition campaigns remain unchanged. This handoff supersedes their current access status without rewriting their historical observations: the earlier Data Lab failures remain valid, while the mirrors are now verified for metadata access.

## Authorization and bounds

The user authorized investigation of alternative official routes, preserving exclusions/failure history and verifying schema/provenance before acquisition. The [prospective plan](../configs/phase03_routes03.json) was frozen before network research: 30 minutes; 16 direct HTTP attempts with 20-second timeout and no retry; 32 requested research operations; one worker; 2 MiB per metadata response and 16 MiB total. The GitHub documentation read was conservatively counted against the research-operation budget.

Conditional catalog probes were limited to five already-exposed pilot identities per route, 20 overall, after metadata verification. None was attempted because the combined contract was not verified. Fresh-row acquisition was outside this investigation's frozen scope. No full catalog, spectrum, new dependency, private credential, paid service or account creation was used. Both request-count caps were reached; no cap was reset or extended.

## Verified progress

The [DESI access guide](https://data.desi.lbl.gov/doc/access/) establishes the official mirror links. Local immutable request bundles record exact URLs, ranges, UTC, headers, status, errors and hashes. The [actual schema audit](../research/evidence/phase03_routes03/aws_header_schema.json) is based on the remote file, rather than assuming that a current documentation example describes its contents.

| Route | Actual evidence | Readiness for this benchmark |
|---|---|---|
| AWS DR1 mirror | HEAD returned HTTP 200; thirteen aligned 2,880-byte ranges returned HTTP 206. Complete PRIMARY and ZCATALOG headers verified. | Working metadata transport; full input contract incomplete. |
| European DR1 mirror | HEAD 200 and one 2,880-byte range 206; primary header equals the AWS primary header. | Working metadata transport; whole-file equality and full mirrored schema not established. |
| DR1 redshift catalog plus official DR9 photometry VAC | Supplement identified in the [official release documentation](https://data.desi.lbl.gov/doc/releases/dr1/vac/lsdr9-photometry/). | Strongest documented follow-up; live supplement/schema/join/subsetting verification pending. |
| DR9 per-brick Tractor files | [Official schema](https://www.legacysurvey.org/dr9/catalogs/) documents measured photometry and imaging identities. | Candidate supplement; live files and exact target matches not tested. |
| CosmoHub | Officially linked subset platform; [FAQ](https://cosmohub.pic.es/faqs) requires email validation for public catalogs. | No account used; exact DESI parent/DR9 schema not verified. Clustering products cannot silently replace this parent. |
| NERSC database | [Official instructions](https://data.desi.lbl.gov/doc/access/database/) require NERSC-internal access. | No available authenticated NERSC session was used or assumed. |
| Globus, subset helper, SPARCL | Transfer/spectra routes considered through official documentation. | Not executed; they do not establish the required bounded tabular join. |
| FastPhot | Officially documented derived fit product. | Not adopted as measured predictor photometry. |

The actual AWS object is DR1/iron/zcatalog/v1/zall-pix-iron.fits, with advertised size **22,371,272,640 bytes**. Only **37,440 header bytes** were read, stopping at the padded END of the first table header; no table data followed. Its 136 declared columns include primary flags, exact target/imaging component IDs and spectroscopy quality fields. The row count stored in its header is metadata, not rows acquired or scientifically validated. Per-range ETags and object lengths agree. A multipart ETag and the FITS CHECKSUM/DATASUM cards were recorded, never represented as a verified whole-file checksum.

Sixteen current extraction columns are absent: LS_ID, matched imaging RA/Dec, five Milky Way transmissions, three optical observation counts, three optical PSF depths and two WISE masks. Target coordinates and EBV are present but were not substituted for missing imaging positions or transmissions. Some fields are optional in the early probe schema yet required by the frozen downstream QA/extraction behavior. Column-name presence also does not by itself establish the semantics of a separate photometry join.

The European range reports the same total object length and identical first block, which is a **primary-header comparison only**. Its HEAD response misleadingly reports an empty HTML body; the range response reports FITS and the real total size. Future readers must validate Content-Range and payload, not infer file contents from HEAD alone.

## Supplement and unresolved access requirements

The official Iron v1.1 observed-target photometry VAC documents full Tractor quantities plus TARGETID and LS_ID, with NESTED NSIDE4 files. Secondary matching and unmatched targets need an explicit join audit; targeting and photometry products must remain distinct. The fetched [maintainer documentation](https://github.com/moustakas/desi-photometry/blob/main/README.md) is identified by Git blob SHA 903d6dcf3eaa0eea300ebc666cd74549291ee82e. This pins the consulted document identity, not an inspected data-file version or a repository commit. No supplement file header or row was acquired.

Its stated pixel area is inconsistent with its NSIDE: the standard HEALPix formula gives 192 pixels and approximately 214.86 square degrees per NSIDE4 pixel. Actual grouping must be checked from files/positions before use; no exposure cell was changed based on that statement. The final two directory/listing requests were inaccessible through the web tool, which is not a verified server HTTP failure or proof that the supplement is unavailable. See [route findings](../research/evidence/phase03_routes03/route_findings.json).

To make the combined route acquisition-ready, the remaining concrete checks are:

1. Inspect pinned supplement file headers and units, then verify exact matches on a tiny set of already-exposed pilot IDs. Retain unmatched and duplicate accounting; do not choose arbitrary nearest or first rows.
2. Establish a bounded selector/index or official subset service that can recover the frozen sky/program/ascending-TARGETID source sample without a global download or unbounded scan. HTTP range support alone is not such an index.
3. Verify primary-record semantics and equivalence to the existing DR1/DR9 source contract. Preserve source-before-join limits, bad-quality raw records, exact pilot exclusions and the unchanged scientific QA.
4. Only after those checks, prepare a separately documented bounded acquisition execution. Actual fresh role/group counts, selection thresholds and final-test hashes cannot be inferred from headers or documentation.

## Preservation, checks and resources

All **726 inventoried pre-existing raw/processed and historical artifact files** remain byte-identical, including both exhausted campaigns, their starts/outcomes/logs, both pilot snapshots and exposure keys. The 10,000 pilot rows and all 37 reserved NSIDE8 cells remain excluded from fresh eligibility, together with exact target/imaging/brick and earlier-probe exclusions. The master equals the supplied original; source-tree, dependency-lock and scientific sampling/split configurations are unchanged. See [preservation](../research/evidence/phase03_routes03/preservation_after.json).

**104 offline tests passed in 16.96 seconds**; lint and formatting passed. The original real pilot reproduces offline with 10,000 source rows and 5,327 BGS/LRG reference objects. The new offline metadata audit reconstructs headers/ranges/types/units/missing columns, checks mirror-primary equality, validates every request manifest and parent link, and verifies preservation without opening a catalog table. See [checks](../research/evidence/phase03_routes03/checks.json) and [validation](../research/evidence/phase03_routes03/validation.json). Existing synthetic split/selection tests remain engineering evidence only. No production source or test file changed; package/dependency builds were not repeated or represented as new results.

All 16 direct attempts are retained: 14 range responses and two HEAD requests. The initial AWS HEAD also produced curl exit 63 because a client size check examined the advertised full-object length; its HTTP 200 headers were retained and no file body was downloaded. Its original report labels 455 bytes of captured HEAD output as response-body bytes. The outcome explicitly normalizes that to header output, preserving the original record. Later HEAD handling records the distinction correctly. Actual downloaded FITS metadata total **40,320 bytes**, with zero catalog rows requested. The [resource record](../research/evidence/phase03_routes03/resources_final.json) distinguishes metadata-validation RSS from unmeasured fresh-core resources.

New outputs are the investigation config, one immutable start, sixteen immutable HTTP bundles, a hash-linked outcome, actual header schema, route/source findings, operation ledger, preservation/check/resource evidence, and offline validation recipe. Request scripts, logs and assembled headers remain local ignored artifacts. The [changed-file inventory](../research/evidence/phase03_routes03/changed_files.json) records these and current-context documentation updates. No model, scientific hypothesis result, commit, external message, publication or deployment was produced.

Read-only reproduction from the project directory:

~~~bash
REDSHIFTLAB_OFFLINE=1 .venv/bin/python research/evidence/phase03_routes03/validation_recipe.py.txt
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle data/processed/phase02-physics-v2
REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib XDG_CACHE_HOME=.cache .venv/bin/python -m pytest -q
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests
~~~

Do not rerun the exhausted network scripts as a new budget. The [operation ledger](../research/evidence/phase03_routes03/web_operations.json) records requested research operations, not the browsing service's internal HTTP count. The raw outcome preserves both prior outcome hashes and all sixteen request-manifest hashes.

## Acceptance gate and stop

The investigation verified official alternate metadata access and a concrete supplement candidate. **It did not verify a complete bounded acquisition route.** Real group/object disjointness, role/cohort counts, train-only real selection thresholds, seed/hash replay and the final-test manifest therefore remain unavailable. No empty manifest or pilot/synthetic stand-in was created. Existing BGS/LRG, missing ELG-only quality, selection-probability and spatial-independence limitations remain. **Stopped at the blocked Phase 03 acceptance gate; Phase 04 has not started.**
