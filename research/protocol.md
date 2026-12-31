# RedshiftLab research protocol

Latest status: Phase10 manuscript/release preparation is at author review; see [handoff](../docs/phase10.md) and [gate record](evidence/phase10/final_validation.json). Frozen results/comparisons and the exposed-holdout status remain binding. Automated clean reproduction does not imply independent human scientific validation or public release. Full official acknowledgments and human/publication conditions remain open. Stop at this gate; historical prospective closure statements below describe the original design.

**Version 0.1 — 2026-12-25 — approved by the researcher at Phase 01 authorization.** This remains a prospective protocol, not an external preregistration or a report of results. Pilot-dependent defaults still require their specified verification/freeze gates. Phase03 has now frozen a final-test identity manifest with labels closed; current evidence and the secondary-direction limitation are recorded in the phase tracker. See the [phase tracker](phase_tracker.md) for actual acquisition/implementation status. The [unaltered master](../RedshiftLab_Master_Project_Plan.md) is authoritative. See [decisions](decisions.md), [literature](literature_matrix.md), and [sources](source_register.md) for evidence and open checks.

## 1. Narrowed question and contribution

Within a quality-selected, deduplicated DESI DR1 Main Survey galaxy sample with matched Legacy Surveys DR9 tabular photometry, how do controlled observable-selection shifts change individual interval/density reliability and population/geometric-proxy accuracy? Under overlap, do estimated importance weighting and photometry-defined subgroup calibration improve these outcomes consistently, or introduce trade-offs?

Prior selection-aware density and lensing work and existing photo-z calibration benchmarks substantially overlap the broad proposal (literature L01–L04, L09, L12). The contribution candidate is a transparent DESI-specific, low-compute comparison with explicit failure cases and reproducibility. No new algorithm or first-of-kind scientific connection is claimed. Negative findings are acceptable.

No images, spectra ingestion, LLMs, full cosmological inference, new surveys, required backend, or paid resources enter v1. Optional methods remain optional; they cannot displace the core question without review.

## 2. Population, estimands, and observation limits

The parent analysis frame is the bounded acquired sample after documented Main Survey, spectroscopic type, primary-record, label-quality, photometric QA, coordinate, and identity rules. The initial redshift restriction is `0.001 < z_spec <= 1.5`, pending pilot/literature justification before the Phase 03 freeze. This is a retrospective label-restricted estimand; a real deployment cannot apply that cut to unlabeled galaxies.

The exact target-class quality thresholds, photometric masks, acquisition probabilities, and usable counts are unknown. Phase 01 verifies the live schema; Phase 02 records every join/filter count, class overlap, quality sensitivity, provenance, and resource benchmark. Documentation-level schema corrections are in the source register; the master's SQL is not executable production SQL.

The primary target is the eligible held-out reference cohort from this documented sampling frame. Unless valid acquisition inclusion probabilities are known and a weighted estimand is explicitly frozen, its population summaries describe that sampled cohort. Balanced target/sky sampling is not survey prevalence. Do not claim recovery of the photometric sky, DESI's full target distribution, or an actual weak-lensing source distribution.

For each method, estimate point errors, interval coverage/width, and valid-distribution scores on identical eligible objects. For population estimates compare the empirical reference redshift distribution with point histograms and stacked predictive masses. The geometric endpoint uses that same reference population in a fixed illustrative cosmology.

Natural-shift cohorts have their own declared reference test subsets. Methods compared within a cohort use identical objects, and controlled-source comparisons keep the primary test fixed. Cross-cohort composition changes are not method effects or causal effects. An optional genuinely unlabeled photometric population supplies covariate/support diagnostics and estimated n(z), never verified accuracy or coverage.

## 3. Hypotheses, primary comparisons, and interpretation

