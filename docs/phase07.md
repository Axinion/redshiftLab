# Phase07 — population and geometric sensitivity handoff

**Phase07 acceptance checks pass; stopped for researcher review. Phase08 has not started.**

The researcher approved Phase06 and explicitly authorized this phase. The unchanged master,
frozen splits/comparisons, all pilot exclusions and failure history remain binding.
Only validation label values were read. No model/ratio/calibrator fit, cap reselection,
new dataset, runtime dependency change, final-test access, Git publication or parameter
inference occurred. These are development diagnostics, not final scientific findings.

## Implemented scope and statistical population

[The plan](../configs/phase07_v2.json), [prospective protocol](../research/phase07_protocol.md)
and `data/raw/phase07-metadata-repair-freeze` preceded the real engineering profile.
[Method conventions](population_geometry.md) describe the exact output contracts,
distance formula, weights, integration and uncertainty.
[Source verification](../research/evidence/phase07/sources.json) records selected primary
sections, metadata and installed Astropy checks, with explicit reading limits.

All estimators use the same 9017 validation objects/eight NSIDE8 sky blocks, F1/F0 and
seeds17/43/101. Population weights are one; training density-ratio weights are never
applied as evaluation-population weights. The estimand is the restricted sampled
Main-quality BGS/LRG reference, not survey prevalence or a photometric/lensing population.

There are 93 estimator artifacts: 36 valid density stacks and 57 point histograms.
They reuse accepted random-control B0/B1/B2/B3 points and B1/P1 distributions, all four
moderate P1 weighting variants, and the three moderate F1 B3 medians. Every seed,
predeclared subgroup, empty category and cap remains reported. Selected-weighted C2
continues to use the Phase06 cap choices; no population metric selected a replacement.

CQR changes interval endpoints only. No PDF, new median, calibrated n(z) or geometric
improvement is fabricated from those intervals. Severe/support-gap fitted comparisons
and the unsupported South-to-North direction remain deferred. This phase does not
complete the entire project experiment matrix.

## Numerical definitions and checks

Primary support is [0.001,1.5], with150 common source bins and the upper endpoint
included. Reference/point histograms and mean predicted bin masses use the same edges
and denominator. Density is mass/bin width; no hidden smoothing, clipping or mass
renormalization. Mean bias uses actual reference-redshift means and grid-derived
predicted means, with reference-grid and actual-point quantization reported separately.
W1 exactly integrates the within-bin linear CDF difference, including sign crossings.
Density IAD is sum|mass differences|. Point methods receive population metrics, not
individual PDF scores.

Astropy FlatLambdaCDM uses H0=70 km/s/Mpc, Om0=.3 and explicit Tcmb0=0 K.
Resolved Ok0=Ogamma0=Onu0=0, Ode0=.7 and m_nu=None are verified and saved with the
installed version. Comoving distance is in Mpc; efficiency g is dimensionless.
Flat D_ls/D_s=(chi_s-chi_l)/chi_s for background sources, zero otherwise. No redshift
distance Jacobian enters n(z)dz. Each source bin is split at the lens before8-point
Gauss–Legendre integration. Reference and prediction use the identical kernel.
The lens grid .05–.8 in .01 steps has a separately named integrated absolute error
and range-normalized absolute error; sign-crossing linear interpolation is explicit.

All estimators retain source150/300/600 and lens-step .01/.005/.0025 sensitivities.
P1 is reevaluated from the unchanged native model; B1 refinement subdivides its
existing uniform bins and does not add neighbor information. Direct reference-redshift
sums and positive within-bin kernel-span bounds expose discretization. Primary grids
were not changed after inspecting results.

| Numerical check | Measured value |
|---|---:|
| Maximum mass-sum error | 1.11e-15 |
| Maximum8-versus16 kernel difference | 1.62e-14 |
| Largest reference-grid/direct g difference | 0.000370381 |
| Largest .01-to-.0025 lens-integral change | 3.00301e-05 |

