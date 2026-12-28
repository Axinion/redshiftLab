# Phase03 official fresh-frame acquisition and benchmark

**Phase03 core construction and acceptance checks pass:100000 fresh source rows yielded59951 eligible reference objects with frozen disjoint roles and reproducible selections. Stopped at the Phase03 acceptance gate for researcher review.** The user authorized Phase03 only. Final-test labels remain closed; no Phase04 model work is authorized. This handoff supersedes the access-only status in the [previous handoff](phase03_supplement04_resume.md), without rewriting its evidence or failures.

## Source and scientific contract

The adapter reads bounded ranges from the [official DESI DR1/iron/v1 source](https://desidata.s3.amazonaws.com/dr1/spectro/redux/iron/zcatalog/v1/zall-pix-iron.fits) and the [official Ironv1.1 DR9 observed-targets photometry supplement](https://data.desi.lbl.gov/doc/releases/dr1/vac/lsdr9-photometry/). The source object has136 columns,787-byte records and28425963 rows. Its pinned ETag is `"08cecdca45dae8744fcbc76639be7d38-427"`; total size22371272640 bytes. Source header SHA256 is `fd189b9c93e5e92e7cb9cfff64c73230600cb46f3be4cd290025b14077aba0b0`. Every request is reserved before HTTP and binds exact Content-Range, length and object identity; redirects are not followed.

The verified v1 physical order is SURVEY/PROGRAM/HEALPIX/TARGETID, supported by the pinned [desispec0.60.2 writer](https://github.com/desihub/desispec/blob/0.60.2/py/desispec/zcatalog.py) and live checks. This does not replace the scientific source rank. Each complete bounded coarse-cell/program interval is streamed, Main/GALAXY/ZCAT_PRIMARY/OBJTYPE=TGT predicates applied, and exact integer TARGETIDs sorted across that interval before its1000-row source cap and LEFT JOIN. The original196 candidate cells, shuffle seed20261225, bright/dark order and100000 total remain fixed. Empty strata are retained, never replaced. Supplement shards use NESTED NSIDE4, exact TARGETID lookup, complete visited-page ordering checks and edge uniqueness checks. No arbitrary first/nearest match or missing catalog field is substituted.

The official source supplies the master's OBJTYPE predicate, absent in the old DataLab proxy. The first proxy attempt produced no valid canonical batch: its lowest1000 IDs were negative SKY/blank objects. The identity/membership diagnosis and original reader/plan/ranges/failure remain immutable. The TGT correction was documented **before the first canonical batch and before any role allocation**; it is a source-contract correction, not an outcome-driven replacement sample. Negative measurement fluxes remain valid signed features; this is distinct from rejecting invalid object identities.

All pilot target/imaging/release-brick-object identities, earlier probes and37 reserved NSIDE8 cells remain excluded from every fresh role. Quality/masks/support stay at the approved Phase02 BGS/LRG reference, including0.001<z<=1.5; ELG-only [OII] quality remains unavailable. Photometric units follow the [official DR9 definition](https://www.legacysurvey.org/dr9/catalogs/) where TUNIT cards are absent. TYPE/OBJID aliases and RELEASE-derived PHOTSYS remain explicit. No photometric homogenization or new feature is introduced.

## Implementation and fixed benchmark design

- [fits_io.py](../src/redshiftlab/data/fits_io.py): bounded scalar FITS decoding, exact IDs, immutable request/result archives, conditional HTTPS ranges, gzip, cumulative budgets, cached offline replay and failure evidence.
- [fits_frame.py](../src/redshiftlab/data/fits_frame.py): pinned source boundaries, complete-partition ranking, live supplement headers/joins, immutable canonical batches, inherited prefixes and native-byte replay.
- [frame.py](../src/redshiftlab/data/frame.py), [CLI](../src/redshiftlab/cli.py) and [benchmark bundle](../src/redshiftlab/splits/bundle.py): native-frame dispatch, `official-fetch`, and hash-only raw lineage verification during closed-label benchmark reproduction.
- [native integration tests](../tests/integration/test_official_fits.py): source-vs-physical ordering, negative SKY exclusion before cap, exact IDs above2^53, unmatched LEFT JOIN nulls, duplicate page edges, HTTP/range/ETag failures, gzip, original deadlines and mixed inherited/new batch replay.

The [unchanged scientific split config](../configs/phase03_split.json) assigns whole NESTED NSIDE8 groups at55/15/10/15/5 target shares using only identity-clean pre-quality counts. Redshift/quality eligibility runs only after that map is fixed. No outcome-driven reseeding or repartition is permitted. The minimum construction criterion is two eligible groups per role, not a claim of statistical independence or sufficient scientific power.

Train-only corrected-r median/IQR/q75 define moderate/severe/support-gap selections. Seeds17/43/101 use separate role/condition/biased-control RNG streams. All18 train/calibration variants preserve every parent ID and probability; each biased sample has a uniform control of the same realized size. Validation/test/adaptation IDs stay fixed. Overlap uses source and dedicated adaptation covariates only. South-source to North-target is the frozen secondary direction; actual row/block availability must be reported without flipping it.

Covariates contain only the approved15 measurements plus an alignment ID. Spectroscopy/target bits are private diagnostics. Calibration/test/adaptation labels and default test covariates remain closed. Automated fixed QA, archival copying and hash/identity verification are allowed; no human-facing test redshift EDA, prediction, residual or outcome metric is produced. Access guards enforce workflow, not adversarial filesystem isolation. Pilot preprocessing remains engineering-only; no model, calibrator, learned feature preprocessor or density ratio is fitted here.

## Bounded campaigns and retained failures

| Stage | Actual state |
|---|---|
| FITS v1 | Local positive-identity validation stopped before any canonical batch. Original plan,122 physical range records and raw source/photometry bytes retained. |
| Science-target v2 | TGT correction;4000 source rows sealed in10 batches. Operator checkpoint preserves674 cumulative attempts,225604390 recorded body bytes and one interrupted HTTP invocation. |
| Consolidated checkpoint | `phase03-fits-frame-v2-checkpoint` verifies all inherited physical ranges and the4000-row canonical prefix; old halt is untouched. |
| Compressed v3 | Completed100000 source rows in132 logical batches (103 nonempty,29 empty), preserving the4000-row prefix and all earlier history. Same science/cells/order/caps/quality/exclusions/seeds and original deadline. |
| Decoder preflight | First wrapper expected three supplement shards in a checkpoint containing two; its failed coverage assertion and recipes/log are preserved. Corrected independent Astropy checks pass for1024 source rows/15 fields and two256-row supplement ranges/32 fields each. |

The first valid1000-row profile measured77162146 cumulative physical bytes and130809856-byte peak RSS. Uncompressed archives and repeated TLS connections would waste the working budget. Before more acquisition, the [resource amendment](../research/decisions.md) froze lossless gzip and stdlib persistent HTTPS with **24000 cumulative HTTP attempts,8GiB recorded/unknown response allowance,3GiB archived response bodies,5GB total working budget,4GB process RSS,1MiB per response,20s per invocation,20 failures/3 consecutive,one worker**. The original02:33:09–04:33:09UTC window on2026-12-28 is retained across all starts; no deadline resets. The interrupted curl body/header are separately retained; unknown transfer is conservatively charged1MiB rather than declared zero.

There is no hidden retry inside one HTTP invocation. Recovery can revisit the same unfinished logical batch using cached successes; each new request is separately reserved and counted. Identity/schema contract contradictions halt rather than change strata; row-quality failures remain in raw data for the later fixed QA. A denied default-sandbox process-inventory command performed no HTTP; normal reviewed execution subsequently signaled only the task-owned acquisition driver. All earlier exhausted query/access/source-verification campaigns and approval/decode/DNS failures remain linked and untouched.

Physical FITS ranges include automatically processed out-of-sample records. The100000 cap refers to selected source rows before joins/QA, not to every physical record transferred. Used-range checks do not prove global catalog completeness or uniqueness. No full global catalog is downloaded; final coverage accounting must verify the actual accessed fractions.

## Acceptance evidence

| Requirement | Current evidence |
|---|---|
| Complete real fresh frame |100000 source rows; complete index, native byte/rank/join replay and independent Astropy checks pass. |
| Object/imaging/brick/group disjointness and pilot exclusions | Verified across all eligible roles; zero pilot overlap, all37 excluded cells retained;186 ambiguous raw rows quarantined. |
| Real role/block counts and fixed final-test manifests |59951 reference objects across53 occupied reference groups; all roles have at least two blocks. Test9374 objects/eight blocks remains closed. |
| Train-only thresholds, all18 mechanisms/controls and seed/hash replay | Passed for seeds17/43/101: exact IDs, probabilities, controls, support gaps, training state and fixed reference hashes reproduce. |
| Closed test/calibration/adaptation labels | Private verification reads target_id only; default prohibited label/test-covariate loaders reject access; private label files have mode0600. |
| Offline suite, lint, formatting |112 tests pass in19.52s; lint/format pass. |
| Pilot preservation/reproduction | Original10000-row/5327-reference snapshot reproduces; all2461 historical files are byte-identical and the master equals the supplied original. |
| Locked offline sync/build | Pre-resume checks pass; final package inventory/hashes and build logs are recorded separately in [checks_final.json](../research/evidence/phase03_fits05/checks_final.json). |

The [acceptance recipe](../research/evidence/phase03_fits05/validate.py) performs native-byte replay, independent Astropy comparisons, metadata-only split/selection checks, closed-loader checks, exact historical preservation and resource/coverage accounting. It exports no outcome values. The [bounded offline completion driver](../research/evidence/phase03_fits05/complete.py) waits for the completed index, then constructs and validates only Phase03 products. It refuses a halted/partial frame and never executes a later-phase command.

## Reproduction and gate boundary

The completed inputs support these offline reproduction commands:

```bash
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle data/raw/phase03-fits-frame-v3
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle data/benchmarks/phase03-benchmark-v1
REDSHIFTLAB_OFFLINE=1 .venv/bin/python research/evidence/phase03_fits05/validate.py
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle data/processed/phase02-physics-v2
REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib XDG_CACHE_HOME=.cache .venv/bin/python -m pytest -q
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests
```

During acquisition do not start a second writer with the same immutable run ID. The old plans and failed stages are evidence, not rerun targets. Data/artifacts stay local and ignored; exact source snapshots, hashes and the dependency lock provide version identity in this uncommitted workspace. No nested Git repository, commit, publication, external message, deployment, account, paid resource or dependency installation is performed.

Master SHA256 remains `e210ebc023637359504fa2de8342072ea3583e9867154350319799d89ac8ef88`; dependency lock remains `faebec0798b305eb2285269b0def51cf5263382221a57c4e963dfef8a52f69ee`. The [limitations](../research/limitations.md) retain unknown inclusion probabilities, TARGETID/sky/program bias, BGS/LRG restriction, missing ELG-only quality, label error, blends, spatial dependence, north/south confounding, sparse calibration groups, positivity failure and approximate measurement uncertainties. No scientific hypothesis, model performance, weighting benefit, coverage or cosmology finding follows from this construction phase.

**Stop after Phase03 acceptance assessment. A completed gate does not authorize Phase04; await a separate phase-specific prompt.**

## Replay dependencies and unused physical records

Offline native replay depends on the archived reservations/results, every pinned parent outcome/checkpoint, the original source headers in `artifacts/phase03_routes03`, the pinned Phase01 schema and the preserved Phase02 exposure bundle. Keep that complete project data/artifact tree when moving the run; the Python wheel alone is not a portable data release. These dependencies are hash-bound and intentionally preserved, not silently refetched during reproduction.

Physical source ranges contain unused records and may share sky cells with held-out objects. Those outcomes remain automated-QA/archive-only. Later fitting must use the frozen role loaders, never raw-range or canonical-frame labels outside the permitted role. A later dataset extension must preserve the frozen group/test boundaries and receive its own explicit phase authorization; unused physical records are not automatically authorized training or fresh holdout data.

Resource interpretation: the v3 first-batch profile is a cached replay of an inherited batch, not a new1000-row transfer benchmark. The original v2 first-new-batch profile and the final campaign-wide wall/byte/RSS counters are the relevant acquisition evidence. Request elapsed times exclude some local archival/processing work; the original-start-to-final-index duration includes the whole campaign. Compression ratios compare actual saved response bodies and archives, without implying a controlled throughput experiment across different sky cells.


## Actual frozen outputs and counts

The [source frame](../data/raw/phase03-fits-frame-v3/manifest.json) has100000 unique targets,96145 exact photometry matches and3855 retained unmatched rows. There are no duplicate source targets or one-to-many joined rows. Of95959 identity-clean spatial candidates,59951 satisfy the fixed reference policy; strict-mask sensitivity retains57255. The186 ambiguous rows (92 imaging/brick-key groups) are quarantined before allocation. There is no unresolved eligible identity/group overlap and no pilot overlap. See the [fixed QA audit](../research/evidence/phase03_fits05/fresh_quality_audit.json).

| Role | Eligible objects | Occupied NSIDE8 groups |
|---|---:|---:|
| train | 32,564 | 29 |
| validation | 9,017 | 8 |
| calibration | 5,719 | 5 |
| test | 9,374 | 8 |
| adaptation | 3,277 | 3 |

The [benchmark manifest](../data/benchmarks/phase03-benchmark-v1/manifest.json) SHA256 is `f3aacc36f8f5dae5341fa60cfd2dc7961cfd67034c78383fa0a3844240d316af`. The source-index manifest SHA256 is `776b37f6288ec5c74f03c580a6f0833ddc67574b22d00fec2a743659cdf66e78`. Identities/groups,15-input covariates, separate design metadata, private labels, cohort definitions, natural-direction IDs,18 selection tables, overlap summaries and the [design diagnostic](../data/benchmarks/phase03-benchmark-v1/design_diagnostics.png) are materialized and hash-bound. Test/calibration/adaptation labels remain closed; reference hashes are in [report.json](../data/benchmarks/phase03-benchmark-v1/report.json).

The32564-object unselected training pool alone fits corrected-r median `19.389203892909`, IQR `1.227526793148` and q75 `20.032080428578` AB magnitudes. Full precision and fitted-ID hash are in [selection_design.json](../data/benchmarks/phase03-benchmark-v1/selection_design.json). No model/preprocessor/calibrator/density ratio is fitted.

Each table entry below is both the biased sample count and its matched random-control count:

| Role | Condition | Seed17 | Seed43 | Seed101 |
|---|---|---:|---:|---:|
| train | moderate | 20,086 | 19,967 | 19,993 |
| train | severe | 16,773 | 16,874 | 16,835 |
| train | support_gap | 24,423 | 24,423 | 24,423 |
| calibration | moderate | 3,511 | 3,580 | 3,558 |
| calibration | severe | 3,025 | 3,039 | 3,084 |
| calibration | support_gap | 4,363 | 4,363 | 4,363 |

Moderate/severe probabilities retain their positive floors. The hard gap has8141 zero-probability training objects and1356 calibration objects; none is selected. Reference validation/test/adaptation IDs do not change. All populated r-bright/r-faint calibration groups exceed200 selected rows; invalid-r is empty, with its predefined global fallback retained. These are construction/acceptance diagnostics, not findings about redshift inference or mitigation effectiveness. See [selection summaries](../data/benchmarks/phase03-benchmark-v1/selection_summary.json), [overlap](../data/benchmarks/phase03-benchmark-v1/overlap.json) and [acceptance evidence](../research/evidence/phase03_fits05/validation.json).

## Secondary natural-direction limitation

South training has20651 objects in19 blocks and South calibration4486 in four. North test has2000 objects in two blocks; North adaptation1283 in **one** block. **North validation is empty.** The ID registry exists, but it does not support a target-domain validation claim or a well-sampled North adaptation block analysis. Do not flip direction, reseed, borrow test objects or silently substitute another validation design. Any later use needs an explicit prospective tuning/adequacy decision; no such experiment has begun. This limitation does not invalidate the verified primary controlled-selection construction, and it is not hidden by declaring the whole secondary setup successful.

## Measured acquisition and validation resources

Acquisition ended at04:05:50UTC on2026-12-28,5560.72s (92.68min) from its original02:33:09 start, inside the unchanged7200s window. Across11088 cumulative invocations,11085 verified HTTP206 responses and three retained unsuccessful invocations remain: one operator interruption and two `RemoteDisconnected` events before headers, each followed by a successful recorded retry. Earlier source-contract/preflight setup failures and every historical campaign remain separately preserved. Recorded bodies total4957241268bytes; adding the conservative1MiB interrupted-transfer allowance still stays within8GiB. Lossless response archives occupy2885402028bytes, within3GiB. Canonical CSV totals55762951bytes, within128MiB.

Used intervals cover14.7215% of the source table bytes;41 photometry shards were accessed, with maximum33.8343% table-byte coverage. No remote table was read in full. Coverage includes automatically processed out-of-sample records; it is not a statement that only100000 physical records were transferred. Largest measured request elapsed time is8.03s. Acquisition peak RSS is188841984bytes; benchmark construction76.96s/546684928bytes RSS; full acceptance replay/QA peaks at462356480bytes. At validation, working data/artifacts occupy3005061291logical bytes and3243237376allocated file bytes, below5GB. Final post-build accounting is in [resources_final.json](../research/evidence/phase03_fits05/resources_final.json).

All2461 inventoried historical files, including both pilot snapshots, exclusions and old failure records, are unchanged. No dependencies or paid resources were added. Master, lock and production source hashes remain pinned; production source SHA256 `c9b5ff74fa15ee66da50be4e2d6ca7ac7d7d0ff064eec7f96c4ad21628123348` equals the acquisition-start version. The final [changed-file inventory](../research/evidence/phase03_fits05/changed_files.json), [preservation proof](../research/evidence/phase03_fits05/preservation_after.json) and immutable acceptance bundle distinguish actual outputs from future work. **Core Phase03 acceptance evidence is ready for researcher review; stopped here, with the secondary limitation above. Phase04 has not started.**