| Hypothesis | Planned evidence | Interpretation limit |
|---|---|---|
| H1: global point accuracy/coverage can hide subgroup miscalibration. | Global and frozen subgroup coverage, width, CRPS, bias, and spatial uncertainty. | Marginal calibration is not conditional calibration. Sparse groups may be inconclusive. |
| H2: observable selection can bias reconstructed n(z). | Random-control versus biased-source training/calibration, evaluated on a fixed reference target. | This protocol takes the fixed-test source-selection design as primary; shifted-test variants are separate secondary analyses. |
| H3: weighting or subgroup calibration may help under overlap with variance costs. | Matched unweighted/weighted training and global/group interval comparisons, with overlap, ESS, and width. | No guaranteed correction under arbitrary shift. |
| H4: individual and population rankings need not agree. | Joint reporting of point/interval/density and mean-z/geometric errors for eligible output types. | Do not infer a universal ranking from a few methods/seeds. |
| H5: support gaps or nonignorable selection can defeat mitigation. | Deliberate support-gap stress; optional clearly labeled true-z-selection simulation. | Label-dependent selection is a simulation, not a deployable procedure. |

Primary contrast families, subject to prespecified pilot feasibility amendments:

| ID | Contrast | Methods/settings | Endpoints |
|---|---|---|---|
| C1 | Moderate/severe observable-biased source versus size-matched random source. | P1 density and B3 quantile baseline; same reference test and F1 features. | All applicable primary endpoints, with interval width. |
| C2 | Estimated reweighted versus unweighted training in the moderate overlap-preserving shift. | P1; same source IDs, feature set, tuning allowance, adaptation budget. | CRPS, absolute mean-z bias, geometric integrated absolute error; interval metrics from its native predictive quantiles. |
| C3 | Raw versus global versus photometry-group CQR intervals. | B3, random control and moderate shift; same calibration-label budget. | Absolute 90% coverage deviation and width globally and in primary groups. |
| C4 | Agreement/disagreement between individual and population rankings. | B1 and P1 distributions; B0/B2/B3 contribute point histograms and applicable interval products. | Applicable scores and mean-z/geometric errors; no PDF ranking for interval-only methods. |

These are paired effect estimates, not assertions that mitigation will help. Report signed contrasts, intervals, counts, failures, and resource costs. Do not choose a winner by a single endpoint. No scientific success threshold, minimum improvement, discovery claim, or confirmatory multiplicity-adjusted p-value is prespecified. Additional subgroups, natural shifts, and ablations are explicitly secondary/exploratory unless promoted before test opening with a recorded justification independent of test outcomes.

## 4. Partition and access protocol

Deduplicate exact target IDs and shared imaging IDs before splitting. Resolve ambiguous source records deterministically with an audit, never arbitrary first rows. Exact IDs never pass through floating point.

Use NESTED HEALPix groups, initially compare NSIDE 8 and 16 on development coverage/counts. One group belongs to one role. The source catalog's own HEALPix grouping is not automatically the scientific split resolution. Freeze the chosen partition in Phase 03, including parent IDs, group IDs, hashes, roles, seed, counts, and footprint report. Random-object splitting is a labeled diagnostic baseline only.

The master's approximate 60/15/10/15 allocation is refined to reserve adaptation data **from the training allocation**, not from the final test:

| Role | Approximate parent share | Permitted use |
|---|---:|---|
| Source training pool | 55% | Fit source model/preprocessing; design controlled selections using its covariates; source-domain ratio fitting with cross-fitting as needed. |
| Validation | 15% | Common target-like labeled development population for model settings, weight caps, numerical choices, and bounded comparisons. This labeled target supervision is shared and disclosed. |
| Calibration | 10% | Fit residual/CQR/group calibrators after predictor/settings are fixed. Source-selection variants may select this pool independently using the same frozen mechanism. |
| Final reference test | 15% | Final planned evaluation only in Phase 08. No ratio fitting, thresholds, model selection, or interactive tuning. |
| Target adaptation | 5% | Target-like covariates and domain-membership labels only. Redshift/quality/target metadata remain inaccessible to adaptation fitting. |

Fractions are approximate whole-block targets, not feasible counts already achieved. This 55/15/10/15/5 allocation is a draft clarification (D03); actual block availability can require an amended split before freezing. If it cannot support the required roles, stop and document the blocker rather than borrowing test data.

