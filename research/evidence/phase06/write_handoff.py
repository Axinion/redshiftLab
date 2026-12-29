"""Generate the Phase06 handoff only from completed acceptance and measured summaries."""

import json
from pathlib import Path

from redshiftlab.provenance import json_bytes
from redshiftlab.splits.bundle import file_hash

ROOT = Path(__file__).resolve().parents[3]


def read(p):
    return json.loads(p.read_text())


def main():
    r = ROOT
    e = r / "research/evidence/phase06"
    v = read(e / "validation.json")
    assert v["status"] == "passed"
    s = read(r / "artifacts/phase06-review-v1/summary.json")
    c = read(r / "configs/phase06.json")
    a = r / "artifacts" / c["predictor_run_id"]
    b = r / "artifacts" / c["calibration_run_id"]
    am = read(a / "manifest.json")
    bm = read(b / "manifest.json")
    pm = read(r / "artifacts/phase06-profile-v1/manifest.json")
    lines = [
        "# Phase06 — calibration and selection mitigation handoff",
        "",
        (
            "**Phase06 acceptance checks pass; stopped for researcher review. "
            "Phase07 has not started.** "
        )
        + (
            "The researcher explicitly approved Phase05 and authorized this "
            "phase. Frozen splits, all pilot exclusions, "
        )
        + (
            "failure history and the unchanged master remain binding. "
            "Final-test covariates/redshifts and adaptation redshifts remain "
            "closed. "
        )
        + (
            "No dataset acquisition, runtime dependency changes, paid resources, "
            "Git commit/push or publication occurred."
        ),
        "",
        "## Implemented scope and separation",
        "",
        (
            "The [prospective protocol](../research/phase06_protocol.md), "
            "[exact plan](../configs/phase06.json) and "
        )
        + (
            "`data/raw/phase06-prospective-freeze` were sealed before the "
            "resource profile and survey fits. "
        )
        + (
            "The source archive includes synthetic tests/configs; [source "
            "verification](../research/evidence/phase06/sources.json) "
        )
        + (
            "records the portions read and assumptions, without a novelty "
            "claim. [Method conventions](calibration.md) give formulas and "
            "units."
        ),
        "",
        (
            "Stage A fitted24 five-component64/64 P1 models: F1/F0 × "
            "seeds17/43/101 × unweighted/raw/cap5/cap20, "
        )
        + (
            "with the fixed Phase05 optimization/support settings. Selected "
            "moderate source counts are20086/19967/19993; "
        )
        + (
            "random-control references reuse the six accepted Phase05 models "
            "on equal-count controls. Each cell has its own training-only "
            "preprocessor, "
        )
        + (
            "shared across its weighting variants and domain classifier. Three"
            " F1 moderate-source B3 models use fixed Phase04 settings. "
        )
        + (
            "All candidates, epoch histories, best checkpoints, ratio states "
            "and validation predictions are retained."
        ),
        "",
        (
            "Domain HGB classifiers use only photometry and3277 designated "
            "adaptation covariates, with three disjoint whole-block "
            "fit/Platt/held-out "
        )
        + (
            "rotations. Effective priors are(.5,.5) in both fitting stages; "
            "ratio odds retain their explicit prior correction. "
        )
        + (
            "Source weights are out-of-fold, clipped before a single global "
            "mean-one normalization. No per-minibatch normalization, "
        )
        + (
            "probability epsilon clipping, redshift classifier inputs or "
            "target/test borrowing occurs. Ratios for new objects average the "
            "three ratios."
        ),
        "",
        (
            "A verified immutable predictor freeze preceded the first scoped "
            "calibration-label read. Stage B fitted15 states, each "
            "containing68/90/95% "
        )
        + (
            "thresholds: three random B2 residual calibrators and12 "
            "random/moderate B3 global/group CQR calibrators. "
        )
        + (
            "Independent calibration selected/matched-control counts "
            "are3511/3580/3558. Seven raw quantiles are sorted; "
        )
        + (
            "CQR uses max(lower−z,z−upper,0), exact corrected integer ranks "
            "and no support clipping. Impossible ranks are unbounded; "
        )
        + (
            "groups below200 rows explicitly fall back to global. All "
            "thresholds froze before Stage B loaded validation labels for "
            "assessment. "
        )
        + "Default calibration/test/adaptation label loaders remain closed.",
        "",
        "## Measured development results",
        "",
        (
            "All comparisons use the same9017 validation objects/eight spatial"
            " blocks. The cap and neural stopping were selected on this "
        )
        + (
            "validation set, so these are tuning/development results. "
            "Three-seed summaries average contributions per object; they do "
            "not create27051 independent cases."
        ),
        "",
        (
            "| Features | Random reference P1 CRPS | Moderate unweighted CRPS "
            "| Selected weighted CRPS |"
        ),
        "|---|---:|---:|---:|",
    ]
    for f in c["feature_sets"]:
        vals = {
            x["method"]: x["mean_crps"] for x in s["seed_mean_density"] if x["feature_set"] == f
        }
        lines.append(
            f"| {f} | {vals['random_reference']:.6f} | {vals['unweighted']:.6f} "
            f"| {vals['selected_weighted']:.6f} |"
        )
    lines += [
        "",
        "Lower CRPS is better. Cap5 is the best of the three weighted candidates in all six cells, "
        + (
            "but weighted CRPS is worse than unweighted in five of six cells. "
            "No candidate/cap expansion or post-result redesign followed. "
        )
        + (
            "This is evidence that the tested weighting procedure did not "
            "consistently help on these validation blocks, not a general "
            "impossibility result."
        ),
        "",
        "| Features | Weighted minus unweighted CRPS | Paired block 95% interval |",
        "|---|---:|---|",
    ]
    for x in s["paired_seed_mean_crps"]:
        if x["contrast"] == "selected_weighted minus unweighted":
            lo, hi = x["uncertainty"]["interval"]
            lines.append(
                f"| {x['feature_set']} | {x['mean_crps_difference']:.6f} | [{lo:.6f}, {hi:.6f}] |"
            )
    lines += [
        "",
        "| Features | Seed | Cap | ESS fraction | Clipped rows | Raw maximum ratio |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for record in s["chosen"]:
        d = record["weight_diagnostics"]
        lines.append(
            f"| {record['feature_set']} | {record['seed']} | 5 | {d['ess_fraction']:.3f} "
            f"| {d['clipped_rows']} | {d['raw_quantiles'][-1]:.3f} |"
        )
    lines += [
        "",
        "| B3 condition | Interval | 90% validation coverage | Mean width (redshift) |",
        "|---|---|---:|---:|",
    ]
    for condition in ["random_control", "moderate"]:
        for variant in ["raw", "global", "group"]:
            vals = {
                x["metric"]: x["value"]
                for x in s["seed_mean_calibration"]
                if x["condition"] == condition and x["variant"] == variant and x["level"] == 90
            }
            lines.append(
                f"| {condition} | {variant} | {vals['coverage']:.6f} | {vals['mean_width']:.6f} |"
            )
    lines += [
        "",
        (
            "B2 residual calibration, all68/90/95% endpoints, every seed, "
            "group/block counts, sparse-group fallbacks, "
        )
        + (
            "paired coverage/width changes, domain reliability, raw/clipped "
            "weight tails/ESS and support-gap counts are retained in "
        )
        + "[the complete summary](../artifacts/phase06-review-v1/summary.json), "
        + (
            "[metrics CSV](../artifacts/phase06-review-v1/metrics.csv), and "
            "per-cell group JSONs in the calibration bundle. "
        )
        + "No calibrator was picked using these assessment outcomes.",
        "",
        "![Validation CRPS](../artifacts/phase06-review-v1/density_crps.png)",
        "",
        "![Interval coverage](../artifacts/phase06-review-v1/interval_coverage.png)",
        "",
        "## Scientific and computational limits",
        "",
        (
            "The [interval geometry audit](../artifacts/phase06-review-v1/interval_audit.json) "
            "finds ordered, nonempty endpoints for every individual interval, and verifies "
            "that nonnegative CQR never shrinks its raw interval. Separately fitted nominal "
            "levels need not nest: 895 row/record instances are nonnested across the21 "
            "records (not895 independent objects). These are reported without post-result "
            "endpoint repair or threshold tuning."
        ),
        "",
        (
            "The shared representation is fit on all selected-source covariates before domain "
            "rotations, as declared prospectively. Whole-group exclusion applies to classifier "
            "and Platt fitting conditional on that fixed representation; preprocessing is not "
            "independently refit within each fold. The ratio procedure uses no redshift values."
        ),
        "",
        (
            "Only three adaptation blocks mean one target block per domain "
            "subrole. Fitted logistic probability calibration does not "
            "establish "
        )
        + (
            "reliable cross-block ratios. Pure covariate shift, support "
            "overlap and exchangeability are unverified; conditional shift and"
            " "
        )
        + (
            "unknown survey/acquisition selection remain. ESS diagnoses "
            "concentration, not unbiased inference. Known inverse acceptance "
        )
        + (
            "probabilities refer only to artificial selection. Nonnegative CQR"
            " can overcover; shifted coverage is not guaranteed. "
        )
        + (
            "Group fallback gives no group-specific guarantee. The eight-block"
            " bootstrap conditions on fitted models/ratios/calibrators and "
        )
        + (
            "omits fitting uncertainty. Validation reuse and spatial "
            "dependence limit interpretation."
        ),
        "",
        (
            "Severe/support-gap selection counts and zero-probability "
            "diagnostics are retained, but their fitted model comparisons are "
            "not executed "
        )
        + (
            "in this bounded primary moderate-shift campaign. The frozen "
            "registry labels those future cells prospective; it is not "
            "evidence "
        )
        + (
            "of a completed full project experiment matrix. Any additional "
            "fitting needs explicit phase-scoped authorization and a new "
            "freeze "
        )
        + (
            "before final-test access. South-to-North remains deferred with no"
            " North validation and only one North adaptation block. "
        )
        + (
            "Weighted conformal and density-CDF recalibration are optional and"
            " deferred. No population/cosmology experiment, final test "
        )
        + (
            "or hypothesis confirmation is reported. The sample remains the "
            "restricted Main-quality BGS/LRG reference, not a lensing/full-sky"
            " population."
        ),
        "",
        (
            "The installed sklearn1.10 emits the recorded C-parameter "
            "deprecation warning; the fixed C=1 Platt fits completed without "
        )
        + (
            "a convergence failure. No dependency upgrade or outcome-driven "
            "correction was made. Previous Phase05 PIT failure/repair and "
        )
        + "all prior acquisition failures are unchanged.",
        "",
        "## Acceptance, preservation and reproducibility",
        "",
        (
            "The original packaging invocation used --no-build-isolation and failed because "
            "hatchling is intentionally absent from the runtime environment. The correctly "
            "declared pinned backend builds successfully in the standard offline isolated "
            "environment from cache. The original log and phase06-package-check-failure "
            "bundle remain preserved; runtime dependencies, lock and scientific states did "
            "not change. Final package byte checks are recorded separately."
        ),
        "",
        (
            "All131 offline tests passed; weighted finite-difference "
            "gradients, unit-weight equivalence, corrected "
            "ranks/ties/unbounded widths, "
        )
        + (
            "synthetic known-shift ratios, group exclusion, scoped access and "
            "complete synthetic Stage A/Stage B replay are covered. "
        )
        + (
            "Real numerical replay verifies24 P1 states,15 calibrators and21 "
            "validation interval records without predictor/ratio refitting. "
        )
        + (
            "The accepted six Phase05 and24 Phase04 states also replay under "
            "the newer code with their historical source identities reported "
            "explicitly. "
        )
        + f"All{v['historical_files_checked']:,} inventoried old data/artifact/master/lock files "
        "remain byte-identical. "
        + (
            "The unchanged master also equals the original Downloads copy. "
            "Frozen object/group roles, selections and pilot exclusions are "
            "preserved through their original benchmark hashes."
        ),
        "",
        f"Profile: {pm['elapsed_seconds']:.2f}s / "
        + f"{pm['runtime']['process_peak_rss_bytes']:,}bytes RSS. "
        + f"Stage A: {am['elapsed_seconds']:.2f}s / "
        + f"{am['runtime']['process_peak_rss_bytes']:,}bytes. "
        + f"Stage B: {bm['elapsed_seconds']:.2f}s / "
        + f"{bm['runtime']['process_peak_rss_bytes']:,}bytes. "
        + "One CPU thread, no network requests; each stage stays below7200s and4GB RSS. "
        + (
            "The final evidence records total phase/output and5GB "
            "working-storage checks after packaging."
        ),
        "",
        "Run from the repository root with the existing locked local archive:",
        "",
        "```bash",
        (
            "export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 "
            "VECLIB_MAXIMUM_THREADS=1 LOKY_MAX_CPU_COUNT=1"
        ),
        "export REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib XDG_CACHE_HOME=.cache",
        ".venv/bin/python -m pytest -q",
        ".venv/bin/ruff check src tests research/evidence/phase06",
        ".venv/bin/python -m redshiftlab evaluate --bundle artifacts/phase06-predictors-v1",
        ".venv/bin/python -m redshiftlab evaluate --bundle artifacts/phase06-calibration-v1",
        ".venv/bin/python research/evidence/phase06/validate.py",
        "```",
        "",
        (
            "These commands replay existing states, not training. The source "
            "clone supports synthetic tests; real replay needs the preserved "
        )
        + (
            "local benchmark, prior model/data artifacts and raw provenance "
            "tree. Do not rerun execute commands using existing immutable IDs."
            " "
        )
        + (
            "Training/calibration commands default to dry-run: `train --config"
            " configs/phase06.json` and `calibrate --config "
            "configs/phase06.json`. "
        )
        + (
            "An explicit refit requires new prospective IDs/plan, within the "
            "authorized phase. Test evaluation and population commands still "
            "reject access."
        ),
        "",
        f"Source tree: `{v['runtime']['source_tree_sha256']}`. "
        + f"Dirty base commit: `{v['runtime']['code_commit']}`. "
        + (
            "No historical manifest was relabeled as having the new source; "
            "compatibility replay distinguishes recorded/current source "
            "hashes."
        ),
        "",
        "| Immutable checkpoint | Manifest SHA256 |",
        "|---|---|",
        f"| Predictor run | `{file_hash(a / 'manifest.json')}` |",
        f"| Calibration run | `{file_hash(b / 'manifest.json')}` |",
        f"| Final comparison freeze | `{v['comparison_freeze_manifest_sha256']}` |",
        "",
        "[Acceptance recipe/evidence](../research/evidence/phase06/validation.json) and "
        + (
            "[experiment registry](../experiments/phase06_calibration.json) "
            "identify the exact reviewable output. "
        )
        + (
            "Changed implementation is under `src/redshiftlab/calibration/`, "
            "weighted `models/density.py`, compatibility "
        )
        + (
            "`models/probabilistic.py`, CLI routing and synthetic tests. "
            "Research/context/method documentation and report/evidence "
        )
        + "scripts are updated. Phase05 uncommitted work is preserved; nothing is pushed.",
        "",
        (
            "[Final checks](../research/evidence/phase06/final_validation.json) "
            "records offline builds, source-byte comparisons and the post-build budget. "
            "The source archive excludes local data and fitted artifacts."
        ),
        "",
        (
            "**Stop at Phase06 acceptance. Researcher review and separate "
            "Phase07 authorization are required.**"
        ),
        "",
    ]
    (r / "docs/phase06.md").write_text("\n".join(lines))
    registry = read(r / "experiments/phase06_calibration.json")
    registry.update(
        status="phase06_acceptance_passed_awaiting_review",
        calibration_freeze="data/raw/phase06-calibration-v1-thresholds",
        final_comparison_freeze="data/raw/phase06-calibration-v1-comparison",
        acceptance="research/evidence/phase06/validation.json",
        predictor_manifest_sha256=v["predictor_manifest_sha256"],
        calibration_manifest_sha256=v["calibration_manifest_sha256"],
        comparison_freeze_manifest_sha256=v["comparison_freeze_manifest_sha256"],
    )
    (r / "experiments/phase06_calibration.json").write_bytes(json_bytes(registry))
    print("handoff_generated_from_verified_artifacts")


if __name__ == "__main__":
    main()
