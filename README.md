# RedshiftLab

Selection-aware photometric redshift inference and uncertainty calibration.

This source repository contains code, protocols and research summaries. Survey data, fitted artifacts and large local preservation inventories remain in the research archive. Synthetic tests run from a clone; real-data replay also needs that archive. See [version-control scope](docs/version_control.md).

**Phase08 locked evaluation checks pass for the frozen completed comparisons: 9,374 test objects / eight sky blocks, 57 models + 15 calibrated intervals, 93 population estimators, 138 offline tests and exact numerical replay. All 72,470 historical files/master/lock and the frozen comparisons are preserved. The final holdout was opened once after prediction freeze and is now exposed; no test-driven changes or new fits occurred. Weighting shows calibration/CRPS trade-offs; severe/gap/natural-transfer fits remain deferred. Stop at Phase08 review; no Phase09, commit, push or publication. See docs/phase08.md and research/evidence/phase08.**

The scientific question is whether controlled observable-selection shifts create disagreements among individual uncertainty, reconstructed redshift distributions, and a fixed-cosmology geometric-efficiency proxy within a restricted DESI DR1 / Legacy DR9 labeled population. This is an empirical benchmark/method replication; no novel method or full-sky/lensing-sample representativeness is claimed.

## Current evidence

The researcher separately authorized committing and pushing this source checkpoint after the Phase08 gate. This authorization does not advance Phase09 or release the local survey/model archive. See [version-control scope](docs/version_control.md).

The [Phase08 handoff](docs/phase08.md), [locked protocol](research/phase08_protocol.md), [scientific acceptance](research/evidence/phase08/validation.json) and [final gate evidence](research/evidence/phase08/final_validation.json) describe the latest state. All prespecified outputs for the fitted matrix are retained, including negative findings and infinite zero-mass NLL. Default test loaders remain closed; the final holdout is already exposed and must not be reused for tuning.

The [Phase07 handoff](docs/phase07.md), [prospective protocol](research/phase07_protocol.md), [population/geometry conventions](docs/population_geometry.md) and [acceptance evidence](research/evidence/phase07/validation_v2.json) record the prior accepted gate. The geometric output is a fixed-cosmology sensitivity proxy, not a cosmological measurement. All caps and unfavorable outcomes remain visible; no model, calibrator or cap was refitted/reselected. Source/lens resolution and point-histogram quantization limits are explicit. The source checkpoint through Phase08 is documented in [version-control scope](docs/version_control.md). A final provenance audit caught an inherited phase tag in v1; v2 corrects the metadata, matches every scientific array/metric exactly and preserves the original failure and result generation.

The [Phase06 handoff](docs/phase06.md), [prospective protocol](research/phase06_protocol.md), [method conventions](docs/calibration.md) and [acceptance evidence](research/evidence/phase06/validation.json) record the prior accepted gate. All 71,064 inventoried historical files and master/lock remain byte-identical. Separate predictor, threshold and final comparison freezes audit the scoped calibration-label opening. Severe/support-gap fitted comparisons, the natural direction and optional weighted conformal/CDF recalibration remain deferred. Phase05/06 changes have not been committed or pushed.

The historical [Phase05 handoff](docs/phase05.md), [prospective protocol](research/phase05_protocol.md), [probability conventions](docs/probability.md) and [acceptance evidence](research/evidence/phase05/validation.json) record the prior accepted gate. All69,898 inventoried historical files and master/lock are preserved; the original failed PIT check and both immutable result generations remain local. Phase05 changes have not been pushed to GitHub.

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

The original `fetch` command remains a <=100-row probe interface. Phase 02 adds `pilot-fetch` with an explicit plan/schema, offline `pilot-seal` after the failure cap, and `prepare` for pilot physics/audits. Operations default to dry-run; mutation needs `--execute`. `reproduce` verifies/recomputes saved pilot products offline. Completed/sealed run IDs are immutable. Phase 03 adds bounded `frame-fetch`, native `official-fetch` and `split`; the real frame and frozen benchmark now exist. Model fitting uses role loaders only; raw-frame labels are automated-QA/archive-only. Phases04–06 add dry-run-first `train --config`, validation-only `evaluate`, and numeric model/prediction/metric `reproduce`. Phase06 adds `calibrate --config configs/phase06.json`, requiring the immutable predictor freeze before any scoped calibration-label fit. Phase07 adds dry-run-first `population --config configs/phase07.json` and numerical population replay/evaluation using validation only. Final-test evaluation and Phase08 report work remain closed.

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
