# Phase 02 dataset and physics protocol addendum

Prepared 2026-12-25 UTC under explicit Phase 02 authorization. The approved [Phase 00 protocol v0.1](protocol.md) and the [master](../RedshiftLab_Master_Project_Plan.md) are preserved. This addendum resolves pilot-dependent implementation choices; researcher review is required at the Phase 02 gate. It does not authorize Phase 03.

## Sampling frame and acquisition

DESI DR1 Data Lab `zpix` Main Survey, bright or dark program, GALAXY, `zcat_primary=true`, joined by exact signed-int64 TARGETID to `photometry` containing Legacy DR9 measurements. The raw acquisition deliberately retains bad ZWARN, low DELTACHI2, and redshifts outside the modeling support, so local selection counts remain auditable. No full spectra, global catalog, target-table join, or core sample is downloaded.

The frozen [plan](../configs/pilot_plan.yaml) starts at 10,000 source rows, 250 per sky/program stratum, one sequential worker. Candidate NESTED NSIDE8 blocks are the unique cells intersecting RA 0,30,...,330 degrees crossed with declination -10,15,40,65 degrees, sorted then shuffled with NumPy default_rng(20261225). Each coarse cell is represented by its contiguous 64 NSIDE64 children. Query bright then dark; sort qualifying source rows by TARGETID and take at most 250 before LEFT JOIN. The outer 2B+1 cap detects multiplicity; any duplicate target or excess join row halts extraction. Stop at the source-row cap, with no replacement for empty/failed strata. The queried blocks, responses, actual SQL, schema/config/plan hashes, ordering, and counts are recorded.

This is a deterministic convenience pilot with unknown inclusion probabilities. It does not estimate survey prevalence or a magnitude-complete/lensing population. Ascending TARGETID can introduce imaging/sky/selection bias. Equal stratum caps alter program and sky proportions. Gateway failures are resumed without skipping their stratum; at most 20 failed source requests are retained, with at most one transport retry per request. Network time is separate from physics time. A verified MATERIALIZED sky-partition CTE may replace the inline query with identical predicates/order/limits; actual per-batch SQL and strategy are frozen and reconstructed offline.

## Quality and identity policy

Every returned source row remains in the raw canonical and physical tables. Invalid measurements become missing values plus flags. Each rejection reason has an overlapping count and a fixed-order selection-flow count. All repeated LS_ID or `(release, brickid, brick_objid)` keys are quarantined as complete groups, even if one member would otherwise pass quality. No first-row deduplication occurs. Join audits are local to queried rows, not a statement of global catalog uniqueness.

Baseline engineering cohort requires a matched valid imaging identity, no ambiguous imaging key, documented DR9 release, finite valid position, Main/GALAXY/primary/ZWARN=0/coadd fiber status=0, `0.001 < z_spec <= 1.5`, positive g/r/z observation counts, and valid optical flux/error/transmission. Negative or zero flux is valid and is not a row rejection.

The reference-quality pilot additionally requires BGS bright/faint membership and DELTACHI2>40, or LRG membership and DELTACHI2>15. BGS_TARGET bits 0/1 and DESI_TARGET bit 0 define these memberships. DESI_TARGET bit 1 records ELG overlap. All membership flags are diagnostic metadata, never predictors. ELG-only objects remain in the baseline audit but cannot enter the secure reference without their published [O II] quality inputs. The verified Data Lab schema lacks those inputs and OBJTYPE, so this is a restricted BGS/LRG pilot reference, not an exact DESI clustering sample or a validated all-class reference. Review this restriction before any core extraction.

PHOTSYS is diagnostic, derived from documented RELEASE: 9010/9012 south, 9011 north. Unknown codes are excluded; no north/south zero-point harmonization is fitted. Permissive MASKBITS exclusions are 1,10,12,13. Strict sensitivity adds 0,2–7,11. WISEMASK_W1/W2 or the corresponding MASKBITS 8/9 invalidate only the affected WISE measurement. Missing WISE never removes an otherwise valid optical reference row. Source definitions and policy choices are distinguished in the [source register](source_register.md).

## Physical feature contract

