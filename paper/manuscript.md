# Photometric-redshift reliability under controlled selection shift: a reproducible DESI DR1 benchmark

Mihir Pandya

Local manuscript and release candidate, version 0.1.0. Prepared for author review; not submitted, peer reviewed or archived with a DOI. Author affiliation and ORCID were not supplied and are omitted. Full official survey acknowledgment insertion and human scientific review remain publication conditions.

## Abstract

Spectroscopic selection can change the relationship between individual photometric-redshift reliability and population reconstruction. We present a reproducible, CPU-reference benchmark within a sampled, quality-selected DESI Main Survey BGS/LRG population with Legacy Surveys DR9 photometry. Whole-sky-block partitions separate training, validation, calibration, adaptation and a final test of 9374 galaxies in 8 blocks. Fixed fits with optical-only and optical-plus-WISE features compare median, nearest-neighbor histogram, boosted point/quantile and truncated-mixture density methods. On the optical-plus-WISE random control, the mixture model has mean common-grid CRPS 0.02537665, versus 0.03872904 for the nearest-neighbor density. Under the executed moderate magnitude-selection shift, previously selected importance weighting changes CRPS by 0.00031778 (conditional paired 95% interval [0.00008975, 0.00057895]) while reducing absolute 90% coverage deviation by -0.00647180 ([-0.00889180, -0.00116560]). Coverage improvement therefore accompanies a density-score cost. Global and magnitude-group interval calibration widen intervals; they do not recalibrate predictive densities. Stacked distributions and a fixed-cosmology geometric-efficiency proxy exhibit further trade-offs, with wide paired intervals for weighting contrasts. The results condition on fixed fits and eight test skies, exclude unperformed severe/support-gap and natural-transfer fits, and do not establish full-sky accuracy, universal debiasing or a cosmological measurement. Exact aggregate tables, provenance and source-aware offline replay support auditability; independent human validation remains outstanding.

## 1. Introduction and relation to prior work

Broadband photometry constrains redshift through spectral-energy-distribution features, dust and measurement uncertainty, with degeneracies that can be multimodal. A small point residual, nominal marginal interval coverage and an accurate redshift distribution are distinct properties. A model can meet one diagnostic while failing another. Spectroscopic labels are also selected reference measurements rather than an unbiased sample of a photometric sky.

Selection-aware conditional-density estimation and downstream lensing diagnostics were already studied by Izbicki, Lee and Freeman [1]. Freeman, Izbicki and Lee [2] explicitly connect estimator assessment to covariate-shift assumptions. RedshiftLab's nearest-neighbor histogram baseline replicates a method from that literature on different DESI inputs and partitions; it does not reproduce an original SDSS/DEEP2 numerical result. Probabilistic-photo-z benchmarks already compare individual and ensemble metrics [3]. We therefore make no claim of a new estimator, first selection correction or first connection to lensing.

Conformalized quantile regression [4] supplies finite-sample intervals under its assumptions. Covariate-shift conformal theory [5] requires additional weighting conditions; estimated/clipped training weights do not transfer those guarantees to this study. Prior conformal photo-z work with images [6] and composite-training/generalization studies [7] further constrain novelty. Our simple photometry-defined groups are distinct from local conditional-density reshaping such as LADaR/Cal-PIT [8], which is not implemented here. Hierarchical photometric/redshift modeling [9] is another established alternative, outside this benchmark.

The DESI color-redshift calibration study DC3R2 [10] and DESI-Deep work [11] address spectroscopic completeness and the information required for faint-source calibration. Their populations, observations and inference goals differ from our restricted Main Survey BGS/LRG frame. Their existence also prevents describing this work as a comprehensive first DESI photo-z calibration study. This manuscript is a dataset-specific empirical benchmark of executed controlled comparisons. The focused literature update and reading limits are documented with the release; it is not a systematic review or proof of novelty.

## 2. Data, estimand and immutable lineage

### 2.1. Survey source and bounded sample

The pinned sources are DESI Data Release 1 [12] and matched Legacy Imaging Surveys DR9 photometry [13]. We use the official DR1/iron/v1 redshift catalog and the Ironv1.1 observed-targets DR9 photometry supplement. Initial Data Lab access, successful pilot acquisition, later service failures, official-route investigations and the final range-based extraction all remain in the archive. Failed access is a recorded campaign outcome, not evidence that the survey itself was unavailable generally.

The fresh frame contains 100,000 source rows acquired within documented, bounded sky/program intervals. Exact TARGETID ordering/caps precede the photometry LEFT JOIN and automated QA. After identity/spatial quarantine there are 95,959 candidates; 59,951 form the eligible labeled reference across the frozen roles. These are acquisition/design counts, not survey prevalence estimates. Unknown acquisition probabilities and the deterministic source cap limit population interpretation. No full global catalog was downloaded. All pilot-exposed objects, imaging identities and their excluded sky cells remain quarantined.

