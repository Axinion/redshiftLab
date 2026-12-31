# Unsent researcher-feedback draft

Subject: Feedback on limited-sky uncertainty in a reproducible DESI photo-z selection benchmark

Hello,

I am preparing RedshiftLab, a small CPU-reference benchmark of photometric-redshift uncertainty and population reconstruction within a sampled DESI DR1 BGS/LRG reference with Legacy DR9 photometry. The fixed final test contains9,374 objects in eight sky blocks. Previously selected weighting improves marginal90% coverage deviation while worsening CRPS; the population/geometric contrasts retain wide paired intervals. Severe/support-gap and natural-transfer fits remain deferred, and this is not a lensing-source calibration or cosmological measurement.

My specific question is how best to communicate conditional paired-block uncertainty when only eight final skies and three adaptation blocks are available, particularly when the density-ratio representation was fixed before the classifier/Platt rotations. Would you regard the current fixed-fit interval presentation as adequate for a bounded descriptive benchmark, or recommend a more restricted claim?

The local review package contains reproducible source, exact aggregate tables, a claim ledger and an automated exact-source cached replay. I am seeking methodological feedback, not claiming independent human validation. The following original measured figures summarize the issue:

- Frozen training-weight/ESS diagnostics: `paper/figures/frozen_training_weights.png`.
- Population and fixed-cosmology geometric residuals: `paper/figures/population_and_geometry.png`.
- Individual/population endpoint comparisons: `paper/figures/individual_population_tradeoffs.png`.

Mihir Pandya

This draft has no selected recipient and has not been sent. No affiliation, endorsement, public release URL or DOI is implied. Complete survey acknowledgments and public sharing review before sending data-derived attachments.
