# Calibration and selection mitigation conventions

These are the implemented Phase06 methods. The exact settings and separation policy are in [the prospective protocol](../research/phase06_protocol.md); measured outputs belong in [the handoff](phase06.md). These are replications and development comparisons, not new statistical guarantees.

For a domain indicator D=1 for target adaptation and D=0 for selected training source, Bayes' rule gives

\[
\frac{p_t(X)}{p_s(X)}=\frac{P(D=1\mid X)}{P(D=0\mid X)}\frac{\pi_s}{\pi_t}.
\]

Both classifier fitting and its independent Platt logistic fit give equal total weight to each domain class. Thus their effective priors are(.5,.5), even though the observed row counts differ. The saved correction equals1. Applying a further source/target row-count multiplier would be incorrect after balancing. Inference exponentiates calibrated logits without probability epsilon clipping; invalid/nonfinite ratios raise. New-object inference averages three ratios, while each source-training weight uses only the rotation excluding that object's entire block from classifier and Platt fitting.

The whole-block roles rotate among classifier fit, domain probability calibration and held-out evaluation. The shared predictor preprocessor is fixed using all selected-source training covariates before these rotations, as declared prospectively. Thus group exclusion applies to classifier and Platt fitting conditional on that representation; the complete preprocessing pipeline is not independently refitted within each fold. No held-out redshift is used by the ratio procedure. This does not create new sky blocks. There are only three adaptation blocks, and classifier calibration might fail across them. Log loss and Brier score reflect discrimination as well as calibration; reliability plots and fold counts are descriptive. The group splitter is diagnostic infrastructure, never a position input to the predictor. The ratio derivation is consistent with [Tibshirani et al. (2019), section2](https://proceedings.neurips.cc/paper_files/paper/2019/file/8fb21ee7a2207526da55a679f0332de2-Paper.pdf); the independence requirement for fitted probability calibration is also described in [the scikit-learn documentation](https://scikit-learn.org/stable/modules/calibration.html).

Given estimated source ratios r_i and optional cap c, first compute v_i=min(r_i,c), or v_i=r_i without a cap. Then normalize once: w_i=v_i/mean(v). The MDN training objective is

\[
L(\theta)=\frac1n\sum_i w_i[-\log p_\theta(z_i\mid X_i)]+
\frac{\lambda}{2}\sum_{j=0}^2\|W_j\|_F^2.
\]

A minibatch gradient uses its mean of the globally normalized weighted losses. It never divides by that minibatch's weight sum. Weighting leaves the parameter initialization, optimizer, regularization and native validation stopping rule fixed. The cap is selected among the prespecified raw/5/20 candidates by common-grid validation CRPS; the unweighted result and every cap remain reported. ESS=(sum v)^2/sum(v²) measures concentration, not bias correction or proof of support. A known artificial selection probability describes only that construction, not the unknown cross-sky survey selection function.

For B3 CQR, sort the seven predicted quantiles independently for each object before choosing68/90/95% endpoints. Fit nonnegative scores s_i=max(q_lo−z_i,z_i−q_hi,0) on calibration labels only. Use k=ceil((n+1)coverage), computed in integer percentage arithmetic, and the k-th score. The interval is[q_lo−s_(k),q_hi+s_(k)]. The nonnegative convention prevents shrinkage and empty intervals; it is conservative relative to signed-score CQR. An unattainable rank gives the whole real line, with infinite width retained and a null-plus-status summary. Never replace k with n or intersect with redshift support.

Global CQR uses all selected calibration rows. Group CQR uses the frozen observed-r magnitude group and a minimum200 rows, otherwise the saved global threshold with explicit fallback counts. Empty invalid-r groups remain empty; no group coverage claim follows from fallback. B2 split calibration instead uses absolute point residuals and the same corrected ranks. All15 calibrator states hold all three levels. Separate-level CQR does not guarantee that the68% interval is contained in the90% interval or that90% is contained in95%; the geometry audit reports nonnested rows without changing any threshold or endpoint. Each individual interval still has ordered endpoints. Calibration thresholds are separate from probability densities; no PDF is synthesized from interval endpoints. The finite-rank and exchangeability conditions follow [Romano, Patterson and Candes (2019), Algorithm1 and Theorem1](https://papers.neurips.cc/paper_files/paper/2019/file/5103c3584b063c431bd1268e9b5e76fb-Paper.pdf).

Prediction choices freeze before calibration redshifts open. All thresholds freeze before Stage B validation assessment. The original final-test covariates/outcomes and adaptation redshifts remain closed. Default label loaders are unchanged; a purpose-scoped grant checks the immutable predictor and benchmark hashes. This is audited workflow control, not an adversarial security boundary against arbitrary Python code or direct access to local raw files.

Spatial separation, selection effects, conditional shift and reuse of validation for model/cap selection invalidate unconditional exchangeability claims. Report all coverage/width results and subgroup/block counts without retuning thresholds. Paired block bootstraps average per-object contributions over the three fits first, retaining9017 unique objects/eight blocks. They condition on fitted models/ratios/calibrators, omit their fitting uncertainty and are unstable with so few blocks. Weighted conformal and density-CDF recalibration are optional, unimplemented extensions here; no ordinary weighted quantile is passed off as weighted conformal. Support gaps cannot be recovered using finite weights.