The reference uses Main Survey primary galaxy targets, TGT objects, zero redshift warnings, fixed imaging policies and 0.001 < z_spec <= 1.5. Target-class quality rules retain the documented BGS/LRG reference, including DELTACHI2 thresholds >40 for BGS and >15 for LRG, with target-mask overlaps handled by the frozen policy [14]. ELG-only reference selection is not silently substituted without the needed line-SNR quality information. These cuts are not a proof that every spectrum is correct or an assertion of equivalence to DESI clustering selections. Predicted support and the true-redshift eligibility restriction must not be mistaken for a deployable true-z selection.

### 2.2. Restricted scientific target

The estimand is performance on the sampled, quality-selected labeled BGS/LRG reference, with uniform evaluation weights. It is not accuracy on the complete photometric sky, an unlabeled target catalog, the DESI prevalence distribution or an actual weak-lensing source sample. Spectroscopic errors, selection on unobserved properties, blending, missing counterparts and photometric-system differences are possible systematics. We do not infer causal effects from PHOTSYS subgroup differences.

### 2.3. Physical features and spatial partitions

AB-system fluxes are in nanomaggies. Fixed transmission T gives extinction-corrected F_c = F/T and ivar_c = ivar*T^2. Valid positive flux gives m_AB = 22.5 - 2.5 log10(F_c). Signed/noisy fluxes remain available through train-fitted asinh transforms and explicit validity/missingness indicators; invalid inverse variance is not high precision. Dust-map, band-covariance and zero-point uncertainties are not propagated. WISE fluxes in these catalogs already use the AB convention.

F0 uses optical g/r/z signed flux/uncertainty information; F1 adds W1/W2. Every model fits its preprocessing on its own selected training source. No pilot-fitted state is reused. Spectroscopic quantities, target flags, positions, PHOTSYS and identity values are diagnostics/alignment only. F2 and image-based models remain outside the executed matrix.

Entire NESTED HEALPix NSIDE8 groups stay in one role. Allocation precedes the final quality eligibility decision, preventing redshift-quality outcomes from choosing splits. The additional adaptation role uses covariates only. The resulting eligible counts differ from nominal design fractions because groups and QA are retained as realized.

Table 1. Eligible frozen role counts and occupied sky groups. These role counts describe one immutable split. Model seeds do not produce new skies or multiply these counts.

| Role | Objects | Sky blocks |
| --- | --- | --- |
| train | 32564 | 29 |
| validation | 9017 | 8 |
| calibration | 5719 | 5 |
| test | 9374 | 8 |
| adaptation | 3277 | 3 |

![Figure 1. Frozen sampled selection flow and sky-block assignment. Reused from the accepted Phase08 report; excluded/invalid positions do not become plotted galaxies. Counts refer to the restricted reference, not survey coverage.](figures/selection_and_spatial_context.png)

## 3. Experimental design and methods

### 3.1. Controlled shifts and frozen comparisons

Observable corrected-r selection affects source training and, where specified, calibration; validation/test/adaptation references remain fixed. The moderate acceptance probability is 0.25 + 0.75*sigmoid[-2*(m_r - m50)/IQR], using the unselected training pool's frozen median/IQR. Invalid magnitudes have the declared probability one, rather than being silently dropped. Per-seed random controls match each selected-source sample size. Seeds 17, 43 and 101 control source/model realizations on the same partition.

Four comparison families are retained: C1 moderate source versus its matched random control; C2 weighted versus unweighted moderate P1; C3 raw/global/group B3 intervals; C4 random-control P1 versus B1 densities. All raw/5/20 ratio-cap variants remain available. Optical-only versus optical-plus-WISE is a paired feature ablation. The selected weighted alias is the pre-test validation choice, not a distinct fitted model or a test-promoted winner.

Severe and support-gap selection mechanisms/IDs exist, but their fitted comparisons were deferred in earlier accepted gates. The natural South-to-North registry has no North validation objects and only one North adaptation block. It cannot supply the proposed target-domain validation experiment. PHOTSYS subgroup tables below do not repair or replace it. No direction reversal, new split, cap choice or cohort was introduced after the final holdout was opened.

![Figure 2. Frozen source-selection magnitude diagnostics. Moderate/severe/support-gap curves are construction diagnostics; their presence does not imply all corresponding models were fitted. Unavailable SNR/color histograms are disclosed rather than reconstructed from catalogs.](figures/frozen_selection_design.png)

### 3.2. Prediction models

B0 predicts the selected-source median redshift. B1 uses k=64 neighbors after selected-source preprocessing, returns normalized redshift-bin counts and a piecewise-uniform median, and tunes its prescribed histogram risk over k in {32,64}. It is a nearest-neighbor histogram method replication [1]. B2 is a histogram gradient-boosted point model. B3 predicts seven quantiles at .025, .05, .16, .5, .84, .95 and .975; raw crossing is recorded before ascending rearrangement. B2/B3 selected 31 leaves from {15,31}, with 80 iterations, learning rate .08, minimum leaf20 and L2=1. B2's validation criterion is normalized RMSE; B3 uses mean raw pinball loss. No point-only or quantile-only model is treated as a PDF.

