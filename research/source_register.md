# Source verification register

Phase 00 snapshot, checked 2026-12-25 UTC using read-only web retrieval and, for one code baseline, the connected GitHub reader. No SQL queries, service authentication, survey records, source-code clones, or datasets were requested. Verification here means inspection of cited documentation/metadata; live table behavior remains Phase 01 work. Source text is summarized, not archived in full.

## Official data documentation

| ID | Source | Evidence and boundary |
|---|---|---|
| D01 | [DESI DR1](https://data.desi.lbl.gov/doc/releases/dr1/) | Release documentation accessible. DR1 includes Main Survey and reprocessed validation observations, so a Main-only cohort must be explicit. Official release/known-issues references are available. No sample statistics were measured locally. |
| D02 | [DESI database documentation](https://data.desi.lbl.gov/doc/access/database/) | Access/schema page inspected. It documents DR9 photometry, unique photometry `targetid`, and `zpix` uniqueness by `(targetid,survey,program)`. Coordinates are documented in photometry as `ra/dec`; `flux_ivar_*` maps to canonical `ivar_*`. `objtype` and `target_ra/target_dec` are not listed as zpix columns. `zcat_primary/main_primary` are documented booleans. Target bits are present in zpix; `photsys` is listed in target, whose join is not one-to-one. Treat these as documentation findings, not a live-schema guarantee. |
| D03 | [NOIRLab DESI access](https://datalab.noirlab.edu/data/desi) | Catalog access documentation inspected; describes Main/validation survey semantics and hosted DESI tables. Anonymous access is documented by D02, but no operational query was attempted. |
| D04a | [zpix explorer](https://datalab.noirlab.edu/data-explorer?showTable=desi_dr1.zpix) | URL retrieved; text extraction exposed application controls rather than a complete live column schema. |
| D04b | [photometry explorer](https://datalab.noirlab.edu/data-explorer?showTable=desi_dr1.photometry) | Same limitation. |
| D04c | [target explorer](https://datalab.noirlab.edu/data-explorer?showTable=desi_dr1.target) | Same limitation. |
| D05 | [Legacy DR9 description](https://www.legacysurvey.org/dr9/description/) | Photometry/glossary sections inspected: nanomaggies and AB zero point; Legacy catalog WISE fluxes already converted to AB. Do not repeat a Vega-to-AB conversion on these catalog columns. North and south have different imaging systems. |
| D06 | [Legacy DR9 files](https://www.legacysurvey.org/dr9/files/) | Tractor/sweep organization and exact imaging-key components documented. This is an official reference/fallback, not authorization to download sweep catalogs. |
| D07 | [DESI bitmasks](https://desidatamodel.readthedocs.io/en/latest/bitmasks.html) | Redshift warnings, targeting masks, and canonical definition links inspected. Zero warning is a starting QA flag, not proof of correct labels. `latest` is mutable; freeze the relevant definitions/version/hash before decoding production cohorts. |
| D08 | [DESI license/acknowledgments](https://data.desi.lbl.gov/doc/acknowledgments/) | Documentation states CC BY 4.0 with release citation, change indication for redistribution, and required acknowledgments. Record exact applicable text at release; no data were redistributed. |
| D09 | [Legacy acknowledgments](https://www.legacysurvey.org/acknowledgment/) | Publication acknowledgment instructions inspected. Image-layer licensing on this page is not assumed to settle every catalog/derived-product permission. Verify applicability before exports. |
| D10 | [Astropy FlatLambdaCDM](https://docs.astropy.org/en/stable/api/astropy.cosmology.FlatLambdaCDM.html) | API documentation inspected, including `Tcmb0=0 K` switching off photons/neutrinos. The planned simplified radiation convention is explicit in the protocol; no Astropy version was installed or validated. |

D02 is a documentation-level reason to revise the master SQL template during Phase 01, while preserving the master itself. Its schema names include production-oriented examples; do not substitute them blindly for NOIRLab's release namespace. No executable production SQL is approved by this register.

## Phase 01 verification checklist

1. Inspect live columns/types and the service's boolean/case representation using a bounded metadata/tiny-row probe, or document an access blocker and manual-import equivalent.
2. Verify source namespace/release and map every required canonical field. Check actual coordinates, uncertainty columns, primary flags, quality metadata, units, imaging object key, and photometric-system availability.
3. Audit row multiplicities before/after joining on exact IDs. Avoid a target-table join if zpix provides the needed cohort bits. If PHOTSYS requires target metadata, resolve a documented survey/tile policy and agreement check; never use arbitrary first-row deduplication.
4. Record the unexecuted logical filter contract separately from executable service SQL. Verify Main-only semantics and the effect of primary-flag choice before freezing a scientific extraction.
5. Acquire at most the authorized tiny probe; `LIMIT` is a probe bound, not a sampling design. Do not infer access success, cohort sizes, null rates, or label quality from documentation.

## Literature and code evidence

See the [literature matrix](literature_matrix.md) for 13 screened primary studies and the executed search log. All six master seed studies have a matching primary bibliographic record, publisher search record, or author-hosted full text. Direct DOI resolver requests for the three IOP seeds failed in this tool; title/identifier cross-checks used available publisher search records and arXiv instead. This is not an assertion that the DOI service itself is down.

The arXiv abstract route for `1604.01339` failed twice; its [versioned full HTML](https://arxiv.org/html/1604.01339v1) and [author-hosted PDF](https://www.stat.cmu.edu/~annlee/arXiv_photoz_2016.pdf) were accessible. PMC returned a browser challenge for the Freeman article; versioned arXiv HTML supplied the methods evidence. An ADS abstract request for the Schmidt paper failed; ADS-targeted search was attempted, but a native ADS UI/library search was not completed. No claim of exhaustive literature coverage follows from these searches.

The [CQR repository](https://github.com/yromano/cqr) was read through the GitHub connector: public `master` metadata, README blob `e41484776dea484ad39daa774e5788d43635286f`, LICENSE blob `cfacd8b44cb4a8054d2ebf0c37d82169ee35a0ed`. README describes examples/reproducible experiments and legacy dependencies including scikit-garden; MIT license inspected. No code was cloned, imported, installed, or run. Pin a commit and audit compatibility before later reuse; these are file blob identifiers, not a repository commit pin.

## Verification limits

Dates are actual review dates, not inherited from the master's “checked” statement. Dynamic documents, package APIs, license instructions, and publication policies must be checked again when used. Submission venues, archival deposits, learning resources, and newer survey releases are not prerequisites for this Phase 00 gate; their inclusion in the master is not a verification claim here. No fees, access credentials, journal eligibility, or future service availability were assumed.

## Phase 01 live verification addendum — 2026-12-25 UTC

The Phase 00 statements above describe that earlier phase only. Phase 01 was separately authorized and made bounded network requests. The [handoff](../docs/phase01.md) and [request evidence](evidence/phase01/acquisition_attempts.json) supersede earlier unverified-schema status.

The official [schema service](https://datalab.noirlab.edu/query/schema?value=desi_dr1.zpix&format=json&profile=default) and its photometry counterpart returned actual JSON metadata: 107 and 103 columns, respectively. Raw responses, projected metadata CSV, and an integrity-checked snapshot are retained in the local ignored schema bundle. Required column names/types are present. No target-table join was needed for the probe projection. PHOTSYS and class-specific quality/sampling decisions remain open.

TAP timed out in network-enabled requests. The documented [query client protocol](https://datalab.noirlab.edu/docs/api/_modules/dl/queryClient.html) supplied an alternate schema/query route, using the [public anonymous mode](https://datalab.noirlab.edu/docs/api/_modules/dl/Util.html). No account or private token file was accessed. SQL metadata requests against information_schema were rejected; actual table-schema JSON worked. Catalog queries, including a minimal one-row unjoined diagnostic, did not produce validated data and returned gateway/protocol errors. This is a session-specific acquisition blocker, not proof of a universal outage or mandatory registration.

A synthetic two-row manual import and offline revalidation passed. It supplies engineering evidence only. No actual matched catalog row, label quality, source prevalence, global join uniqueness, or scientific result is verified. Future authorized acquisition must resolve access or supply a bounded real manual CSV with equivalent schema, exact identifiers, original query/source/release/timestamp, and hashes.


## Phase 02 verified source addendum — 2026-12-25 UTC

Real access now succeeds: five matched rows are preserved in `data/raw/phase02-access-check-20261225`, and five more verified the source-limited LEFT JOIN grammar in `data/raw/phase02-grammar-check-20261225`. The original Phase 01 blocker remains a truthful historical observation. The bounded pilot uses the same verified Data Lab tables, without a target-table join. Intermittent gateway/timeouts are retained as acquisition failures, not replaced samples.

The official [release-code table](https://www.legacysurvey.org/release/) maps DR9 RELEASE 9010 and 9012 to DECam (south) and 9011 to BASS/MzLS (north). These codes determine the diagnostic PHOTSYS; they are not learned features or a cross-system calibration.

The official [DR9 bitmask table](https://www.legacysurvey.org/dr9/bitmasks/) verifies the imaging/WISE masks. The permissive policy excludes bright-star, bailout, large-galaxy, and cluster flags; strict sensitivity additionally excludes non-primary-region, saturation, allmask, and medium-star flags. The choice of which documented bits to exclude is our prospective engineering policy, not a survey endorsement of this cohort.

The DR1 [spectroscopic-systematics study, section 2.2](https://arxiv.org/html/2405.17208v2) documents BGS DELTACHI2>40, LRG >15, and the ELG [O II] SNR-dependent criterion. ZWARN=0 is necessary for the BGS/LRG reference here. The [DR1 access guidance](https://data.desi.lbl.gov/doc/releases/dr1/) recommends primary, GALAXY/useful spectra and quality restrictions. OBJTYPE and [O II] inputs are absent in the verified Data Lab zpix schema; the pipeline reports those limitations explicitly. It does not claim full equivalence to the DESI clustering selections.

The official [desitarget mask definitions](https://github.com/desihub/desitarget/blob/main/py/desitarget/data/targetmask.yaml) were fetched through the GitHub connector. Exact fetched blob and selected definitions are retained in the Phase 02 source evidence. LRG/ELG use DESI_TARGET bits 0/1; BGS bright/faint membership uses BGS_TARGET bits 1/0, retaining overlaps. The mutable main branch is not a release commit pin; the fetched definitions/hash are frozen locally and must be checked against any later dataset change.

The documented flux/error formulas are verified against the [DR9 catalog description](https://www.legacysurvey.org/dr9/catalogs/). Transmission is treated as fixed; map uncertainty, band correlations, zero-point uncertainty, and north/south system offsets are not propagated. No new literature finding, global catalog statistic, or research result is inferred from these source checks.


## Phase 03 source/access checks — 2026-12-26 UTC

Fresh-frame acquisition uses the same pinned Data Lab DR1 tables and verified schema, entirely outside all pilot sky groups. Source-before-join and bounded correlated-photometry query variants are recorded exactly; their failed/paused invocations remain immutable. A constant one-row query-manager health diagnostic timed out, and a separate one-row TAP_SCHEMA metadata request also timed out. These are observed session-specific failures, not proof of a universal outage, account requirement, or license restriction. No private credentials were accessed.

The official [v1 zpix data-model documentation](https://desidatamodel.readthedocs.io/en/latest/DESI_SPECTRO_REDUX/SPECPROD/zcatalog/v1/zpix-SURVEY-PROGRAM.html) describes combined redshift catalogs with selected target photometry and primary flags. Its required-column contract does not establish the entire matched DR9 uncertainty/transmission/mask/observation-key contract used here. No FITS header or alternative matched sample was verified, so this is not adopted as an equivalent fallback and no missing fields are reconstructed or invented. Global multi-GB catalogs were not downloaded. A scientifically equivalent bounded official/manual subset remains a possible later access route after actual schema/provenance and outcome-exposure verification.

No new astronomical row or final-test outcome is established by documentation or health checks. Synthetic acquisition/split/selection tests are engineering evidence only. Actual source counts and acceptance status belong to the Phase 03 handoff.


## Phase03 campaign02 observed access checks — 2026-12-26 UTC

Eight bounded one-row checks on an already-exposed pilot identity tested spectroscopy and matched-photometry query-manager GET with/without the documented public anonymous header, experimental query-manager form POST, and standard TAP GET/POST. All timed out after approximately20 seconds each with no headers/body; no redirected route or private credential was used. Source rows, photometry responses and POST support therefore remain unverified in this campaign. No global catalog, alternate schema or substitute sample was adopted. See [actual acquisition evidence](evidence/phase03_campaign02/acquisition.json) and [handoff](../docs/phase03_campaign02.md). These observations do not assert a universal outage or mandatory account.


## Phase03 official alternative routes — 2026-12-26 UTC

Anonymous metadata ranges now work on the AWS/European mirrors linked by the [official DESI access guide](https://data.desi.lbl.gov/doc/access/). The local actual-header audit identifies136 redshift columns and16 absent extraction fields, without acquiring rows. A supplement candidate is linked by the [official photometry-VAC page](https://data.desi.lbl.gov/doc/releases/dr1/vac/lsdr9-photometry/); live schema/joins and bounded extraction remain unverified. Documentation and transport success are not a complete catalog acquisition result. Source URLs, consulted document identity, access limits and observed metadata are in [findings](evidence/phase03_routes03/route_findings.json) and the [handoff](../docs/phase03_routes03.md). No source/quality/population substitution was made.


## Phase03 supplement04 live source evidence — 2026-12-26 UTC

The [official Ironv1.1 supplement](https://data.desi.lbl.gov/doc/releases/dr1/vac/lsdr9-photometry/) now has actual header/range evidence:183 columns and five frozen exposed-object photometry joins/lookup verified. All32 compared fields match the preserved pilot; units follow the [official Tractor definition](https://www.legacysurvey.org/dr9/catalogs/), since compared TUNIT cards are absent. Observed code identities, byte ranges, ETag, aliases and scope are in [contract evidence](evidence/phase03_supplement04/schema_contract.json) and the [handoff](../docs/phase03_supplement04.md). No global completeness or current whole-file checksum is established. The planned live spectroscopy source-index check did not execute after an automatic approval-review usage failure; no resulting source data or status is invented.


## Source metadata lookup verified after user-directed follow-up

The source-only follow-up now verifies live source header identity, the consulted v1 composite ordering on87 sampled metadata records, five exact pilot keys and exposed-partition boundaries. Its tuples contain no spectroscopy outcome or photometry. The original approval-review failure, expired campaign and two subsequent local failures remain historical evidence; corrected approved execution succeeded. Actual bound/raw metadata counts are not eligible population counts. See [current source results](evidence/phase03_supplement04_resume/source_path.json) and [handoff](../docs/phase03_supplement04_resume.md). Production batching/source filtering and the fresh frame remain unverified.

## Campaign05 native acquisition contract — 2026-12-28 UTC

The bounded production adapter uses the already-verified official DR1/iron/v1 source and Ironv1.1 observed-targets photometry supplement. Each range requires HTTP206, exact Content-Range and byte length, pinned source/same-shard ETag; headers and response bytes are saved before canonicalization. All used source partitions receive monotonic composite-order checks; all visited photometry pages receive strict TARGETID checks, with edge neighbors and cross-page uniqueness checks. No nearest match, imputed catalog field or full global table download is allowed. Live source now supplies master OBJTYPE=TGT before the original source cap. Missing supplement keys remain explicit LEFT JOIN nulls for fixed later QA. Canonical photometry units and PHOTSYS release mapping retain the previously verified official definitions. Used-range verification cannot prove ordering, completeness or uniqueness of unvisited global records. The final handoff will distinguish actual campaign counts from this contract.


## Phase07 fixed-geometry source verification

D10 is now exercised with installed Astropy8.0.3: explicit Tcmb0=0 K resolves zero photon/neutrino densities, flatness and Ode0=.7. Hogg sections4–6/equations15/18/19 verify comoving and angular-distance conventions. The primary Malz2021 record/selected definitions preserve the arbitrary-stacking caution. [Reading limits and actual API checks](evidence/phase07/sources.json) distinguish metadata, selected methods and code tests from full-paper replication. No new catalog acquisition.