Density-stack maximum g changes are8.58e-5 for150→300 and2.16e-5 for300→600.
Point-histogram maxima are .00825 and .00405, respectively, driven by B0 quantization.
Do not describe point-histogram geometric ranks as insensitive to binning or infer
precision below these sensitivities. The bound checks pass, but finite-grid error is
not universally negligible. All endpoint changes and reference discretization are
retained in [source](../artifacts/phase07-review-v2/source_resolution.csv) and
[lens](../artifacts/phase07-review-v2/lens_resolution.csv) tables.

The original synthetic broad-bin check found1.16e-8 eight-versus-sixteen order error.
Its log/test and `phase07-wide-bin-check-failure` are preserved. Arbitrary broad bins
have no fixed-order1e-10 guarantee: higher16/32-order and independent integration
checks cover them, while declared narrow grids pass8/16 checks. No data-derived
method change or relaxed production tolerance followed.

## Measured validation endpoints

The table averages each nonlinear metric over the three fitted seeds. It is not the
metric of an averaged distribution and does not triple the independent sample size.
Lower values are better; no single endpoint defines a winning method.

| Features / source / density | Absolute mean-z bias | W1 | Integrated absolute g error |
|---|---:|---:|---:|
| F1 / random B1 | 0.001569 | 0.009146 | 0.002893 |
| F1 / random P1 | 0.001225 | 0.003437 | 0.000783 |
| F1 / moderate P1 none | 0.001360 | 0.004185 | 0.000978 |
| F1 / moderate P1 selected | 0.001940 | 0.004082 | 0.000922 |
| F0 / random B1 | 0.004116 | 0.010758 | 0.003275 |
| F0 / random P1 | 0.000979 | 0.004687 | 0.001181 |
| F0 / moderate P1 none | 0.001232 | 0.004213 | 0.001027 |
| F0 / moderate P1 selected | 0.002243 | 0.005458 | 0.001512 |

| Selected weighted minus unweighted, C2 | g integral difference | Paired95% interval |
|---|---:|---|
| F1 | -0.000056 | [-0.000349, 0.000527] |
| F0 | 0.000484 | [-0.000078, 0.000855] |

Weighting shows mixed population trade-offs. The F1 geometric point estimate improves
slightly while mean-z bias worsens; F0 selected weighting worsens the reported population
point estimates. Both paired geometric intervals include zero. Individual CRPS, population
bias and geometry need not order variants identically. These descriptive development
results do not confirm H1–H5 or establish successful debiasing. Cap20/raw outcomes remain
visible even when they look better on another endpoint; C2 remains the frozen choice.

[All per-seed/group metrics](../artifacts/phase07-review-v2/metrics.csv),
[individual/population join](../artifacts/phase07-review-v2/individual_population_metrics.csv)
and [full seed-mean/paired summaries](../artifacts/phase07-review-v2/summary.json)
retain all endpoints, counts, intervals and deferred cases.

![Validation population distributions](../artifacts/phase07-review-v2/population_nz.png)

![Point versus stack](../artifacts/phase07-review-v2/point_and_stack.png)

![Geometric efficiency and paired residual bands](../artifacts/phase07-review-v2/geometric_efficiency.png)

## Uncertainty and scientific limits

Two hundred whole-block replicates, seed271828, pair methods/seeds within each cohort.
Each nonlinear metric is recomputed per seed before averaging; curve bands average
paired curves. Bands are pointwise95%, not simultaneous. Cohort resampling conditions
on its occupied blocks. Fewer than two blocks gives no CI; empty groups have explicit
null metrics. These intervals condition on fitted models/ratios/calibrators and omit
their fitting and unknown survey-selection uncertainty. Validation selected models and
caps earlier, eight blocks are few, and spatial separation does not establish independence.

Spectroscopic quality cuts do not eliminate reference-label error; it is not propagated.

Stacking has no guaranteed population recovery, conditional/selection shifts remain,
and calibrated intervals do not imply calibrated densities or n(z). This is a simplified
fixed-background geometric-efficiency proxy, not shear, the full lensing kernel, S8,
cosmological parameter inference or compliance with survey accuracy requirements.
Tomography, relative errors, natural-direction repair and deferred fitted comparisons
need their own authorized prospective decisions; no additional scope is implied.