A development pilot must not later become final test. Designate pilot/development blocks and keep their IDs out of final evaluation eligibility. Automated predeclared label/quality eligibility checks are necessary to define the sample; they do not authorize human EDA or outcome inspection on reserved final candidates. Final-candidate redshift plots, predictions/residuals, and outcome metrics remain closed. Record any unavoidable earlier exposure and exclude exposed objects/blocks or downgrade the affected analysis transparently.

Imputation, scaling, asinh scales, feature selection, and learned transforms fit only on the selected training data. Design quantiles for source selection/group definitions are computed once on the unselected training-pool covariates, then frozen; they are not learned from test or calibration outcomes. Tuning uses validation only. Calibration outcomes are not repeatedly reused to choose methods. A later analysis using test covariates must be separately labeled transductive and cannot replace this primary inductive evaluation.

## 5. Source selection and cohort registry

Controlled experiments select training and calibration sources, keeping reference test/adaptation populations unchanged. Each seed uses independently randomized training/calibration selection with a recorded acceptance function. Random controls match the selected training and calibration sample counts, including any common resource subsampling. Methods within a selected condition share identical IDs. Preserve rejected counts and any known inclusion probabilities.

Draft primary selection variable is extinction-corrected positive-flux r magnitude, computable from F0/F1 photometry. Let `m50` and positive `IQR_m` come from the training-pool covariates, and `t=(m_r-m50)/IQR_m`. Candidate mechanisms to freeze after pilot feasibility review:

| Condition | Draft acceptance probability | Purpose |
|---|---|---|
| Random control | Uniform selection to match each biased source's realized count. | Isolate sample-size cost from selection effects. |
| Moderate brightness shift | `0.25 + 0.75 / (1 + exp(2*t))` | Favor bright galaxies while retaining positive acceptance. |
| Severe brightness shift | `0.05 + 0.95 / (1 + exp(4*t))` | Stronger shift with overlap still intended. |
| Support gap | Zero for valid `m_r > training q75`, one otherwise. | Deliberate failure of positivity. |

These numerical settings are prospective design defaults, not measured shift severities or scientific thresholds. Use stable numerical evaluation later. Nonpositive/invalid r-flux objects form a retained separate validity category with probability one in these draft mechanisms; report that category explicitly. If the training magnitude IQR is zero or counts/support are inadequate, do not silently substitute a different selection. Document and amend before test freeze.

SNR/color selection is a secondary ablation, defined from included optical observables when making a covariate-shift argument. A selection variable missing from the predictor feature set can induce conditional shift relative to that feature set; do not call it pure covariate shift automatically. Artificial acceptance probabilities describe resampling within the available labeled frame, not the survey's unknown spectroscopic selection function. Known acceptance ratios can be diagnostic checks; estimated/clipped ratios remain the primary practical mitigation.

Primary interval subgroups are r-bright/r-faint split at the frozen training-pool median plus an explicit invalid-r category. They form a deployment-available partition. A draft operational minimum of 200 calibration objects per fitted group is a guardrail, not evidence of adequate precision or a scientific acceptance threshold. Below it, flag a global-calibration fallback and report its count/coverage without a group-validity claim. Finite-rank requirements still apply separately at every nominal level. Review group counts/blocks in Phase 03 before adopting this default.

Secondary diagnostic subgroups: missing WISE, PHOTSYS, brightness/SNR strata, and BGS/LRG/ELG target cohorts where counts permit. Target cohorts retain multi-label memberships and report intersections; group totals need not sum to N. Target bits never enter predictors or deployable calibration assignments. True-z bins may diagnose errors only. No calibration rule may require the unknown label of the object being predicted; L03's reviewed procedure illustrates why this distinction matters.

Natural PHOTSYS/sky/cohort shifts are secondary, with direction, labeled-calibration access, adaptation budget, support, and target test IDs fixed before evaluation. A separate target-calibration sensitivity must disclose its extra source of labeled target information. No attribution to photometric system alone is causal, because footprint, depth, selection, and populations may differ.

## 6. Physics and feature protocol

