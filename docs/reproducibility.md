# Reproducing and auditing RedshiftLab

There are three different claims: source-only synthetic correctness, saved aggregate/manuscript agreement, and exact cached scientific replay. None alone proves representative observational accuracy, fresh external acquisition/retraining or independent human validation. The final holdout remains exposed.

## Source-only installation and tests

Use Python3.12 and the committed lock. A wheel installs original code and MIT notices; a source candidate also supplies tests/configs/docs. Install dependencies from an existing cache for offline work or, when authorized by the operator, resolve the committed lock from package repositories. No scientific package versions changed in Phase10.

```bash
UV_CACHE_DIR=.cache/uv UV_PROJECT_ENVIRONMENT=.cache/phase10/environment UV_PYTHON_DOWNLOADS=never uv sync --locked --offline --no-install-project --link-mode hardlink --python python3.12
```

Install the candidate wheel without dependencies into that environment, then run the candidate's tests from its extracted source directory. Ensure the imported redshiftlab package resides in the new environment's site-packages, not the workspace editable source. Test receipts record actual commands, import paths, versions, file hashes and results. An offline cache miss is a documented dependency blocker, not permission to substitute unpinned versions or claim a clean pass.

## Manuscript and aggregate agreement

The exact Phase09 aggregate manifest is pinned in configs/phase10.json. `scripts/phase10_manuscript.py --output <new-directory>` checks source hashes and builds all per-seed/cohort metrics, paired contrasts, empty statuses, original figure copies and a scalar claim ledger. Its output directory must be new. All comparisons and confidence intervals are copied; no scientific resampling or fitting occurs. The source template and references are editable under paper/; each changed candidate must retain its predecessor.

The PDF renderer uses the bundled ReportLab tool environment, outside the scientific dependency lock. SOURCE_DATE_EPOCH1798675200 normalizes its metadata to the actual2026-12-31 preparation day, not a publication date. Poppler renders every page for layout review. Do not mistake text extraction alone for layout validation. Generated local PDF/supplement archives are excluded from the source wheel.

## Exact original-science replay

Original scientific source SHA256: `5e5c28ae4fba13b1c6cf92c1b48474b96ba4aed2650f60a000178c2870cfed1f`. Matching later Git checkpoint: `e818d620b9983f7fd976c3710df1f7abfc7b44bd`. The Phase08 manifests retain their actual earlier dirty-commit metadata. Do not rewrite them to use a release-candidate hash.

Extract that checkpoint into a new isolated directory using `git archive`. Link its data/ and artifacts/ to the trusted preserved local archive for read-only use; the audit guard rejects historical writes. Invoke the fresh offline Python with `-I` and scripts/phase10_clean_replay.py, supplying `--science-root`, `--archive-root` and a new `--receipt` path under artifacts/phase10. The script explicitly inserts the verified historical src directory and checks its exact hash before replay. It blocks network connections and original catalog/role-value Parquet reads and uses the existing no-scientific-fit guard.

The actual Phase10 exact replay passed57 models,72 output records and93 population estimators in115.12s with500,137,984 bytes peak RSS, zero additional original test-value reads and zero training. It reads the previously sealed Phase08 observation/prediction cache and frozen inference states. Those caches already contain the once-opened final outcomes; this is not another blinded holdout evaluation. It compares numerical outputs, not only file checksums, and writes no historical artifact. The retained local source/frame/exposure/freeze/model/calibrator lineage is required; a public source clone alone lacks it.

This audit is automated clean-environment reproduction by the same assistant. No separate person has independently reacquired data, refitted models or reviewed every scientific inference. The Phase10 gate record keeps that limitation and the mandatory human/acknowledgment review open. Default role-loader closure does not make an exposed holdout blind again.

## Preservation and release boundaries

The Phase10 pre-change inventory covers historical data/artifacts/source/tests/configs/evidence, Phase09 public/build outputs, locks and the master. Final checks require their original bytes, with only declared project-metadata edits to pyproject.toml. All original scientific modules, fitted results, comparisons, pilot exclusions and failures remain unchanged. New generation/test/tooling failures are retained separately.

The source archive explicitly excludes survey catalogs, fitted states, individual caches/examples, environments, credentials, generated explorer aggregates and large preservation inventories. The local reviewer supplement contains bounded aggregates and exact tables; it is not an automatically published dataset. Package contents, source bytes, citation/license metadata, SHA256SUMS and dependency notices are checked before author review. Public posting, DOI creation, journal submission and outreach sending remain separate unperformed actions.
