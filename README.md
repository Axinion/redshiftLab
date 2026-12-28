# RedshiftLab

Selection-aware photometric redshift inference and uncertainty calibration.

This GitHub repository contains code, protocols and research summaries through Phase04. Survey data, fitted artifacts and large local preservation inventories remain in the research archive. Synthetic tests run from a clone; real-data replay also needs that archive. See [version-control scope](docs/version_control.md).

**Phase04 baseline acceptance checks pass; stopped for researcher review.** B0–B3 are fitted and replayed on frozen train/validation roles:42 candidates,24 selected artifacts,F1/F0 and three seeds.120 offline tests pass. F1 validation normalized RMSE means are0.1596/0.0580/0.0498/0.0518 for B0/B1/B2/B3. These are development results, not final-test findings. Calibration/test/adaptation labels remain closed. The secondary South→North limitation is unresolved. No Phase05 work started.

The scientific question is whether controlled observable-selection shifts create disagreements among individual uncertainty, reconstructed redshift distributions, and a fixed-cosmology geometric-efficiency proxy within a restricted DESI DR1 / Legacy DR9 labeled population. This is an empirical benchmark/method replication; no novel method or full-sky/lensing-sample representativeness is claimed.

## Current evidence

See the [Phase04 handoff](docs/phase04.md), [prospective baseline protocol](research/phase04_protocol.md), [validation evidence](research/evidence/phase04/validation.json) and [aggregate metrics](artifacts/phase04-review/validation_metrics.csv). All69,726 inventoried historical files and master/lock are preserved. The following construction facts remain the Phase03 foundation.

The [fresh source frame](data/raw/phase03-fits-frame-v3/manifest.json) and [frozen benchmark](data/benchmarks/phase03-benchmark-v1/manifest.json) are complete. Roles contain32564 train,9017 validation,5719 calibration,9374 test and3277 adaptation objects in29/8/5/8/3 occupied NSIDE8 groups. All18 selections and matched controls reproduce. All2461 historical files, all pilot exclusions, the master and failure history remain unchanged. Exact counts, methods, resources and the secondary-direction limitation are in the [current handoff](docs/phase03_fits05.md).

See the [current campaign handoff](docs/phase03_fits05.md), preserved [source-verification handoff](docs/phase03_supplement04_resume.md), [original supplement campaign](docs/phase03_supplement04.md) and [source-subset design](research/phase03_source_subset_protocol.md). The [scientific Phase03 protocol](research/phase03_protocol.md) is unchanged. The [approved Phase02 handoff](docs/phase02_campaign02.md) records the preserved10,000-row pilot with5,327 reference objects.

## Local setup and offline checks

Use Python 3.12 and uv. The resolved environment was tested on ARM64 macOS with Python 3.12.9. Run from this project directory:

```bash
UV_CACHE_DIR=.cache/uv UV_PYTHON_DOWNLOADS=never uv sync --locked --python python3.12
REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib .venv/bin/python -m pytest -q
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests
```

Initial dependency setup needs network/cache access; afterwards `uv sync --frozen --offline` and offline builds/checks were verified. Runtime dependencies are locked in [uv.lock](uv.lock); the tested build backend is pinned. No optional PyTorch, XGBoost, MAPIE, MPS, or UI dependencies were installed. No global Python environment was changed.

## CLI

```bash
.venv/bin/redshiftlab --help
.venv/bin/redshiftlab schema
.venv/bin/redshiftlab schema --live --dry-run
.venv/bin/redshiftlab fetch --dry-run
.venv/bin/redshiftlab validate --input tests/fixtures/synthetic_probe.csv
.venv/bin/redshiftlab reproduce --bundle data/raw/phase01-synthetic-offline-20261225
.venv/bin/redshiftlab reproduce --bundle data/raw/phase01-schema-rest-20261225
```

The original `fetch` command remains a <=100-row probe interface. Phase 02 adds `pilot-fetch` with an explicit plan/schema, offline `pilot-seal` after the failure cap, and `prepare` for pilot physics/audits. Operations default to dry-run; mutation needs `--execute`. `reproduce` verifies/recomputes saved pilot products offline. Completed/sealed run IDs are immutable. Phase 03 adds bounded `frame-fetch`, native `official-fetch` and `split`; the real frame and frozen benchmark now exist. Model fitting uses role loaders only; raw-frame labels are automated-QA/archive-only. Phase04 adds dry-run-first `train`, validation-only `evaluate`, and model/prediction/metric `reproduce`; calibration/population/final-test commands remain closed.

```bash
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle data/raw/phase02-pilot-v2
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle data/processed/phase02-physics-v2
REDSHIFTLAB_OFFLINE=1 .venv/bin/redshiftlab reproduce --bundle data/benchmarks/phase03-benchmark-v1
```

## Governing context

| Document | Purpose |
|---|---|
| [Master specification](RedshiftLab_Master_Project_Plan.md) | Authoritative, unchanged v1.0; read before each phase. |
| [AGENTS](AGENTS.md) | Scope, leakage, cost, and phase guardrails. |
| [Approved protocol](research/protocol.md) | Prospective estimands, comparisons, selection, uncertainty, and freezes. |
| [Literature](research/literature_matrix.md) | Primary-source review, overlap, and replication plan. |
| [Source register](research/source_register.md) | Documentation and live verification status. |
| [Decisions](research/decisions.md) | Accepted prospective defaults and later evidence requirements. |
| [Limitations](research/limitations.md) | Scientific and engineering risks. |
| [Architecture](docs/architecture.md) | Planned dependencies and current implementation boundary. |
| [Phase tracker](research/phase_tracker.md) | Actual authorization, acceptance evidence, and handoffs. |
| [AI-use log](research/ai_log.md) | Assistance and researcher verification. |

Master SHA-256: `e210ebc023637359504fa2de8342072ea3583e9867154350319799d89ac8ef88`, identical to the supplied Downloads file. Raw data, local environments, caches, model artifacts, and secrets are ignored by Git. Only tiny explicitly synthetic fixtures are version-ready. The project remains inside the existing Projects Git workspace; no nested repository or commit was created.

No paid resources are required. Public release license, citation metadata, survey acknowledgments, and export permissions remain release gates; no archival DOI or scientific release is asserted.
