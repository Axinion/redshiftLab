# RedshiftLab — Master Research and Implementation Specification

**Version:** 1.0 | **Date:** 2026-12-25 | **Status:** Proposed research protocol; no experiments yet executed

## 0. Instructions to Codex

This file is the persistent source of project context. Read it before every phase. Do not implement the entire project in one pass. On initial ingestion, inspect the repository (or identify that it is empty), summarize your understanding, identify conflicts and blockers, and propose the phase-specific implementation boundaries. Wait for an explicit phase prompt before editing code, installing packages, downloading datasets, running expensive experiments, or deploying anything. Never overwrite unrelated existing work. Do not invent experiment results, citations, schemas, credentials, or scientific claims. Where this document gives a proposed default, record deviations and their justification. If a scientific decision is unresolved, record it in `research/decisions.md`; use a reversible default only where safe. Preserve this specification and keep implementation status in a separate phase tracker.

## 1. Mission and scope

**Project:** RedshiftLab: Selection-aware photometric redshift inference and uncertainty calibration.

**Research question:** How do observational selection and population shifts affect the reliability of probabilistic galaxy photometric redshift estimates, and to what extent do calibration and reweighting methods reduce errors in reconstructed redshift distributions and a simplified weak-lensing efficiency observable?

**Scientific objective:** Quantify failure modes and mitigation trade-offs, not merely improve point prediction accuracy. A negative result is scientifically valid. The project should yield reproducible experiments, a technical manuscript, citable code and a polished scientific explorer.

**Working title:** From Predictive Calibration to Cosmological Reliability: Photometric Redshift Inference under Astronomical Selection Shift.

**Researcher context:** AI/ML/software engineering background; transitioning into observational astronomy and computational cosmology. Local hardware: MacBook Pro M2, 8 GB unified memory, 512 GB nominal storage. No additional paid resources. Build independently with AI-assisted coding, but require the researcher to understand, verify and defend physical assumptions and conclusions.

### Scope boundaries

- First release: galaxy tabular photometry from DESI DR1 and matched Legacy Surveys DR9; no image neural networks, spectroscopy ingestion, LLM/RAG, foundation models or full cosmological parameter fitting.
- Primary population: explicitly defined quality-selected, spectroscopically confirmed galaxies in the DESI Main Survey. Never call this representative of the entire photometric sky or an actual weak-lensing sample.
- Primary shift experiments: controlled resampling from labeled data plus naturally occurring sky/target/depth differences. An optional unlabeled photometric target population requires separate selection documentation and support diagnostics; it cannot provide ground truth.
- Core completion does not require a novel algorithm, journal acceptance, paid cloud, external collaborators or a public backend. Novelty is an empirical hypothesis to verify against the literature, not an established claim.

## 2. Scientific background and hypotheses

Redshift z = (lambda_obs - lambda_emit)/lambda_emit. Spectroscopic redshift (z_spec) is a quality-filtered reference measurement; photometric redshift (photo-z) is inferred from broadband fluxes and can have multimodal uncertainty. Galaxy spectral energy distributions, dust, measurement noise, magnitude limits and survey selection create degeneracies and distribution shifts. Distinguish covariate shift P(X), conditional shift P(z|X), and selection depending on unobserved quantities. Reweighting cannot generally correct conditional shift or lack of overlap.

| ID | Prespecified question/hypothesis | Test |
|---|---|---|
| H1 | Good global point accuracy and marginal coverage can conceal subgroup miscalibration. | Compare global and subgroup coverage, width, CRPS and bias with spatial block CIs. |
| H2 | Selection on observable brightness/color/SNR can bias reconstructed n(z). | Controlled shifted labeled test populations; compare matched training/calibration populations. |
| H3 | Importance weighting or predeclared subgroup calibration may improve reliability under overlap and appropriate assumptions, at a precision/variance cost. | Weighted/unweighted ablations, overlap and ESS diagnostics, held-out evaluation. |
| H4 | Individual accuracy and population-level accuracy need not rank methods identically. | Compare point metrics, density scores, mean redshift and lensing efficiency error across methods. |
| H5 | Mitigation may fail under support gaps or label-dependent selection. | Stress tests and explicit failure reporting; no guarantee of correction. |