Verify source AB nanomaggy units and uncertainty semantics before transformations. For fixed transmission `T`, use `F_c=F/T`, `ivar_c=ivar*T^2`; positive valid flux permits `m=22.5-2.5*log10(F_c)`. SNR uses signed flux and valid uncertainty. Nonpositive ivar or invalid transmission is missing/invalid, not precise. Document that dust/transmission uncertainty is omitted in this approximation.

Keep negative noisy flux, using a train-fitted asinh scale and validity/missingness indicators. Never discard it solely because logarithms are unavailable. Fixed quality masks and strict/permissive sensitivity policies must precede final evaluation; report exclusions. Check that imputation flags do not accidentally encode forbidden spectroscopy information.

F0: optical g/r/z flux and uncertainties; F1: add W1/W2 with missingness retained; F2: valid derived colors/SNR and optional imaging-only metadata. F1 is the draft main feature set, subject to verified availability; F0/F1 comparison is required. Raw-flux versus derived-feature ablations are bounded, secondary comparisons. PHOTSYS, position, target selection, survey flags, spectroscopic errors/quality, and labels are excluded from core predictor features. Do not assume north/south calibration interchangeability.

## 7. Models, calibration, and weighting

B0 median/magnitude-bin sanity baseline; B1 scaled-feature empirical-neighbor histogram; B2 CPU histogram gradient boosting; B3 quantile gradient boosting; P1 compact 3–5-component mixture-density MLP. P2 is optional. B1 method replication is specified in the literature register; no published number is promised. Pick a modest hyperparameter set on validation, with matching source/sample/tuning budgets across comparisons. Early stopping uses development data only.

For B3, fit quantiles needed for 68/90/95% central intervals, including 0.025/0.975 in addition to the master's illustrative list. Freeze quantile-order repair and report crossing frequency. Quantiles are not automatically a PDF. B1/P1 point predictions use a declared median by default; population means come from their distributions, not the average of medians.

Use split absolute-residual calibration for a point baseline, and CQR/global/group variants for B3. Draft CQR convention is nonnegative score `max(q_lo-z, z-q_hi, 0)` after order repair; label it a conservative variant that cannot shrink intervals. Calibration rank is `ceil((n+1)*(1-alpha))`; a rank beyond n produces an unbounded interval or explicit abstention, never a clipped empirical quantile. Freeze one outcome policy before implementation evaluation. Report coverage and width for all statuses; infinite widths are real outputs, not dropped observations.

Exchangeability assumptions are not established merely by spatial splitting. Group calibration does not guarantee within-group coverage if source/target conditional distributions differ within the group. Empirical spatial evaluation and valid theoretical claims must be kept separate. Marginal interval coverage also does not establish a calibrated density.

Selection mitigation uses a calibrated source-versus-target classifier on allowed photometry and designated adaptation covariates, with effective class-prior correction. If q is calibrated target membership under the classifier's fitting priors, `w(X)=q/(1-q) * pi_source/pi_target`. Cross-fit source weights and retain held-out domain-calibration roles when needed. Never use test labels or test covariates in the primary weight fit. Record weight tails, overlap diagnostics, ESS, clipping, and rejection/retained fractions. Compare no weighting with weighted training, selecting any cap from a small declared candidate set on validation. Estimated ratios and regularization are not exact oracle weights.

Optional weighted conformal requires the primary-paper test-point/infinite-score quantile formulation and independent synthetic correctness checks in its authorized phase (L07). It is not required for core completion. Optional CDF recalibration requires separate fitting, monotonicity/normalization checks, and a real distribution contract; it cannot be synthesized from conformal endpoints.

## 8. Distribution support and scoring contract

Draft restricted support is `[0.001, 1.5]`, matching the proposed eligible-label range rather than silently losing tails. Use approximately 150 equal-width bins initially, with the last bin including the upper endpoint. These support/grid choices must be ratified using development data before freeze. Continuous mixtures must be explicitly normalized on the chosen support with stable probabilities and positive scales. No post-hoc clipping/renormalization of an otherwise unbounded model may be hidden.