All fluxes, including WISE, are AB nanomaggies; inverse variances are inverse square nanomaggies. Treat extinction transmission T as fixed. Compute F_c=F/T, ivar_c=ivar*T², sigma_c=1/sqrt(ivar_c), and signed SNR=F sqrt(ivar). Validity requires finite flux, positive finite inverse variance, 0<T<=1, and representable finite derived quantities. Zero/nonpositive inverse variance is invalid, not precise. Overflow/underflow yields a missing flag, never silent clipping. AB magnitude is 22.5−2.5log10(F_c) only for positive valid corrected flux; colors require two valid magnitudes.

The asinh softening per band is the median valid corrected sigma in the explicitly designated fitting rows, in nanomaggies. If no valid fitting error exists, use 1 nanomaggy and record the fallback. Transform corrected flux and error with asinh(value/softening). Missing numerical features are filled by fitting-row medians, or 0 if entirely missing. Center/scale by fitting-row median/IQR after imputation; zero IQR uses scale 1. Missing indicators remain explicit. Final arrays are finite float32; physical tables remain float64. No clipping threshold is learned from evaluation rows.

F0 has optical asinh flux/error plus missing flags (9 columns); F1 adds W1/W2 (15). F2 adds five asinh signed SNRs and four positive-flux colors with color-missing flags (28). Feature arrays contain no target/imaging IDs, redshift/quality labels, coordinates, PHOTSYS, target bits, or program. A separate exact-ID row ledger provides alignment.

Fits accept only role `train` or `pilot_development`, with unique explicit exact IDs and a fit-ID hash. The pilot transform is marked development-only and refuses every core partition role. Its state must be discarded/refitted on designated core training rows in a separately authorized later phase. Validation/calibration/test/adaptation roles cannot fit preprocessing. JSON state avoids untrusted model deserialization.

## Exposure, diagnostics, and freeze boundary

All pilot rows and queried coarse blocks are exposed development data, including empty queried blocks and rejected objects. The exposure manifest and exact target/imaging-key denylist must be consumed before future final-test construction. Earlier live probes contribute their identities and sky positions. A future NSIDE16 split must exclude all children of reserved NSIDE8 cells. No train/validation/calibration/test allocation or final-test manifest exists in this phase.

EDA is limited to pilot selection flow, sky/program/PHOTSYS/class composition, redshift/photometry/SNR distributions, missing/negative measurements, and strict/permissive counts. These are descriptive engineering diagnostics, not a method comparison or support for the research hypotheses. No model, interval, PDF, calibration, population estimator, or cosmology experiment is run.

The gate requires reproducible real pilot provenance and local join/identity audits; analytic unit/invalid-value and fit-role tests; finite aligned features; exposed-data exclusions; measured runtime/RSS/disk; and a researcher-readable handoff. Exact Phase 03 partitions, controlled-selection parameters, target directions, bins/cohorts and model grids still need their own authorized development freeze. Do not infer feasibility of the core model matrix from the cheap physics benchmark. Preserve unfavorable outcomes and all limitations.


## Historical outcome at the first Phase 02 gate

The frozen 10,000-row acquisition stopped at 2,750 rows after its persisted failure cap. One earlier failed source invocation has log-only evidence, so the campaign had 21 observed failed source invocations, 20 with immutable failure bundles. The observed prefix is explicitly partial and is processed for engineering evidence only. No target reduction is silently accepted. Researcher review and a documented acquisition continuation decision remain necessary before the Phase 02 gate can close; Phase 03 is not started. See the handoff for measured counts and limitations.


## Campaign 02 completion record

A separate researcher prompt authorized a bounded continuation preserving the sealed prefix and history. The original plan, config, quality cuts and physical formulas remained fixed. Campaign 02 referenced the 21 parent batches, acquired 7,250 new rows and stopped at exactly 10,000 total. Two new failed source invocations remain separate from the historical failures; all original files are byte-preserved. All full-pilot and offline acceptance checks pass. The [continuation handoff](../docs/phase02_campaign02.md) supplies actual counts, benchmarks and limitations. This completion does not approve a broader reference population or authorize Phase 03.