P1 is a compact mixture-density network in the established MDN family [15], with two 64-unit hidden layers and five truncated-normal components on [0.001,1.5]. Component locations are bounded and scales lie in [.005,.5]. Softmax mixture weights sum to one. For component k, f_k(z|X) = phi((z-mu_k)/sigma_k) / [sigma_k*(Phi(beta_k)-Phi(alpha_k))], with alpha_k=(a-mu_k)/sigma_k and beta_k=(b-mu_k)/sigma_k. The log likelihood includes the truncation normalization; truncation is an explicit model assumption. A five-component mixture is not a count of physical galaxy populations or guaranteed density modes.

P1 uses Adam, learning rate .001, batch256, at most80 epochs, patience10, minimum improvement .0001, gradient norm5 and L2=1e-5. Three/five-component candidates were development choices; the frozen selected architecture is five components. Native likelihood and common-grid density/bin-mass scores remain separate. Integration produces normalized 150-bin masses, with 300/600-bin numerical sensitivity retained. Finite differences and independent SciPy truncated-normal comparisons validate the implementation; they are engineering/scientific-function tests, not external-survey validation.

### 3.3. Importance weighting and overlap

Let D=1 denote target adaptation and D=0 selected source. Bayes' rule gives r(X)=p_t(X)/p_s(X) = odds(D=1|X)*pi_s/pi_t [5]. Classifier fitting and independent Platt calibration use balanced effective priors (.5,.5), so the saved prior correction is one. Applying an additional raw row-count factor would be incorrect. Three rotations assign whole blocks to classifier fitting, probability calibration and held-out diagnostics; each source weight excludes its sky block from both fitted classifier stages.

The photometric representation is fitted on the selected source before these rotations. Thus exclusion is conditional on that shared representation, not a full fold-refit of preprocessing. Only three adaptation blocks constrain overlap/calibration diagnostics. Probability calibration can fail across skies, and Brier/log loss combine discrimination and calibration. Diagnostic AUC/ESS cannot prove conditional invariance or identify selection on unobserved variables.

Weights are v_i=min(r_i,c), or r_i for the raw case, followed by one global normalization w_i=v_i/mean(v). The MDN objective is the mean globally weighted negative log likelihood plus the unchanged regularizer. The minibatch loss does not renormalize by that minibatch's weight sum. Candidate caps are raw,5 and20, selected using validation CRPS before calibration/final assessment. ESS=(sum v_i)^2/sum(v_i^2) measures concentration. Estimated weights cannot create missing support; arbitrary conditional shift invalidates a general correction claim.

![Figure 3. Frozen weight-tail and ESS diagnostics. Quantities refer to source training and separate adaptation covariates, not a fitted final-test selection function. Every candidate cap is retained; the selected cap is a pre-test choice.](figures/frozen_training_weights.png)

### 3.4. Separate interval calibration

B2 receives split absolute-residual intervals. B3 receives global or frozen magnitude-group CQR at 68/90/95%, using calibration labels only after the predictor freeze. The CQR score is s_i=max(q_lo-z_i,z_i-q_hi,0), a nonnegative, nonshrinking variant of the signed formulation [4]. The corrected rank is ceil((n+1)*coverage); an unattainable rank yields honest unbounded intervals. Endpoints are not intersected with model support.

Groups use deployment-available corrected-r magnitude and a predeclared minimum200 calibration rows; sparse groups fall back explicitly to the frozen global threshold. All thresholds freeze before validation assessment. Independent nominal levels can be nonnested although each interval has ordered endpoints. The archived audit reports 895 summed row/record instances of nonnesting across validation records; this is neither 895 independent galaxies nor a final-test repair. Group fallback and shifted spatial samples do not imply unconditional exchangeable coverage. CQR alters neither a predictive density nor its point location.

### 3.5. Test opening and uncertainty

The executed final campaign froze prospective source, comparisons, calibrators, numerical conventions and analysis before opening final covariates. All 57 primary model outputs and 15 interval outputs were sealed before one aligned test-redshift read. The final holdout is now exposed. Default loaders remain closed, but that does not restore blindness. No model/ratio/calibrator fit, cap selection or scientific repair followed exposure.

Primary endpoints are absolute deviation from nominal90% coverage with width, CRPS for valid densities, absolute mean-redshift bias and integrated absolute geometric-efficiency error. Paired spatial-block bootstrap summaries use200 fixed draws with seed271828. Each nonlinear metric is computed per seed/replicate before averaging across the three fits. Absolute deviation of mean coverage is not generally the mean absolute coverage deviation. All comparisons use identical eligible objects and uniform evaluation weights. Intervals condition on the frozen fitted states and observed skies; no retraining, unknown-selection or cosmic-variance uncertainty is added. Eight skies, multiple endpoints and bootstrap Monte Carlo resolution limit interpretation. We report no p-values or general hypothesis-confirmation claim.

## 4. Individual prediction and interval results