Primary endpoints: (1) absolute deviation from nominal 90% marginal interval coverage and subgroup coverage, with width; (2) CRPS for valid predictive distributions; (3) absolute mean-redshift bias and integrated absolute lensing efficiency error on held-out labeled cohorts. Report all endpoints, including unfavorable results; do not pick winners solely on one metric. Treat subgroup comparisons and exploratory analyses as such; predeclare a small set of primary comparisons and uncertainty reporting before opening final test data. No invented acceptance threshold or claimed discovery.

## 3. Reading and novelty gate

Maintain `research/literature_matrix.md` (citation, data, estimand, method, split, metrics, limitations, overlap with proposed work, reproduction plan). Start with:

- Izbicki, Lee & Freeman, selection-biased conditional density estimation: https://arxiv.org/abs/1604.01339
- Freeman et al., unified framework for photo-z densities under selection bias: https://arxiv.org/abs/1703.09242.
- Improving Generalization and Uncertainty Quantification of Photometric Redshift Models: https://doi.org/10.3847/1538-3881/ae2ffe
- Redshift Prediction with Images for Cosmology Using a Bayesian CNN with Conformal Predictions: https://doi.org/10.3847/1538-4357/ad6d5a
- Deep Spectroscopy with DESI for Photometric Redshift Training and Calibration: https://doi.org/10.3847/1538-3881/ae7441
- Hierarchical modeling and statistical calibration for photometric redshifts: https://arxiv.org/abs/1807.01391
- Search NASA ADS and arXiv for photo-z PDF evaluation, probability integral transform, stacked n(z), covariate shift conformal prediction, weighted conformal inference and weak-lensing redshift calibration. Find and verify the primary papers, including an accessible reproducible baseline. Record search terms, dates, inclusion criteria and closest competing studies.

The proposed contribution is the controlled comparison of individual and population reliability under explicitly measured selection shift, including downstream geometric sensitivity, with a low-compute benchmark. Prior literature already studies selection weighting and conformal photo-z; do not claim these methods are new. Phase 0 must narrow or revise the question if close prior work already answers it. Reproduce a published result on its original data/settings when practical; otherwise label the result a method replication on DESI, not an exact paper reproduction.

## 4. Data source and acquisition contract

Pin DESI DR1 (spectroscopy) and Legacy Surveys DR9 (matched photometry) for v1 even if newer releases exist. Authoritative references checked 2026-12-25:

- https://data.desi.lbl.gov/doc/releases/dr1/
- https://data.desi.lbl.gov/doc/access/database/
- https://datalab.noirlab.edu/data/desi
- https://datalab.noirlab.edu/data-explorer?showTable=desi_dr1.zpix
- https://datalab.noirlab.edu/data-explorer?showTable=desi_dr1.photometry
- https://datalab.noirlab.edu/data-explorer?showTable=desi_dr1.target
- https://www.legacysurvey.org/dr9/files/
- https://www.legacysurvey.org/dr9/description/
- https://desidatamodel.readthedocs.io/en/latest/bitmasks.html

Use NOIRLab Astro Data Lab SQL queries or official DESI catalog subsets; anonymous web query/manual CSV import must be supported if a programmatic service requires free registration or is unavailable. Never download full catalogs. Discover actual columns and types using the official schema and a tiny query before constructing the production query. SQL below is a logical template, not tested executable SQL.

```sql
SELECT z.targetid, z.z AS z_spec, z.zwarn, z.spectype,
       z.target_ra, z.target_dec,
       p.flux_g, p.flux_r, p.flux_z, p.flux_w1, p.flux_w2
       -- plus verified inverse variance, transmission, masks, and metadata columns
FROM desi_dr1.zpix AS z
JOIN desi_dr1.photometry AS p ON z.targetid = p.targetid
WHERE z.zcat_primary = TRUE AND z.objtype = 'TGT'
  AND z.zwarn = 0 AND z.spectype = 'GALAXY'
  AND z.survey = 'main'
LIMIT 100;
```

