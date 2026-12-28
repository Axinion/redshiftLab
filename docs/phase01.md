# Phase 01 handoff — scientific scaffold and tiny probe

Date: 2026-12-25 UTC. Phase 00 protocol approval and Phase 01 authorization were explicit. **Phase 01 stops at its gate; Phase 02 is not authorized.** The [master](../RedshiftLab_Master_Project_Plan.md) is unchanged.

## Acceptance evidence

| Gate | Actual evidence | Status |
|---|---|---|
| Package and locked local environment | Python 3.12.9 ARM64; uv lock and isolated .venv; scientific dependency imports; pinned hatchling build backend; wheel and sdist build offline. | Passed. |
| CLI/config/test scaffold | Strict release/feature/resource configs; schema, tiny fetch/manual import, validation, and limited reproduce commands; future-phase commands refuse execution. | Implemented and checked offline. |
| Offline tests | 51 tests passed; Ruff lint and format checks passed. | Passed. |
| Tiny verified SQL/import or documented acquisition blocker | Real schema JSON verified 210 columns across the two needed tables. Catalog queries did not yield a verified matched row; gateway/protocol errors documented. Synthetic manual import/revalidation passes. | **Documented-blocker branch satisfied; real catalog verification remains open.** |
| No bulk downloads / later-phase work | Catalog requests were limited to 100, five, or one row; all response/time/retry limits bounded. No pilot extraction, models, or research experiments. | Respected. |

This is an engineering/scaffold milestone. Metadata access and synthetic correctness are not completed observational science. No scientific metric, ranking, dataset quality, cohort prevalence, or finding is claimed.

## Implemented files and interfaces

New packaging: `pyproject.toml`, `uv.lock`, `.python-version`, and `.gitignore`. Source modules: package/version and module entrypoints, CLI/errors, config, provenance, and `data/{schema,probe,manual}`. Configs: probe, smoke, pilot, core. Unit/integration tests and two explicitly synthetic fixture rows. The [machine-readable evidence directory](../research/evidence/phase01/environment.json) records versions and hashes.

`schema` defaults to the canonical contract, clearly distinct from live metadata. `schema --live` plans by default; `--execute` requests the official two-table JSON schema service for the working route. Original JSON, a projected metadata CSV, schema snapshot, config, request plan, hashes, times, and source references are retained locally.

`fetch` plans by default. Live fetch requires an intact successful schema bundle matching the configured release/endpoint. It compiles only the two-table projection and fixed probe filters, never arbitrary user SQL. SQL LIMIT and client byte/row caps are checked; the TAP alternative retains MAXREC. The working metadata route is the official query/schema service; catalog execution through query/query remains blocked in this session. No private credentials or saved token files are read. The SQL route uses the provider's publicly documented anonymous protocol identifier.

Manual import requires a bounded canonical CSV, origin/query text, source URL, and timezone-aware retrieval timestamp. It records supplied provenance without claiming independent source verification. Synthetic mode is explicit in manifests and CLI output. Identifiers are exact signed-int64 values or rejected, never converted through float. Duplicate target/imaging IDs fail. Invalid coordinates, unexpected columns, wrong initial sample flags, and out-of-range labels fail. Negative noisy flux and invalid/missing photometric measurements are retained and counted; no physical transform, imputation, or scientific QA cut is implemented yet.

Raw bundles are immutable: existing run IDs cannot be overwritten, files publish atomically, and the final manifest is the completion marker. Hashes, lock/config/source-tree context, runtime, raw bytes, source release, and query/request details support audit. Failed catalog validation retains raw bytes; missing metrics/counts remain absent/null rather than fabricated zeroes. The initial earlier format rejection did not retain response bytes; that limitation is recorded below and the guard now retains classified non-data bodies.

`reproduce --bundle` checks hashes and re-runs schema/CSV validation offline. It does not train or reproduce scientific results. `prepare`, `split`, `train`, `calibrate`, `evaluate`, `population`, `report`, and `export-web` are explicit phase-boundary refusals, not implementations.

## Actual source verification and blocker