The following fit means use one common final test. Point residuals are d=(z_hat-z_spec)/(1+z_spec); NMAD uses1.4826 times the median absolute centered d. Both normalized and raw-redshift RMSE, mean and median bias, and strict catastrophic thresholds |d|>.15 and>.10 are retained in the exact supplements. CRPS integrates the squared common-grid CDF discrepancy in redshift units. Named continuous-density, bin-mass and native-mixture NLL conventions must not be mixed as if their units were identical.

Table 2. All F1 fit-mean families on the same 9,374 objects/eight blocks. Values are rounded for reading; full-precision per-seed/cohort metrics, conditional intervals and status flags are supplied as CSV/JSON. NA means the output does not supply that metric. The P1_selected row is an alias of the frozen cap choice, not an additional fit. Coverage and widths are fractions and redshift units; AbsDev90 is the saved mean per-seed absolute deviation.

| F1 method/source | nRMSE | CRPS | Cov90 | Width90 | AbsDev90 |
| --- | --- | --- | --- | --- | --- |
| control / B0 / raw | 0.155311 | NA | NA | NA | NA |
| control / B1 / raw | 0.055288 | 0.038729 | 0.921023 | 0.238109 | 0.021023 |
| control / B2 / raw | 0.047347 | NA | NA | NA | NA |
| control / B2 / absolute | NA | NA | 0.898691 | 0.194426 | 0.002190 |
| control / B3 / raw | 0.048756 | NA | 0.882476 | 0.197844 | 0.017524 |
| control / B3 / global | NA | NA | 0.899225 | 0.205972 | 0.006166 |
| control / B3 / group | NA | NA | 0.900647 | 0.208587 | 0.004672 |
| control / P1 / raw | 0.040476 | 0.025377 | 0.906159 | 0.147126 | 0.008975 |
| moderate / P1_none / raw | 0.042125 | 0.026483 | 0.908933 | 0.156069 | 0.008933 |
| moderate / P1_raw / raw | 0.043156 | 0.027902 | 0.908399 | 0.165883 | 0.008399 |
| moderate / P1_cap5 / raw | 0.041843 | 0.026801 | 0.902461 | 0.155204 | 0.002461 |
| moderate / P1_selected / raw | 0.041843 | 0.026801 | 0.902461 | 0.155204 | 0.002461 |
| moderate / P1_cap20 / raw | 0.042702 | 0.027274 | 0.903848 | 0.159759 | 0.008300 |
| moderate / B3 / raw | 0.049312 | NA | 0.875364 | 0.200355 | 0.024636 |
| moderate / B3 / global | NA | NA | 0.892113 | 0.208438 | 0.007887 |
| moderate / B3 / group | NA | NA | 0.896238 | 0.213269 | 0.003762 |

### 4.1. Executed moderate shift and density comparison

Random-control P1 CRPS is 0.02537665, compared with B1's 0.03872904. The P1-minus-B1 CRPS contrast is -0.01335238 ([-0.01391551, -0.01284437]). Moderate unweighted P1 CRPS is 0.02648335; its contrast against the matched random control is 0.00110669 ([0.00075599, 0.00137652]). These conditional paired differences describe the executed brightness-selection construction, not every spectroscopic selection mechanism.

B1 assigns zero mass to the observed redshift bin for 1,115-1,292 test objects per physical fit. Mean common-density/bin-mass NLL is therefore infinite. No epsilon, object deletion or display-time replacement converts it to a finite result. All30 P1 physical density fits have no observed zero-mass rows. Native continuous PIT, within-bin continuous PIT and randomized bin-label PIT remain distinct saved diagnostics. A PIT histogram alone does not validate conditional calibration.

![Figure 4. Reused final-test redshift-prediction diagnostics. This is diagnostic use of the once-opened reference and is not a new tuning operation.](figures/redshift_predictions.png)

![Figure 5. Reused residual diagnostics versus observed magnitude and reference redshift. True-z axes are assessment diagnostics, not deployable features or calibration groups.](figures/residual_diagnostics.png)

### 4.2. Weighting and interval-calibration trade-offs

Previously selected weighting gives F1 moderate P1 CRPS 0.02680113, changing CRPS by 0.00031778 with paired95% interval [0.00008975, 0.00057895]. At the same time, the absolute90% coverage-deviation contrast is -0.00647180 ([-0.00889180, -0.00116560]). Weighting worsens CRPS in five of six feature/seed cells. We retain the selected cap and all nonselected caps; no test-based winner is promoted.

For moderate F1 B3, raw/global/group mean90% coverage is 0.87536448/0.89211294/0.89623782, with widths 0.20035493/0.20843829/0.21326898. Calibration moves the overall marginal diagnostic closer to nominal while widening intervals. This observation is compatible with conservative interval expansion and does not establish arbitrary-shift or subgroup guarantees. Interval endpoints are not used to invent a calibrated PDF.

![Figure 6. Saved raw/global/group coverage and width diagnostics, with their original model/cohort context. Both endpoints must be considered; CQR supplies intervals only.](figures/coverage_and_width.png)