Check field spellings, actual boolean representation, release join cardinality and `survey` semantics before execution. The `LIMIT` is a schema probe only, not a scientific sampling strategy. Primary DESI quality flags are a starting point, not proof of label correctness. Investigate target-class-specific quality cuts (including DELTACHI2 where warranted), sensitivity to cuts, and redshift range; record exact inclusion/exclusion counts. Suggested initial analysis range 0.001 < z_spec <= 1.5, subject to literature/EDA; do not use this true-z cut to pretend deployment knows z. State the resulting restricted estimand. Do not silently truncate predicted probability outside support: define model support and report tail/boundary behavior.

### Canonical schema

| Field group | Canonical fields | Role |
|---|---|---|
| identity | target_id (int64 or exact string), release, photometric object key if available | joins, deduplication, audit only |
| positions | ra_deg, dec_deg, sky_group (HEALPix) | split and diagnostics; not default features |
| label | z_spec, optional z_err | target and diagnostics only |
| spectroscopy metadata | zwarn, deltachi2, spectype, survey, program, primary flag, target bits | quality/selection audit; never model features |
| photometry | flux_{g,r,z,w1,w2}, ivar_{band}, mw_transmission_{band} | feature source; units documented |
| imaging metadata | maskbits, nobs, depth, photsys, morphology where available | QA/subgroups; optional deployment-available ablations |
| provenance | query_id, extraction batch, source URL/release, schema version | audit |

Never coerce identifiers to floating point. Reject unexpected duplicates; examine one-to-many joins and choose documented deterministic records, not arbitrary first rows. Track row counts before/after joins and filters, nulls, invalid coordinates, redshift ranges, target class overlap and photometric-system differences. If a target table join is required, explicitly handle tile and survey cardinality. Decode official DESI bitmasks; target classes can overlap; freeze a documented multi-label or exclusive priority policy. No spectroscopy-derived information in model inputs, including z_err, target selection flags, quality flags, or labels. Target bits may be used only for cohort definition/diagnostics.

### Sampling, lineage, and storage

- Smoke: 100–1,000 rows; pilot: 10–50k; core: 100–200k; optional up to 500k only after profiling.
- Sample across multiple sky blocks and target classes using deterministic, documented queries or sampling within indexed sky partitions. Avoid huge ORDER BY RANDOM() and unbounded queries. Do not treat balanced sampling as survey prevalence; retain inclusion probabilities if known.
- Batch downloads with bounded retries, timeouts, checksums, atomic writes and resumable manifests. Explicitly record SQL, retrieval UTC, source, release, query hash, schema, sampling design, row counts, file hashes and attribution. No credentials in logs or code.
- Raw data immutable; processed data versioned Parquet; use PyArrow/DuckDB for lazy projection and bounded batches. Git-ignore data, caches, model checkpoints and secrets; commit tiny synthetic fixtures only. Provide a manual-import path with equivalent schema and provenance. Do not redistribute survey subsets until reuse terms and acknowledgements are verified.

## 5. Physical preprocessing

For each band, use documented AB-system nanomaggies. With transmission T in (0,1], extinction-corrected flux F_c = F/T and inverse variance ivar_c = ivar*T^2 (treating T as fixed). For positive valid flux, AB magnitude m = 22.5 - 2.5 log10(F_c). SNR = F sqrt(ivar) for valid measurements. Negative flux is physically possible from noise; never silently discard or log it. Preserve signed flux with asinh transform using a train-fitted documented scale, and include missingness/validity indicators. A nonpositive ivar or invalid transmission is a missing/invalid measurement, not high precision. Use fixed documented photometric masks; compare strict vs permissive quality policies. Record dropped objects and reasons. No imputation, scaling, bin threshold, feature selection or learned transform may fit on final test.

Feature sets: F0 optical g/r/z signed flux and uncertainty; F1 adds W1/W2; F2 adds derived valid colors, SNR and optionally imaging-only metadata. Missing WISE is a predeclared subgroup and ablation, not automatically discarded. Position, target labels and survey flags are diagnostic-only in core models. Include raw flux vs colors/uncertainty ablations. Do not assume interchangeable northern and southern photometric systems.

## 6. Experimental design and leakage prevention