Predictive artifacts contain normalized **bin probability masses**, edges, support, and output convention. For a common grid-based scoring representation, interpret masses as a piecewise-uniform density/CDF, with within-bin interpolation stated. Validate normalization and finer-grid convergence; report first/last-bin mass and boundary behavior. Native continuous P1 scores may be additional diagnostics, separately named.

Common NLL is `-log(p_bin/bin_width)` for that representation. Bin-mass NLL and native continuous NLL are separate metrics and never compared as identical units. A zero predicted mass at an observed bin yields infinite NLL; do not add an undocumented epsilon. CRPS uses the full normalized CDF with the actual reference redshift; record integration conventions/resolution. For continuous/piecewise-uniform CDFs use the corresponding PIT; if scoring discretized bin labels, use a separately named randomized discrete PIT with a fixed RNG seed. Do not confuse these products or infer conditional calibration from a uniform marginal PIT.

Outside-support labels cannot be silently discarded by the scorer. Eligibility restrictions, incompatible inputs, and failures must be explicit. Quantile/conformal intervals remain separate from density support: any support intersection or endpoint policy needs a recorded mathematical justification, not display-driven clipping.

## 9. Metrics and population/geometric endpoints

Primary interval metric is `abs(empirical_coverage_90 - 0.90)` globally and for the primary photometric groups, always paired with width, object/block counts, and uncertainty. Also report 68/95% coverage/width. Primary density metric is CRPS for valid distributions. Primary population/geometric metrics are absolute mean-redshift bias and integrated absolute geometric-efficiency error. Report unfavorable results and incompatibility/failure flags.

Point residual is `d=(z_hat-z_spec)/(1+z_spec)`. Report median bias, separately named mean bias if used, NMAD, normalized RMSE by default, and conventional `abs(d)>0.15` catastrophic fraction with a secondary threshold sensitivity. Avoid ambiguous “bias”/“RMSE” labels. Interval scores and NLL/PIT/sharpness are secondary diagnostics. No point-only method is ranked by CRPS/NLL without a separately valid probabilistic extension.

For each held-out cohort, compare empirical reference bin counts normalized to masses, point-prediction histograms, and mean predictive masses. Use identical edges/support and population weights for reference/prediction; default weights are one. No hidden smoothing or label-fitted evaluation weights. Report signed and absolute mean-z bias, W1 distance, and integrated absolute density difference. For equal bins the latter is the sum of absolute mass differences; nonuniform bins need the corresponding density/width accounting. Mean reference redshift uses actual labels; grid-derived predicted means and their discretization error are disclosed and checked. Also report grid-reference mean as a numerical diagnostic.

Stacking is a diagnostic estimator, not guaranteed population recovery (L10). In particular, target-matched conditional distributions differ from arbitrary source-population posterior outputs. A flat marginal PIT or calibrated 90% intervals does not prove accurate n(z).

Use flat Lambda-CDM with `H0=70 km/s/Mpc`, `Om0=0.3`, and explicitly `Tcmb0=0 K` for a simplified matter+Lambda reference with radiation/neutrinos switched off; verify the resolved Astropy behavior later (source D10). This is a convention, not a measured cosmology. No parameter fitting is permitted.

For n(z) normalized over redshift, compute

`g(z_l) = integral_{z_l}^infinity n(z_s) * [chi(z_s)-chi(z_l)]/chi(z_s) dz_s`.

Use mass-weighted sums with zero contribution for `z_s<=z_l`; no division at zero. Do not introduce a distance Jacobian while n is defined per unit redshift. Draft lens grid: 0.05–0.8 in steps of 0.01. Use the same cosmology, grids, kernel, and integration convention for reference and predictions. The primary curve comparison uses reference/predicted masses on the shared grid; direct sums over actual reference redshifts provide a discretization sensitivity check. Validate grid refinement and delta-source/foreground-zero cases in Phase 07.

Report signed residual curves and `integral |g_pred-g_ref| dz_l` as the primary geometric error. The range-normalized mean absolute error is separately named, not conflated with the integral. Relative errors are optional and require a validation-frozen nonzero floor. Record dimensionless efficiency and redshift integration convention/limits in units metadata. Check nonnegative, nonincreasing g for fixed source distribution. This is not shear, the full lensing kernel, S8 inference, or evidence of meeting Rubin/Euclid requirements.