![Figure 7. Saved PIT conventions for valid density outputs. Continuous common-grid, randomized bin-label and native continuous conventions have separate meanings and counting diagnostics.](figures/pit_conventions.png)

### 4.3. Features and subgroup evidence

Random-control P1 F0 CRPS is 0.03255149, versus F1's 0.02537665. This paired feature comparison uses the same source budgets and frozen test population. It does not establish a universal gain from WISE, especially for the missing-WISE subgroup. All subgroup counts and original metric/interval statuses are included in the exact supplements. The two empty predeclared categories stay explicit.

Table 3. Frozen final-test cohorts. North has two blocks; its 2,000 galaxies do not create 2,000 independent spatial replicates. The South subgroup is not an independent external survey. Counts are not multiplied by three model seeds.

| Frozen test cohort | Objects | Sky blocks |
| --- | --- | --- |
| all | 9374 | 8 |
| magnitude_group:r_bright | 4701 | 8 |
| magnitude_group:r_faint | 4673 | 8 |
| magnitude_group:invalid_r | 0 | 0 |
| missing_wise:False | 9123 | 8 |
| missing_wise:True | 251 | 8 |
| photsys:N | 2000 | 2 |
| photsys:S | 7374 | 6 |
| photsys:unknown | 0 | 0 |

Table 4. F1 random-control P1 subgroup diagnostics, with rounding and explicit empty values. Conditional intervals and every other model/cohort are in the supplements. These contrasts are descriptive under limited skies and multiple endpoints, not proof of uniform conditional coverage.

| Test cohort | N | Blocks | CRPS | Cov90 | Width90 |
| --- | --- | --- | --- | --- | --- |
| all | 9374 | 8 | 0.025377 | 0.906159 | 0.147126 |
| magnitude_group:r_bright | 4701 | 8 | 0.018441 | 0.910799 | 0.108186 |
| magnitude_group:r_faint | 4673 | 8 | 0.032354 | 0.901491 | 0.186300 |
| magnitude_group:invalid_r | 0 | 0 | NA | NA | NA |
| missing_wise:False | 9123 | 8 | 0.024996 | 0.906208 | 0.145019 |
| missing_wise:True | 251 | 8 | 0.039220 | 0.904382 | 0.223708 |
| photsys:N | 2000 | 2 | 0.023131 | 0.902167 | 0.135536 |
| photsys:S | 7374 | 6 | 0.025986 | 0.907242 | 0.150270 |
| photsys:unknown | 0 | 0 | NA | NA | NA |

## 5. Population reconstruction and geometric sensitivity

### 5.1. Normalized distributions and the reference

For each held-out cohort, the reference is the empirical z_spec histogram on the same support and fixed150 bins. Point estimates form a separate histogram. A valid density stack has p_j=(1/N)*sum_i p_ij, with n(z)=p_j/bin_width inside each bin and no hidden smoothing. Prediction and reference both use identical uniform population weights. Stacking is a diagnostic estimator; arbitrary source posteriors do not generally recover a target population [16]. Conditional densities consistent with the target are a different object, so we do not claim every possible stack must fail.

The saved mean-redshift/Wasserstein metrics refer to the piecewise-uniform representation. Direct object means and grid/direct sensitivities are separately retained. A point histogram's g curve is not the exact delta-source curve of its underlying points. Interval calibration cannot fix these distributions without a separately fitted density procedure.

### 5.2. A fixed background geometric proxy

In the fixed flat reference cosmology, chi(z) is the comoving radial distance [17]. We use H0=70 km/s/Mpc, Omega_m=.3 and Tcmb0=0 K, explicitly disabling radiation in Astropy's FlatLambdaCDM [18]. The dimensionless efficiency is g(z_l)=integral n(z_s)*[1-chi(z_l)/chi(z_s)] dz_s for z_s>z_l, with zero foreground contribution. In flat geometry the ratio equals D_ls/D_s; subtracting individual angular-diameter distances would be wrong. This is not shear, the full lensing kernel, S8 inference or a survey-accuracy requirement.

Primary source resolution is150 bins over [.001,1.5]; source refinements300/600 and lens steps .01/.005/.0025 remain fixed sensitivities. The lens range is .05-.8. Foreground-aware Gauss-Legendre integration uses order8 with order16 verification, not an output-driven new grid choice. Integrated absolute g error integrates |g_pred-g_ref| over lens redshift. Pointwise curve bands and paired scalar contrast intervals are distinct.

Table 5. All F1 population fit-mean families, keeping point histograms and density stacks separate. Abs mean-z bias and W1 are in redshift; the final column integrates a dimensionless efficiency residual over lens redshift. Full per-seed/cohort/source-resolution diagnostics and conditional intervals are retained in the supplements. The selected alias does not add independent evidence.