- Deduplicate before splitting, including shared imaging IDs when possible. Build HEALPix groups (candidate NSIDE=8 or 16, NESTED, verify group counts and sky coverage). Keep an entire group in one split. Use train/validation/calibration/test proportions approximately 60/15/10/15, adjusted for adequate blocks. Store explicit IDs, hashes, seed and split report. Test remains untouched until protocol freeze. Random object split is a diagnostic baseline only, not the main scientific evaluation.
- Tune hyperparameters on validation only. Fit calibrators only on calibration labels. Test labels used only for final evaluation, not weights, thresholds, or model selection. For target-aware adaptation, use a separately partitioned unlabeled target adaptation sample, never test outcomes; clearly label transductive methods if test covariates are used in a separate analysis.
- Establish common reference test population. Construct controlled shifts by biased training/calibration selection on r magnitude, colors or SNR using documented acceptance probabilities with positivity where intended. Include an unbiased/random control with matched training sample size, moderate/severe shifts, and deliberate support gap stress test. Keep test population fixed across these comparisons. A true-z-dependent selection stress test is permitted only as explicitly labeled simulation of nonignorable selection, not a deployable procedure.
- Natural shifts: north/south PHOTSYS, sky blocks, brightness/SNR and target cohorts (BGS/LRG/ELG where counts permit). Freeze cohort definitions from literature or training quantiles, then apply unchanged. For leave-one-cohort-out tests keep separate adaptation/calibration data only if the method permits it. Report group intersections and counts; do not infer causal effects from natural shifts.
- Optional actual unlabeled photometric population: independently define imaging footprint, galaxy-like criteria and photometric cuts; remove known overlaps where needed; compare covariate support, estimate weights, report ESS. Without representative labels, report diagnostics and estimated n(z) only, not verified accuracy or coverage.
- At least 3 fixed seeds for stochastic models/controlled sampling; use the same split for method comparisons. For final uncertainty, use paired spatial-block bootstrap with fixed seed, initially 200 replicates then 500–1000 if feasible. Report number of independent blocks, instability and small-group limitations; do not treat correlated objects as independent.

## 7. Models and uncertainty methods

Implement adapters exposing `fit`, `predict_point`, optional `predict_distribution`, save/load metadata; no method should pretend to supply a PDF if it only predicts intervals.

| Tier | Model | Purpose |
|---|---|---|
| B0 | median z / simple magnitude-bin estimate | sanity check |
| B1 | kNN on scaled photometric features, empirical neighbor redshift distribution | interpretable baseline |
| B2 | histogram gradient boosting or XGBoost CPU | strong point baseline |
| B3 | quantile gradient boosting (e.g. 0.05,0.16,0.5,0.84,0.95) | interval baseline, handle crossing; not automatically a PDF |
| P1 | compact mixture-density MLP, 3–5 components, positive scales, stable log likelihood | continuous multimodal density |
| P2 optional | discretized redshift probability model, or conditional density method from literature | robust density comparator |

Prefer an explicit normalized redshift grid (e.g. 0–1.5 with ~150 bins initially; validate resolution and support). For continuous mixtures use a normalized truncated distribution or an appropriate bounded transformation, with stable log probability and consistent tails. Output bin probability masses, not density values masquerading as masses. Never construct Gaussian PDFs from conformal interval endpoints and call them calibrated densities. If calibrating a density, use a separately fit monotonic CDF recalibration method with documented assumptions and test normalization. Conformal intervals remain a separate artifact.

Conformal methods: split absolute residual, conformalized quantile regression (CQR), and predeclared subgroup/Mondrian variant if adequate calibration counts. Use finite-sample corrected rank ceil((n+1)*(1-alpha)); handle impossible finite ranks honestly (unbounded interval or abstain). For CQR document signed/nonnegative score convention and crossing/empty interval handling. Marginal coverage requires exchangeability; group coverage only within valid exchangeable groups with sufficient calibration data. No unconditional guarantees under arbitrary shift.

Selection mitigation: estimate density ratios via calibrated source-vs-target classifier on photometric X with class-prior correction; ratio = odds(target|X) * prior(source)/prior(target). Fit using designated adaptation samples, cross-fit where needed, inspect overlap and weight tails. Compare no weights, clipped weights (predeclare candidate caps on validation), and weighted training; report ESS=(sum w)^2/sum(w^2). Weighted conformal is optional only after implementing and verifying the proper test-point mass/infinite-score quantile formulation from the primary paper; estimated/clipped ratios do not imply exact finite-sample guarantees. Include subgroup calibration without weighting as comparison. Support rejection/abstention is a valid result and must report retained fraction and selection effects.