Official documentation: [NOIRLab DESI access](https://datalab.noirlab.edu/data/desi), [query client source/protocol](https://datalab.noirlab.edu/docs/api/_modules/dl/queryClient.html), and [public anonymous client mode](https://datalab.noirlab.edu/docs/api/_modules/dl/Util.html). The detailed request/failure record is [acquisition_attempts.json](../research/evidence/phase01/acquisition_attempts.json).

TAP metadata requests first failed due restricted-shell DNS, then timed out with network access. Alternate tokenless SQL metadata returned 401; public anonymous requests against information_schema were rejected as invalid syntax. These are request-specific observations, not proof that the entire service is unavailable or that registration is mandatory.

The documented `/query/schema` route worked. It returned **107 zpix columns and 103 photometry columns**, including all required source fields. Actual declarations include BIGINT IDs, BOOLEAN primary flags, and optical/WISE measurements. Source prefixes such as `adql:` are retained in evidence and normalized only for compatibility checks. Coordinate projection uses photometry RA/Dec; uncertainty fields map `flux_ivar_*` to canonical `ivar_*`. zpix has target bits and no listed OBJTYPE; no speculative OBJTYPE filter or target-table join is inserted. Direct photometry PHOTSYS is absent, so PHOTSYS mapping remains open.

These checks verify column names/types and available metadata. Actual boolean CSV rendering, successful filter/join execution, global join cardinality, target-specific spectroscopic quality, and representativeness are **not verified**. Units use documented expectations plus available metadata, not inference from numerical values.

The first 100-limit joined request failed the format guard before CSV validation. Its response body was not retained, so contents and row count are unknown. It is not a verified sample and must not be described as one. After improving content/MIME handling, a five-limit request returned HTTP 502, including its bounded retry. A minimal unjoined one-limit query with no retry also returned HTTP 502. No catalog row was successfully validated. The session created no scientific dataset, trained predictor, or final-test split. No more network retries were pursued after the minimal diagnostic failed.

Local bundles (ignored by Git):

| Run ID | Evidence |
|---|---|
| `phase01-schema-20261225` | Failed implemented TAP metadata request. |
| `phase01-schema-rest-20261225` | Successful 210-column live schema snapshot and raw JSON. |
| `phase01-catalog-20261225` | First format-rejected catalog attempt; body-retention limitation explicit. |
| `phase01-catalog-five-20261225` | Five-row-limited catalog attempt failed with HTTP 502. |
| `phase01-minimal-diagnostic-20261225` | One-row-limited unjoined diagnostic failed with HTTP 502. |
| `phase01-synthetic-offline-20261225` | Two-row synthetic import, validated/revalidated offline; no astronomical evidence. |

## Reproducible checks

From the project root, after the initial locked setup:

```bash
UV_CACHE_DIR=.cache/uv UV_PYTHON_DOWNLOADS=never uv sync --locked --offline
REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib .venv/bin/python -m pytest -q
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests
UV_CACHE_DIR=.cache/uv UV_PYTHON_DOWNLOADS=never uv build --offline --out-dir artifacts/phase01/dist
.venv/bin/redshiftlab validate --input tests/fixtures/synthetic_probe.csv
.venv/bin/redshiftlab reproduce --bundle data/raw/phase01-synthetic-offline-20261225
.venv/bin/redshiftlab reproduce --bundle data/raw/phase01-schema-rest-20261225
```

The two bundles above already exist in this workspace. For a fresh synthetic import, choose a new run ID:

```bash
.venv/bin/redshiftlab fetch --import-csv tests/fixtures/synthetic_probe.csv --query-file tests/fixtures/synthetic_origin.txt --source-url https://example.invalid/redshiftlab-synthetic-fixture --retrieved-at 2026-12-25T00:00:00Z --synthetic --execute --run-id my-synthetic-check
```

The timestamp in that example is an explicit synthetic-fixture provenance value, not a real survey retrieval time. For real manual imports, supply the actual UTC retrieval timestamp, original query, source/release, canonical aliases, and exact identifiers. Convert browser-exported CSV without spreadsheet floating-point ID coercion. Provide a metadata/schema snapshot when available. No manual real-data import was supplied or verified here.

A future authorized live retry would use a new run ID, first `schema --live --execute`, then `fetch --execute --schema <bundle>/schema.json`. Dry-run is the default. Do not run that retry merely because this handoff is complete; the current phase is stopped. The production acquisition design and class-specific cuts belong to Phase 02, not this probe's LIMIT rows.

## Resource measurements and limitations

The final offline suite passed 51 tests in 2.16 seconds of pytest-reported time; the enclosing run measured about 2.61 seconds and 211,484,672 bytes peak child RSS (about 202 MiB). These measure scaffold tests/imports, not model training or core-run feasibility. The first cold dependency-import test run was slower. An initial system timing wrapper could not read a macOS kernel statistic; the final measurement uses Python's process resource counter instead.

See [resources.json](../research/evidence/phase01/resources.json) for measured logical directory sizes/free disk and [environment.json](../research/evidence/phase01/environment.json) for exact resolved versions/lock hash. Environment/cache bytes are recorded separately from data/artifacts; hard links can appear in both logical subtree totals. No paid resources, optional accelerators, experiment-compute budget, or global dependency installation was used.

Tests cover release/feature allowlists, unknown/malformed config, row/byte/time/retry bounds, metadata completeness/types, exact IDs above 2^53, duplicate handling, signed flux retention, invalid measurements, immutable bundles, tamper detection, JSON schema projection, SQL bounds, MIME/content discrimination, explicit later-phase refusal, synthetic offline import/revalidation, ARM64 imports, and Parquet/DuckDB ID round trips. Scientific preprocessing/calibration/cosmology tests remain later-phase work.

No CI workflow was added because this is a subproject in an existing local Git workspace with no dedicated connected CI/repository established. Local checks pass. No commit, nested Git repository, remote publication, package release, dataset redistribution, or deployment occurred. License/citation/acknowledgment release gates remain open.

## Next phase boundary

Resolve live catalog access or supply a bounded provenance-rich manual real probe before claiming acquisition success or scaling. Global join/identity audits, scientific sampling, label/photometry quality policy, physics transforms, and resource profiling for real data remain Phase 02 tasks. The researcher must explicitly authorize Phase 02. This handoff does not authorize it.