| F1 method/source/representation | Abs mean-z bias | W1 | Int abs g error |
| --- | --- | --- | --- |
| control / B0 / point | 0.071087 | 0.176905 | 0.045681 |
| control / B1 / point | 0.004051 | 0.021697 | 0.006198 |
| control / B1 / density | 0.000753 | 0.007798 | 0.002431 |
| control / B2 / point | 0.000865 | 0.012569 | 0.003358 |
| control / B3 / point | 0.002288 | 0.013153 | 0.003121 |
| control / P1 / point | 0.002115 | 0.006197 | 0.001319 |
| control / P1 / density | 0.000394 | 0.003648 | 0.000744 |
| moderate / P1_none / point | 0.001531 | 0.007488 | 0.001977 |
| moderate / P1_none / density | 0.001038 | 0.003859 | 0.000954 |
| moderate / P1_raw / point | 0.001281 | 0.009224 | 0.002089 |
| moderate / P1_raw / density | 0.002295 | 0.005214 | 0.001045 |
| moderate / P1_cap5 / point | 0.001882 | 0.006843 | 0.001384 |
| moderate / P1_selected / point | 0.001882 | 0.006843 | 0.001384 |
| moderate / P1_cap5 / density | 0.002344 | 0.004383 | 0.001007 |
| moderate / P1_selected / density | 0.002344 | 0.004383 | 0.001007 |
| moderate / P1_cap20 / point | 0.001954 | 0.007109 | 0.001354 |
| moderate / P1_cap20 / density | 0.002780 | 0.005312 | 0.001166 |
| moderate / B3 / point | 0.003052 | 0.013893 | 0.003294 |

### 5.3. Observed downstream trade-offs

For F1 random-control density stacks, P1/B1 absolute mean-z biases are 0.00039446/0.00075318 and integrated absolute g errors are 0.00074381/0.00243095. The P1-minus-B1 geometric contrast is -0.00168713 ([-0.00273656, -0.00049714]); the absolute mean-z contrast has a paired interval crossing zero. Individual and population scores must therefore be inspected jointly rather than collapsed into a winner label.

F1 selected/unweighted moderate P1 absolute mean-z biases are 0.00234428/0.00103801. Their contrast is 0.00130627 ([-0.00053263, 0.00164226]); the geometric-error contrast is 0.00005269 ([-0.00035677, 0.00056925]). Both paired intervals cross zero. The coverage-deviation improvement does not demonstrate downstream population improvement, and point estimates alone would overstate the precision of these contrasts.

![Figure 8. Saved reference and reconstructed redshift populations, geometric efficiencies and residual bands. Curves use the frozen representation/cosmology; no cosmological parameters were fitted. Bands are conditional pointwise summaries, not simultaneous confidence bands or a cosmic-variance model.](figures/population_and_geometry.png)

![Figure 9. Saved individual-versus-population endpoint comparisons. The figure is a diagnostic of multiple criteria, not a score-selected ranking or additional experiment.](figures/individual_population_tradeoffs.png)

### 5.4. Numerical adequacy and remaining discretization

The accepted audit records maximum mass-sum error 1.22e-15 and order8/order16 kernel difference 1.62e-14. These establish internal normalization/quadrature accuracy for the fixed representation, not negligible error for every astrophysical target. The primary-grid/direct-reference g difference reaches 0.00055133. Maximum source-grid refinement g change is 0.00825487, dominated by point-histogram quantization; the maximum lens-integral refinement change is 0.00003020. Those retained sensitivities prevent claiming resolution independence. Optional tomography and relative geometric errors above a chosen floor remain deferred.

## 6. Interpretation, hypotheses and limitations

H1 asks whether global diagnostics can conceal subgroup behavior; the full subgroup tables preserve that question without a blanket conditional-calibration claim. H2 is assessed for the executed moderate observable-selection construction on a fixed labeled reference; it is not a study of arbitrary color/SNR or unobserved selection. H3 shows a trade-off: selected weighting improves one marginal interval endpoint while worsening CRPS, and calibrated intervals widen. H4 motivates direct population/geometric assessment because an individual metric does not determine every downstream ordering. H5's severe/support-gap fitted tests were not executed, so they are not confirmed failures or successful corrections. The natural-transfer experiment is also unperformed.

External validity is limited by unknown acquisition probabilities, capped/ranked sky/program sampling, BGS/LRG quality selection, label availability/error, matching/blending, dust approximations and support assumptions. Reweighting cannot in general fix conditional shift or absent overlap. Training-fold exclusion in the ratio model is conditional on shared preprocessing. Only three adaptation blocks and eight test blocks, including two North blocks, restrict uncertainty and stability. The bootstrap omits fitting/selection uncertainty and is not a p-value construction. Reuse of validation for model and cap choices remains explicit.

F0/F1, all recorded weight variants, all calibration states, every nominal level, all nine cohorts, infinite outcomes and empty categories remain in the fixed comparison registry. The completed matrix does not imply the master's aspirational severe/gap/natural-transfer, F2, weighted-conformal/CDF-recalibration, hierarchical, tomography or cosmological-inference extensions were run. These are deferred comparisons or optional methods, not unfavorable results that disappeared. No claim of new statistical guarantees, full-sky representativeness, meeting Rubin/Euclid requirements or measuring cosmology is warranted.

## 7. Reproducibility, resources and data availability