## 8. Metrics and scientific interpretation

Define point residual d=(z_hat-z_spec)/(1+z_spec). Report median bias, mean bias separately if used, NMAD=1.4826*median(|d-median(d)|), RMSE (state raw or normalized), and catastrophic fraction |d|>0.15 (conventional threshold, justify sensitivity). Report coverage at 68/90/95% and widths with subgroup counts and uncertainty; interval score optional. PDFs: CRPS = integral (F(t)-1[t>=z_spec])^2 dt, NLL with documented continuous density or bin mass convention (do not compare inconsistent units), PIT with appropriate randomized discrete PIT for bins, density normalization, sharpness. All metrics on identical eligible test samples or explicitly disclose differences. No point-only model in PDF rankings unless a separately trained valid probabilistic extension is defined.

### Population reconstruction

For the held-out cohort, compare empirical histogram of z_spec, histogram of point predictions and stacked predictive bin masses p_j = (1/N) sum_i p_ij. For weighted populations use identical defined population weights for reference and prediction and normalize by sum weights; no evaluation weights fitted on labels. Fixed bin edges, identical support, bin width handling, sum of masses=1, no hidden smoothing. Report mean redshift bias, Wasserstein-1 distance, integrated absolute difference and optional tomographic bins defined using predicted quantities and frozen cuts (avoid true-z membership leakage). Stacking is an estimator, not guaranteed to recover the population; discuss dependence and selection.

### Weak-lensing geometric sensitivity (not a cosmological measurement)

Use fixed flat Lambda-CDM reference cosmology (proposed H0=70 km/s/Mpc, Omega_m=0.3, document radiation convention; Astropy FlatLambdaCDM). Define comoving radial distance chi(z). For source distribution n(z) normalized over redshift, geometric efficiency g(z_l)= integral from z_l to infinity n(z_s) * [chi(z_s)-chi(z_l)]/chi(z_s) dz_s. In flat geometry this ratio equals D_ls/D_s. For discrete masses, sum bin mass times ratio using bin centers or documented quadrature; handle z_s<=z_l as zero, no division by zero. Use fixed lens redshift grid (e.g. 0.05–0.8 within source support), identical cosmology and integration for reference and predictions. Report signed difference, mean/integrated absolute error, optional relative errors only above predeclared nonzero floor, block bootstrap bands. Verify delta-source analytic case, normalization, monotonic behavior and resolution convergence. Explain this is a simplified efficiency proxy, not shear, full lensing kernel, S8 measurement, or a claim of meeting Rubin/Euclid requirements. No real shear catalog is necessary. Optional extension: propagate into actual lensing kernel or C_ell with independently justified source selection and cosmology library only after core completion.

## 9. Software architecture and reproducibility

Use Python 3.11 or 3.12 after ARM64 dependency smoke tests; uv or venv with committed lockfile; numpy, scipy, pandas or polars, pyarrow, duckdb, scikit-learn, astropy, astropy-healpix, matplotlib, pytest, ruff, optional CPU xgboost and pytorch. Prefer custom small well-tested scientific functions over dependency bloat; use MAPIE only after verifying compatible API and correct method semantics. No paid API or hosted database. CPU is reference backend; MPS optional with explicit fallback and numerical comparison. Do not pin imaginary package versions: resolve compatible versions and lock them.

```text
redshiftlab/
  AGENTS.md                     # condensed guardrails, points to master spec
  README.md  LICENSE  CITATION.cff  pyproject.toml  uv.lock
  docs/                         # scientific concepts, reproducibility guide
  configs/                      # smoke, pilot, core, experiment YAML
  src/redshiftlab/
    data/                       # acquisition, schemas, lineage, quality cuts
    features/                   # physics transforms, split-safe preprocessing
    splits/                     # sky groups, cohort and shift generation
    models/                     # point, quantile, density adapters
    calibration/                # conformal, CDF recalibration, weighting
    evaluation/                 # metrics, block bootstrap, comparisons
    cosmology/                  # n(z), geometric efficiency
    reporting/                  # plots and machine-readable exports
    cli.py
  tests/{unit,integration,science}/
  data/{raw,processed,manifests}/ # large files ignored
  experiments/                  # run plans and manifests, not loose notebooks
  artifacts/                    # local model/results, ignored by default
  research/{protocol.md,literature_matrix.md,decisions.md,limitations.md,phase_tracker.md,ai_log.md}
  paper/                        # manuscript, bibliography, figures
  web/                          # late-stage static scientific explorer
```

