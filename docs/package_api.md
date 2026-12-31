# Package and CLI guide

Python3.12 is the supported locked runtime; CPU is the reference backend. `uv.lock` pins scientific/test dependencies, and `web/package-lock.json` separately pins the optional static interface. The local release candidate retains version0.1.0, with author-approved MIT licensing for original software. No dataset, model archive or public DOI is installed by the wheel.

| Component | Responsibility |
|---|---|
| `redshiftlab.data` | Verified schema, bounded acquisition, exact identity/joins, immutable provenance and fixed quality handling. |
| `redshiftlab.features` | Physical transforms and selected-training-only fitted preprocessing. |
| `redshiftlab.splits` | Whole-group partitions, role loaders, fixed selection/cohort construction and identity checks. |
| `redshiftlab.models` | B0/B1/B2/B3 and compact bounded-density adapters, bounded development workflows and trusted local states. |
| `redshiftlab.calibration` | Scoped calibration access, domain ratios, fixed weights and interval calibrators. |
| `redshiftlab.evaluation` | Named point/density/interval metrics, conditional paired summaries, final prediction-before-label freeze and cache replay. |
| `redshiftlab.cosmology` | Normalized population representations and fixed-background geometry; no parameter inference. |
| `redshiftlab.reporting` | Hash-pinned field/path-allowlisted aggregate exports and verification. |

Use `redshiftlab --help` and the command-specific `--help` for exact arguments. Acquisition/training/final-run/export entrypoints default to dry-run or require explicit execution/configuration. Historical handoffs contain the phase-specific contracts; their earlier closed-test statements describe those past phases. The final holdout was opened once in Phase08 and remains exposed.

`report --config configs/phase09.json` locates the verified existing Phase08 report. `export-web --config configs/phase09.json` inspects the plan; `--execute --replay` repeats the saved aggregate projection without overwriting it. `reproduce --bundle web/public/research/phase09-v2` checks the public export. `final-replay` additionally needs the exact historical scientific source and complete local inputs; running it with later source hashes must fail honestly. See reproducibility.md.

The stable numerical modules have no public guarantee beyond their tested contracts. IDs remain exact alignment values; spectroscopy flags/positions are not predictor features. PDF methods expose valid distributions; point/quantile/conformal outputs do not acquire a PDF by convenience. Null/empty/infinite/non-applicable statuses stay distinct from zero. Trusted local JSON/NPZ states use `allow_pickle=False`; loading arbitrary code or untrusted artifacts is outside the workflow's provenance guards.

The wheel embeds source/license metadata and command entrypoints. It does not bundle raw survey bytes, stored fitted states, observations, npm dependencies or the generated static aggregate export. A source-only candidate can run synthetic tests; actual-data cached replay additionally needs the preserved local archive. These distinctions are part of the package contract rather than missing downloadable data being silently substituted.