## Acceptance, resources and reproducibility

Final provenance review found that v1 inherited a Phase06 manifest tag from the
shared sealing helper. Its scientific results were unchanged, but the initial acceptance
recipe missed that metadata field. Preserve v1, its first report/package/acceptance,
original source freeze and `phase07-phase-tag-failure`. The corrected v2 explicitly
sets Phase07 and adds full/profile regression assertions and rejection of bad tags.
[The repair protocol](../research/phase07_metadata_repair.md) changed no science choice.
All 15,057 scientific arrays and metric JSONs match v1.
Both generations remain under the cumulative output/time allowance; the original
validation.json is retained and validation_v2.json is the current acceptance evidence.

All136 offline tests pass. Full replay verifies93 estimator artifacts, their block
statistics, metrics, curves, nonlinear bootstrap and paired summaries without fitting.
Analytic tests cover weights/normalization, perfect and biased population shapes,
CDF crossings, delta sources, foreground zero, units/radiation, H0 cancellation,
independent distance quadrature, angular-distance ratios and geometric bin bounds.
Synthetic full/profile integrations forbid model/ratio/calibrator fitting and nonvalidation
value reads. The one real validation-label read per execution/replay is audited.

All 71,428 inventoried historical files
are byte-identical; the master also matches its original Downloads copy. Exact Phase06
model/calibrator/comparison hashes and all split/group/pilot exclusions are preserved.
The source snapshot records the dirty repository state honestly; nothing was committed
or pushed. Runtime dependencies and the lock are unchanged.

Profile: 27.82s / 317,849,600bytes peak RSS.
Full run: 94.00s / 701,857,792bytes peak RSS.
One CPU thread, no network requests; below7200s/run,1800s/cell,4GB RSS,
200MB new phase output and5GB working-storage caps. Final packaging/storage checks
are recorded in [final evidence](../research/evidence/phase07/final_validation.json).

Run from the repository root with the locked local archive:

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 LOKY_MAX_CPU_COUNT=1
export REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib XDG_CACHE_HOME=.cache
.venv/bin/python -m pytest -q
.venv/bin/ruff check src tests research/evidence/phase07
.venv/bin/python -m redshiftlab population --config configs/phase07_v2.json --dry-run
.venv/bin/python -m redshiftlab reproduce --bundle artifacts/phase07-population-v2
.venv/bin/python research/evidence/phase07/validate.py
```

Reproduction recomputes diagnostics, not models. Do not rerun execute against existing
immutable IDs. A source clone supports synthetic tests; real replay requires the local
benchmark and pinned earlier model/data/provenance artifacts. Test evaluation still
rejects access. An explicit new run needs a new prospective ID within authorized scope.

Source SHA256: `f6976535a8e1d5791f6d1efb1dc93d980c7b72f64055b4c710c8392d53d91aeb`.
Dirty base commit: `91f04f054bbf734a53c5f5fc13a081fe27d2df7d`.

| Immutable checkpoint | Manifest SHA256 |
|---|---|
| Population run | `457c2f83a8629f5e9212d6e3fb72e29c892784e86289a98085b29f18f9e87c02` |
| Numerical freeze | `19f7b29f77f66d9a728644e7be2f50db791910329fdb3e061f894002056b58ea` |
| Unchanged Phase06 comparison | `1250c5ee1df29955b25a272208399c442ab174adda1c67b53df0ab8d13dad329` |

Implemented files are `src/redshiftlab/cosmology/`, population CLI/replay routing,
mathematical and synthetic integration tests, configs/protocol/context and report/evidence
scripts. Model fitting/calibration implementation and prior files are not rewritten.
[Acceptance evidence](../research/evidence/phase07/validation_v2.json) and
[experiment registry](../experiments/phase07_population.json) identify the reviewable output.

**Stop at Phase07 acceptance. Await separate explicit Phase08 authorization.**