CLI contract (planned, implement by phase): `redshiftlab schema`, `fetch`, `validate`, `prepare`, `split`, `train`, `calibrate`, `evaluate`, `population`, `report`, `export-web`, `reproduce` with config/run identifiers. Each command supports dry-run where relevant, clear errors, and local output paths. Configuration specifies release, fields, filters, seed, sample cap, split strategy, feature allowlist, model settings, resource caps and artifact path. Separate train, validation, calibration and evaluation entrypoints; no implicit final-test access during training.

Run artifacts: config snapshot, dataset/split hash, code commit and dirty flag, dependency lock hash, machine/backend, random seed, elapsed time, peak memory when measurable, metrics JSON/Parquet, figures, calibration artifacts and failure log. Save model with trusted local format; never load untrusted pickle. Stable result schema includes run_id, split/cohort, method, metric, units, value, sample/block count, interval and status. Null or failed metrics explicitly flagged; never substitute fake zeros. Reproduction command verifies inputs and rebuilds small results offline after data acquisition.

Testing: synthetic fixtures independent of real data; unit tests for physical transformations, invalid ivar, identifiers, duplicate handling, split disjointness and leakage allowlists; scientific tests for perfect prediction, known biased predictions, normalized PDF/CDF, quantile crossing, finite-sample conformal rank, density-ratio on known synthetic shift, normalized n(z), lensing delta-source and zero foreground efficiency; integration tests run tiny end-to-end pipeline offline. CI on free GitHub Actions only if available, otherwise local tests. Use deterministic seeds where supported and disclose non-determinism. Notebooks exploratory only; final results via CLI/configs.

## 10. Resource and cost policy

No paid cloud, hosting, API, datasets, publication fees, or new hardware. Free accounts optional, never mandatory for the core offline workflow. Aim <=4 GB peak Python process RSS and keep OS headroom; use one or two workers, float32 feature arrays where appropriate, batch inference, Parquet and avoid dense all-object distance matrices. kNN use bounded query batches; bootstrap aggregate sufficient statistics where feasible. Start with smoke dataset and benchmark elapsed time/RSS/disk before scaling. Suggested caps: 5 GB working data/artifacts initially (expand to 10 GB only with user approval and free disk check), 30 min pilot training per model, 2 h individual core run soft cap, 10–20 h total experiment compute initial budget. These are planning limits, not measured performance. Make caps configurable; checkpoint and abort cleanly rather than swapping heavily. No full grid search; modest predetermined hyperparameter sets. Neural MLP ~2–3 hidden layers of 64–128 units, early stopping, batch 128–512 subject to profiling. Free notebook usage optional and must not change required reproducibility. Existing electricity/internet and storage are assumed; no claim of literally zero resource consumption.

## 11. Premium research interface (after scientific validation)

Build a static React/TypeScript/Vite interface with accessible Plotly or equivalent charts, hosted optionally via GitHub Pages. Design: restrained editorial scientific aesthetic, dark/light mode, precise typography, high contrast, responsive, keyboard-accessible controls, informative legends and uncertainty bands. Not a generic SaaS dashboard. No always-on backend. Export small versioned aggregate JSON and bounded anonymized/public-ID examples only after data permissions review. Display dataset version, sample selection, model/run ID, split, cohort counts, units, metric definitions, limitations and provenance on every relevant view.

Pages: Overview (question and evidence status); Survey explorer (sky groups, photometry distributions, selection flow); Model benchmark (point/PDF/interval metrics with CIs and runtime); Calibration lab (coverage vs nominal, PIT, width and subgroups); Shift explorer (overlap, weight distribution, ESS, stress comparison); Population/cosmology (n(z), residuals, lensing efficiency and bootstrap bands); Reproducibility (download figures, manifests, citations, experiment configs, research report). Prefer static real experiment outputs; demo/synthetic mode visibly labeled everywhere and excluded from scientific claims. No invented charts, rankings, real-time model inference or unvalidated parameter sliders. UI acceptance: responsive, no errors, loading/empty states, exact metric agreement with exported results, readable axes and accessible colors. Limit initial bundle and aggregate files; use lazy loading. UI is optional for research completion and cannot block manuscript.