## 10. Uncertainty, seeds, and reporting

Draft split seed: `20261225`. Draft stochastic model/selection seeds: `17, 43, 101`; use paired source/control samples and fixed primary splits across methods. Deterministic models need not be pointlessly refit three times when inputs are identical, but must be evaluated on the three genuinely different selected-source realizations. Record model, selection, and bootstrap RNGs separately.

Report per-seed results and mean paired contrasts, with seed range/spread. The primary paired spatial-block bootstrap resamples held-out sky blocks with replacement using identical draws for all methods and seeds. Recompute each cohort metric/paired contrast within a replicate, then aggregate over the fixed fitted seeds. Begin with 200 replicates and percentile 95% intervals; increase to 500–1000 if feasible under the budget, documenting Monte Carlo instability. Draft bootstrap seed: `271828`.

These bootstrap intervals condition on the fitted models/calibrators/weights and the defined evaluation frame; they do not include full retraining uncertainty, survey-selection uncertainty, or external cosmological variance. Seeds are not independent skies. Do not pool repeated predictions as extra independent galaxies or use an object-iid bootstrap as the main uncertainty. Whole-block resampling retains object weighting for the sampled-cohort estimand; unequal occupancy and sparse cohorts can produce unstable intervals. With fewer than two eligible blocks, no block-bootstrap CI is computable; flag missing rather than manufacture one. More blocks do not automatically establish independence.

All predefined diagnostic groups and outputs are retained in reporting, including null metrics, unbounded intervals, nonoverlap, failed fits, and missing CIs. If a method abstains, show both retained-fraction/selection effects and performance on explicitly common eligible samples. It cannot win by dropping difficult cases invisibly.

Required eventual figures/tables follow master section 13: selection flow/sky map; shift/support; prediction/residuals; coverage/PIT; weights/ESS; n(z); efficiency/residual bands; resource trade-offs; sample/config/metric/cohort/ablation/limitation tables. Figures must distinguish measured data, simulated selection, and illustrative/synthetic checks. No figure exists yet.

## 11. Bounded experiment matrix and resource gate

| Stage | Planned scope | Priority |
|---|---|---|
| Baselines | B0/B1/B2/B3/P1 on random-control F1 with shared splits/source budget. | Core, staged by model phase. |
| Controlled selection | P1/B3 on moderate, severe, and support-gap sources with matched controls. | Primary/failure matrix. |
| Mitigation | P1 unweighted/reweighted moderate shift; B3 raw/global/group CQR on random/moderate; point residual calibration sanity comparison. | Core, no full Cartesian expansion. |
| Features | P1 F0 versus F1 on random/moderate; bounded raw versus derived-feature sensitivity. | Required feature ablation, secondary inference. |
| Natural shift | PHOTSYS/sky target comparison with P1/B3 if valid counts/support permit. | Core descriptive evaluation; exact directions frozen after counts. |
| Additional | Color/SNR selection, true-z selection simulation, strict/permissive QA, target-calibration sensitivity, optional CDF/weighted conformal/P2. | Selected sensitivities or optional; no automatic proliferation. |

Counts, resource caps, and exact fit counts are not measured. Start 100–1,000 rows for smoke, 10–50k pilot, 100–200k core. Up to 500k only after profiling. CPU reference, one or two workers, <=4 GB process RSS aim. Initial working data/artifact cap 5 GB, expansion to 10 GB only with approval/free-disk check. Pilot <=30 minutes/model; two-hour soft cap per core run; initial total experiment compute 10–20 hours. Batch predictions, bounded kNN, lazy Parquet, no dense all-object distance matrices or full grid search.

Before scaling, record wall time, peak RSS where measurable, disk, row/feature counts, and projected total matrix cost. If projected work exceeds budget, reduce optional/secondary cells first and propose a documented core reduction if still necessary. Do not silently erase a required endpoint or spend beyond caps. No model/grid/cosmology benchmark was executed in Phase 00.

## 12. Freeze, amendments, and acceptance