The original final evaluation used one CPU thread on the ARM64 laptop reference environment, Python3.12.9, and frozen package locks. It took 124.51 seconds with 538836992 bytes peak process RSS, including the registered evaluation/analysis workload. This is not a training or production-serving benchmark. Fixed-fit inference timings are included separately. Laptop electricity, storage and internet are real resources even though no paid service was required.

![Figure 10. Saved full-test inference runtime and accuracy context. Timings are for inference over the common final test, not training, tuning or a public backend.](figures/inference_runtime_accuracy.png)

The scientific result source has SHA2565e5c28ae4fba13b1c6cf92c1b48474b96ba4aed2650f60a000178c2870cfed1f, corresponding to the later verified source checkpoint e818d620b9983f7fd976c3710df1f7abfc7b44bd. Original manifests retain their actual earlier dirty-commit metadata; the checkpoint is not substituted retrospectively. The final run manifest is f0a0e67de9ca40d484577cdd81151c921711d0de0268d83f6616071ab16350d7. Phase09's aggregate manifest and release-candidate source hashes identify later presentation/package work separately.

The local Phase10 audit installs locked dependencies into a fresh offline environment, checks a source-only candidate independently of the workspace editable install, and uses the exact original scientific source for cached no-fit numerical replay. The audit receipts state what actually passed, its runtime/RSS, read boundaries and any failure. This is automated clean-environment reproduction by the same assistant; independent human review, fresh external acquisition and a full retraining campaign are not claimed. A software wheel alone cannot reconstruct the original survey/model archive.

All manuscript result numbers are bound to saved aggregate records by the claim ledger; displayed rounding is separate from exact JSON/CSV values/statuses. The editable template and deterministic table generator enable checking without rerunning an experiment. Reused figures retain original hashes. The source package contains code, tests, locks, protocols, documentation and bounded aggregate reporting material; raw survey tables, individual examples, model states, sealed row-level caches, credentials and large preservation inventories remain local. A distinct local reviewer supplement carries bounded aggregates. Source/dataset reuse terms remain separate.

The source repository is https://github.com/Axinion/redshiftLab. Its prior public checkpoint does not imply this local manuscript/release candidate was pushed or published. No archival DOI, journal acceptance, affiliation, outreach recipient or external endorsement is invented. Author-review release instructions and metadata drafts are included; public posting/submission is a separate action.

## 8. Conclusions

Within this restricted DESI DR1/Legacy DR9 labeled benchmark, an executed moderate observable-selection shift degrades the chosen density score relative to a matched control. Previously selected weighting brings marginal90% coverage deviation closer to nominal while increasing CRPS. Global/group interval calibration widens intervals and does not recalibrate densities. Population and fixed-cosmology geometric diagnostics show additional trade-offs and uncertainty, so one improved endpoint is insufficient evidence for downstream reliability. The reproducible contribution is an explicitly bounded comparison with negative outcomes, status-preserving supplements and immutable provenance. Unperformed stress/natural-transfer experiments and independent external validation remain open.

## Acknowledgments and author-review condition

This work uses public DESI DR1 spectroscopy and Legacy Surveys DR9 photometry and credits their collaborations, observing facilities, pipelines and supporting institutions [12,13]. The applicable official acknowledgment requirements are linked in the release attribution register. The author must insert and review the full current official DESI and Legacy Surveys scientific-publication statements before submission or public distribution. This paraphrased draft credit is not represented as compliance with a required verbatim statement. No survey collaboration membership, funding award to this author or institutional affiliation is implied.

The software relies on the Python scientific ecosystem, including NumPy, SciPy, pandas, PyArrow, DuckDB, scikit-learn, Astropy/astropy-healpix, Matplotlib and PyYAML; exact versions and third-party license metadata are recorded in the release audit. React/TypeScript/Vite and their notices support the optional static explorer. The code license selected by the author is MIT; survey and third-party rights are not relicensed.

## AI use and human verification

Codex assisted with software implementation, tests, literature/source checks, experiment orchestration, manuscript drafting and release preparation. It is not an author. The named researcher supplied phase approvals, author metadata and the MIT choice. The archive distinguishes automated checks from unperformed human verification. Independent human review of physical assumptions, statistical interpretation, cited works, survey acknowledgments and public-release suitability has not been recorded. The researcher should be able to explain and defend those choices before submission. No external collaborator, human replication, AI-independent scientific validation or peer review is claimed.

## References