## 12. Phase roadmap and acceptance gates

Timelines assume roughly 12–15 hours/week; 12–16 weeks core target, with 2–4 additional weeks for deeper replication/UI or unforeseen blockers. No deadline promises. Every phase ends with tests, reproducible commands, changed files, actual outputs or explicit missing outputs, limitations, decisions, resource usage, and a phase handoff. Obtain explicit user authorization for the next phase.

| Phase | Scope and deliverables | Gate |
|---|---|---|
| 00 — Research protocol & initialization (week 1) | Inspect repo, establish literature matrix, hypotheses/estimands, primary metrics, split/selection protocol, architecture, AGENTS.md, decision/phase logs. | Research question narrowed; sources verified; no unsupported novelty claim; user reviews protocol. |
| 01 — Scientific scaffold & data probe (weeks 1–2) | Package, lock, CLI, configs, tests; tiny verified SQL/import, schema mapping, provenance. | Offline tests pass; real probe verified or acquisition blocker documented; no bulk downloads. |
| 02 — Dataset & physics pipeline (weeks 2–4) | Reproducible pilot extraction, quality cuts, join audits, feature transforms, EDA and documented sampling. | No unresolved duplicate/leakage issues; units/invalid values tested; resource benchmark recorded. |
| 03 — Splits & selection benchmark (week 4) | Spatial partitions, cohort registry, controlled selection variants and overlap summaries; freeze final test manifests. | Group/object disjointness, sample counts, seed/hash reproducibility; shift mechanisms verified. |
| 04 — Baselines & replication (weeks 5–6) | B0/B1/B2/B3, literature method replication, validation tuning, reference point metrics and runtime. | Baselines beat or explain failures vs naive; no fabricated replication; no final test tuning. |
| 05 — Probabilistic inference (weeks 7–8) | P1 density model, normalized grid, CRPS/NLL/PIT and quantile diagnostics. | Valid densities and numerical tests; validation findings and resource cap met. |
| 06 — Calibration & selection mitigation (weeks 9–10) | Split/CQR/group calibration, density ratios, overlap/ESS, weighted training; synthetic correctness checks. | Separate calibration/adaptation; claims match assumptions; freeze comparisons before final test. |
| 07 — Population & cosmology (weeks 10–11) | n(z) and lensing efficiency module; analytic tests; validation-only integration. | Correct normalized masses, reference/population definitions, convergence and units checked. |
| 08 — Final experiments & analysis (weeks 12–13) | Locked test evaluation, matched controls, seed/block uncertainty, ablations, failure cases, plots. | All prespecified metrics reported; no test-driven changes unless clearly exploratory/new holdout; complete manifests. |
| 09 — Research explorer (weeks 13–15, optional parallel after phase 08) | Static UI, aggregate exports, provenance and accessibility checks. | Real data agreement, synthetic label enforcement, zero-cost deployment optional. |
| 10 — Manuscript & release (weeks 15–16+) | Report, reproducibility audit, citation/acknowledgments, package docs, archival release; outreach material. | Independent clean reproduction; limitations and AI use disclosed; only actual findings stated. |

Do not implement phases out of order unless a documented dependency exception is approved. Phase 00/01 can be small; avoid polishing architecture before validating data access. If time constrained, deliver B0/B1/B2, one density method, one calibration method, one controlled shift, n(z) and lensing proxy before optional extensions.

## 13. Minimum experiment matrix

Freeze exact choices in protocol after pilot. Core comparisons: B0/B1/B2 point; B3 quantile and P1 density; same source/sample budgets; random selection control vs brightness/SNR-biased source vs support-gap stress; optical-only vs optical+WISE; unweighted vs reweighted training; uncalibrated vs global vs group intervals; natural sky/photometric shift. Do not run full Cartesian product: prioritize one primary density model and one interval baseline for mitigation, then selected ablations. Use separate matched reference test for each defined cohort; report metrics per seed plus pooled/paired summaries. Any extra experiments clearly exploratory. Final test is opened once for planned analysis; if changes needed after inspection, record and use new independent test if available, otherwise disclose exploratory status.