| Freeze point | What becomes fixed | Allowed changes afterwards |
|---|---|---|
| Phase 00 review | Restricted question, claim boundary, roles, primary contrast families, safeguard policy. | Transparent user-reviewed protocol revisions; no automatic next-phase authorization. |
| End Phase 02 / before Phase 03 lock | Verified schema/quality, sampling frame, support, selection formula parameters, feature/candidate grids, cohort rules based on development evidence. | Correctness fixes and feasibility changes logged before test construction/opening. |
| Phase 03 | Pilot exclusions; exact IDs/groups/roles/seed; final test manifest and access policy. | No test-driven redesign; any repartition requires explicit decision, rationale, and exposure audit. |
| End Phase 06, reaffirmed Phase 07 | Actual comparison cells, method configs, calibration/weight policy, primary subgroups, uncertainty and numerical conventions. | Phase 07 may finish validation-only convergence checks. Freeze resulting numerical choices before test opening and record amendments. |
| Phase 08 opening | One planned final analysis campaign over the fixed models/seeds/metrics. | No iterative test-driven tuning. Unexpected problems are logged; revised science needs a genuinely independent holdout or an exploratory label. |

“One opening” means one frozen evaluation campaign, not a ban on deterministic reruns of identical computations for integrity checks. Preserve every protocol version and outcome-exposure history. The decisions log must record date, changed rule, reason/evidence, affected comparisons, test exposure, and researcher review. Never rewrite the master to conceal a deviation.

Phase 00 is ready for review when the question is narrowed against verified prior art, sources and their limits are recorded, the protocol/architecture/guardrails are durable, and unresolved choices have owners/deadlines. The final acceptance condition is researcher review. Phase 01 requires a separate prompt even after acceptance. This protocol contains no scientific findings and makes no claim of passing later-phase tests.

Phase03 campaign05 transport-only amendment (2026-12-28): `phase03_fits05_compressed.json` and immutable `phase03-fits05-compressed-amendment` preserve the4000-row TGT prefix and all parent requests/failures. Lossless gzip/HTTPSkeepalive use no new dependencies; cumulative raw8GiB/archive3GiB/24000attempt caps replace the original physical3GiB/12000 limits, while5GB work storage and the original02:33:09–04:33:09UTC deadline remain fixed. Pilot exclusions, sampling/order/caps, source/QA, role/selection protocols and blinded-label restrictions remain unchanged. Unknown interrupted transfer charged conservatively1MiB. This is acquisition engineering, not permission for Phase04 or fresh outcome inspection.


Latest Phase05 status: the explicitly authorized density/validation stage is complete; see research/phase05_protocol.md and docs/phase05.md. The one-observation CDF roundoff correction is prospective, bounded and no-refit, with old failures preserved. Historical prospective text above remains historical. Final test stays closed and Phase06 needs separate authorization.


Latest Phase06 authorization: the researcher approved Phase05 and requested calibration and selection mitigation only. Follow research/phase06_protocol.md and configs/phase06.json. Calibration labels require the sealed predictor grant, thresholds freeze before assessment, and comparisons freeze before any final-test access. No automatic Phase07.


Latest gate: Phase06 acceptance is complete. The predictor, threshold and final comparison freezes are sealed. See docs/phase06.md for measured results, limitations, exact replay and deferred cells. Historical authorization/stop statements above remain historical. No Phase07 authorization or final-test opening follows automatically.


Latest gate: Phase07 normalized population/geometric diagnostics and validation-only convergence/replay are complete. Original Phase06 comparisons and new numerical choices are frozen. No model/cap/calibration changes or final-test opening occurred. See docs/phase07.md for measured results and finite-grid/uncertainty limitations. Stop; no Phase08 authorization.


Corrected Phase07 gate: final provenance review caught an inherited phase tag in v1. The documented v2 metadata correction preserves all initial artifacts and changes no science choice; all scientific arrays/metrics match exactly. Current acceptance is research/evidence/phase07/validation_v2.json and current run config is configs/phase07_v2.json, with the original scientific protocol plus research/phase07_metadata_repair.md. Final-test data remain closed; stop for review, no Phase08 authorization.