[1] Izbicki, R.; Lee, A. B.; Freeman, P. E. (2016). Photo-z Estimation: An Example of Nonparametric Conditional Density Estimation under Selection Bias.  [arXiv:1604.01339v1](https://arxiv.org/abs/1604.01339). Inspected preprint; method replication on DESI, not original-data reproduction.

[2] Freeman, P. E.; Izbicki, R.; Lee, A. B. (2017). A Unified Framework for Constructing, Tuning and Assessing Photometric Redshift Density Estimates in a Selection Bias Setting. MNRAS 468, 4556. [10.1093/mnras/stx764](https://arxiv.org/abs/1703.09242). 

[3] Schmidt, S. J.; Malz, A. I.; et al. (2020). Evaluation of probabilistic photometric redshift estimation approaches for The Rubin Observatory Legacy Survey of Space and Time (LSST).  [10.1093/mnras/staa2799](https://arxiv.org/abs/2001.03621). Version2 revised2021; original benchmark not rerun.

[4] Romano, Y.; Patterson, E.; Candes, E. J. (2019). Conformalized Quantile Regression.  [arXiv:1905.03222](https://arxiv.org/abs/1905.03222). 

[5] Tibshirani, R. J.; Barber, R. F.; Candes, E. J.; Ramdas, A. (2019). Conformal Prediction Under Covariate Shift.  [arXiv:1904.06019v3](https://arxiv.org/abs/1904.06019). Inspected revision2020; weighted conformal is not implemented here.

[6] Jones, E.; et al. (2024). Redshift Prediction with Images for Cosmology Using a Bayesian Convolutional Neural Network with Conformal Predictions. ApJ 974, 159. [10.3847/1538-4357/ad6d5a](https://iopscience.iop.org/article/10.3847/1538-4357/ad6d5a). 

[7] Soriano, J.; Do, T.; Saikrishnan, S.; Seenivasan, V.; Boscoe, B.; Singal, J.; Jones, E. (2026). Improving Generalization and Uncertainty Quantification of Photometric Redshift Models.  [arXiv:2601.17222](https://arxiv.org/abs/2601.17222). 

[8] Dey, B.; Zhao, D.; Andrews, B. H.; Newman, J. A.; Izbicki, R.; Lee, A. B. (2025). Towards Instance-Wise Calibration: Local Amortized Diagnostics and Reshaping of Conditional Densities (LADaR).  [arXiv:2205.14568v8](https://arxiv.org/abs/2205.14568). Preprint originally2022; cited version8 revised2025. Metadata/abstract context only.

[9] Leistedt, B.; Hogg, D. W.; Wechsler, R. H.; DeRose, J. (2019). Hierarchical modeling and statistical calibration for photometric redshifts.  [10.3847/1538-4357/ab2d29](https://arxiv.org/abs/1807.01391). Preprint2018; hierarchical implementation not reproduced.

[10] McCullough, J.; Gruen, D.; Amon, A.; et al. (2024). DESI Complete Calibration of the Color-Redshift Relation (DC3R2): Results from early DESI data. MNRAS 531, 2582-2602. [10.1093/mnras/stae1316](https://arxiv.org/abs/2309.13109). Metadata/abstract contextual comparison; no DC3R2 data acquired.

[11] Dey, B.; Newman, J. A.; Zhang, T.; et al. (2026). Deep Spectroscopy with DESI for Photometric Redshift Training and Calibration.  [arXiv:2604.06143](https://arxiv.org/abs/2604.06143). Metadata/abstract context; no spectra or DESI-Deep sample used.

[12] DESI Collaboration; Abdul Karim, M.; et al. (2026). Data Release 1 of the Dark Energy Spectroscopic Instrument. AJ 171, 285. [10.3847/1538-3881/ae4c43](https://arxiv.org/abs/2503.14745). Original preprint2025; release documentation/publisher record verify2026 publication.

[13] Dey, A.; Schlegel, D. J.; Lang, D.; et al. (2019). Overview of the DESI Legacy Imaging Surveys.  [10.3847/1538-3881/ab089d](https://arxiv.org/abs/1804.08657). 

[14] Krolewski, A.; Yu, J.; Ross, A. J.; et al. (2025). Impact and mitigation of spectroscopic systematics on DESI DR1 clustering measurements.  [arXiv:2405.17208v2](https://arxiv.org/abs/2405.17208). Preprint2024, cited revision2025; selected quality-cut methods checked in Phase02.

[15] Bishop, C. (1994). Mixture Density Networks. Technical report NCRG/94/004. [Primary record](https://www.microsoft.com/en-us/research/publication/mixture-density-networks/). Primary metadata/framework, not original experiment reproduction.

[16] Malz, A. I. (2021). How not to obtain the redshift distribution from probabilistic redshift estimates: Under what conditions is it not inappropriate to estimate the redshift distribution N(z) by stacking photo-z PDFs?. Physical Review D 103, 083502. [10.1103/PhysRevD.103.083502](https://arxiv.org/abs/2101.04675). 

[17] Hogg, D. W. (1999). Distance measures in cosmology.  [astro-ph/9905116v4](https://arxiv.org/abs/astro-ph/9905116). Version4 revised2000; selected flat-distance definitions.

[18] Astropy Collaboration; Price-Whelan, A. M.; et al. (2022). The Astropy Project: Sustaining and Growing a Community-oriented Open-source Project and the Latest Major Release (v5.0) of the Core Package. ApJ 935, 167. [10.3847/1538-4357/ac7c74](https://iopscience.iop.org/article/10.3847/1538-4357/ac7c74). The actual installed core version is8.0.3, separately locked.