Required figures: selection flow and sky split map; magnitude/SNR/color shift and support; z_spec vs z_hat; residual vs magnitude/redshift; coverage/width and PIT; weight/ESS; n(z) reference vs estimates; lensing efficiency and residual bands; accuracy/runtime trade-off. Required tables: sample selection counts, model configs and resources, point/density/interval metrics, cohort and shift metrics, n(z)/lensing metrics, ablations and limitations. Plot labels distinguish measured, simulated-selection and illustrative results.

## 14. Learning and researcher verification

Before claiming competency, researcher should independently explain: redshift and SED degeneracy; flux/magnitude/AB conversion and uncertainty propagation; why target selection biases samples; why spatial split and calibration holdout matter; density vs interval distinction; why conformal coverage needs assumptions; importance-ratio derivation and ESS; n(z) stacking limitations; lensing efficiency derivation and why it is not cosmological parameter inference. Keep short derivations and experiment interpretations in `research/`. Codex may teach and implement, but user validates scientific conclusions. Suggested resources: https://learn.astropy.org/, https://www.astroml.org/, https://www.damtp.cam.ac.uk/user/tong/cosmo.html, https://ui.adsabs.harvard.edu/.

## 15. Publication, dissemination and collaboration

Manuscript structure: abstract, introduction/prior work, survey and sample selection, models and assumptions, experimental protocol, results, geometric sensitivity, limitations, reproducibility, acknowledgments, references. Include null results, sample restriction, spectroscopic label error, unknown selection, sky correlation, overlap and calibration limitations. Use official survey citations and acknowledgment text after checking release instructions. Record AI-assisted code/writing and human checks; no AI authorship or fabricated citations. Candidate zero-fee routes: arXiv (moderation/endorsement may apply), Zenodo archival DOI, Open Journal of Astrophysics if substantive science meets scope, JOSS only if independently useful research software meets requirements. Verify policies at submission. No guaranteed acceptance. Outreach to researchers only with reproducible baseline or findings, specific question, concise abstract and 2–3 figures; no claim of affiliation.

## 16. Risk register and definition of done

| Risk | Mitigation |
|---|---|
| Schema/access mismatch | Tiny probe, official docs, manual import; never fake data access. |
| Selection bias not identifiable | Restricted labeled estimand; controlled shifts; overlap checks; no claim of full-sky accuracy. |
| Leakage or correlated splits | Exact IDs, photometric dedupe, spatial blocks, feature allowlist, locked test. |
| Unreliable spectroscopic labels | Document quality cuts and sensitivity; labels are references, not infallible truth. |
| PDF/interval conflation | Separate outputs and metrics; normalized distributions only. |
| Weight instability | ESS, clipping sensitivity, overlap/abstention, no false guarantees. |
| Weak novelty | Literature gate; narrow empirical question; report negative results. |
| Hardware/time overrun | Pilot, resource caps, limited matrix, CPU baseline, optional modules deferred. |
| UI masks scientific flaws | Build after validation; provenance, real vs synthetic labels. |
| No external validation | Explicitly distinguish internal spatial and natural cohort evaluation from independent-survey validation. |

Core done when real labeled data acquired with provenance; physics transforms and scientific tests pass; spatial and selection benchmark frozen; point and density baselines plus interval calibration evaluated; n(z) and geometric sensitivity computed with uncertainty; prespecified findings/failures reported; clean reproduction succeeds; manuscript-style report and public-ready code exist. Publication and UI are enhancements, not substitutes. If real data access is blocked, synthetic pipeline is only an engineering milestone, not completed science.

## 17. Initial Codex response required

On first reading this document, respond with: (1) repository assessment and detected stack; (2) scientific objective and scope in your own words; (3) hard constraints and leakage safeguards; (4) phase dependency map; (5) assumptions requiring verification, especially source schema and novelty; (6) proposed Phase 00 file changes, without making them; (7) questions only if genuinely blocking. Do not start implementation until the user sends the Phase 00 prompt. For subsequent phases, use the explicit phase prompt and this master specification, report deviations, and stop at the agreed gate.
