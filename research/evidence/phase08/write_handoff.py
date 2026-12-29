"""Write the Phase08 review from sealed final outputs and passed integrity evidence."""

import json
import sys
from pathlib import Path

from redshiftlab.provenance import json_bytes

ROOT = Path(__file__).resolve().parents[3]


def read(p):
    return json.loads(p.read_text())


def main(*, doc_only=False):
    r = ROOT
    out = r / "artifacts/phase08-final-v1"
    v = read(r / "research/evidence/phase08/validation.json")
    assert v["status"] == "passed"
    m = read(out / "manifest.json")
    a = read(out / "analysis/aggregate.json")
    pa = read(out / "analysis/population/aggregate.json")

    def ind(family):
        return next(x for x in a if x["cohort"] == "all" and x["family"] == family)

    def val(rec, k):
        return rec["metrics"].get(k, {}).get("value")

    def fmt(x):
        return "—" if x is None else f"{x:.7f}"

    lines = [
        "# Phase08 locked final evaluation and analysis",
        "",
        (
            "**Scientific/integrity checks pass for the frozen, actually fitted "
            "comparison matrix. Stop for Phase08 review.** Packaging and final acceptance "
            "seal are recorded separately in "
            "research/evidence/phase08/final_validation.json. This gate does not claim "
            "the master’s unperformed severe/support-gap or natural-transfer cells were "
            "executed. No Phase09, commit, push or publication is authorized."
        ),
        "",
        "## Execution and access order",
        "",
        (
            "The one registered campaign evaluated 9,374 frozen test objects in 8 whole "
            "NSIDE8 sky blocks, with 57 frozen models,15 calibrated interval outputs,72 "
            "individual records and 93 population estimators (36 density stacks and 57 "
            "point histograms). All comparisons use identical reference IDs and uniform "
            "evaluation weights. The mean over seeds 17/43/101 is taken after each "
            "nonlinear metric; seeds do not multiply N."
        ),
        "",
        (
            "Pre-opening: 138 offline tests passed; three explicitly bounded profile "
            "generations are preserved. The first stopped on an identity-only access "
            "guard. The second completed science but retained an overly conservative "
            "failed storage forecast and invalid excluded-position plot warning. The "
            "corrected third profile passed unchanged hard limits. Neither earlier "
            "attempt opened final feature or redshift values. No predictor or numerical "
            "choice changed."
        ),
        "",
        (
            "The immutable preflight pins exact source, plan, protocol, tests, corrected "
            "Phase07 numerical conventions and Phase06 comparisons. Campaign registration "
            "preceded test covariates. All primary "
            "point/density/quantile/calibrated-interval predictions were sealed before "
            "the single aligned test-label value read. The access journal and "
            "prediction-freeze timestamps verify this order. Replay regenerated every "
            "prediction, calibrator output, metric, bootstrap sample and population "
            "statistic exactly, using the sealed observation cache, with zero additional "
            "test-value reads."
        ),
        "",
        (
            "**The final holdout is now exposed.** Default test loaders remain closed, "
            "but that does not restore blindness. No scientific tuning, refitting, "
            "recalibration, cap/cohort/grid selection or new comparison occurred after "
            "exposure. Later scientific changes require a new protocol/holdout or an "
            "explicit exploratory disclosure."
        ),
        "",
        "## Individual findings",
        "",
        (
            "These are measured results in the sampled quality-selected labeled "
            "population. Every seed, cohort and endpoint, including 68/90/95%, appears in "
            "the immutable JSON/NPZ and CSV files. Primary absolute coverage deviation is "
            "the mean of per-seed absolute deviations; it is not the absolute deviation "
            "of mean coverage. NLL conventions, native/grid PIT and quantiles remain "
            "separate. CQR supplies intervals only."
        ),
        "",
        (
            "| F1 comparison | Normalized RMSE | CRPS | 90% coverage | Mean 90% width | "
            "Mean absolute 90% deviation |"
        ),
        "|---|---:|---:|---:|---:|---:|",
    ]
    families = [
        "random_control/B0/uncalibrated",
        "random_control/B1/uncalibrated",
        "random_control/B2/uncalibrated",
        "random_control/B2/absolute",
        "random_control/B3/uncalibrated",
        "random_control/B3/global",
        "random_control/B3/group",
        "random_control/P1/uncalibrated",
        "moderate/P1_none/uncalibrated",
        "moderate/P1_raw/uncalibrated",
        "moderate/P1_cap5/uncalibrated",
        "moderate/P1_cap20/uncalibrated",
        "moderate/B3/uncalibrated",
        "moderate/B3/global",
        "moderate/B3/group",
    ]
    for family in families:
        rec = ind("F1/" + family)
        lines.append(
            "| "
            + family
            + " | "
            + " | ".join(
                fmt(val(rec, k))
                for k in [
                    "normalized_rmse",
                    "crps",
                    "coverage_90",
                    "mean_width_90",
                    "absolute_coverage_deviation_90",
                ]
            )
            + " |"
        )
    lines += [
        "",
        (
            "C1: moderate-source P1 had higher CRPS than its matched random control (F1 "
            "delta +0.00110669, paired95% interval [+0.00075599,+0.00137652]) and wider "
            "90% intervals. Its absolute 90% coverage-deviation contrast crossed zero. "
            "Moderate raw B3 had greater absolute 90% deviation (delta +0.00711187, "
            "interval [+0.00373462,+0.00982322]). This is evidence for the executed "
            "moderate shift, with fixed fits and eight test skies; it does not test "
            "severe selection or missing support."
        ),
        "",
        (
            "C2: previously selected cap5 improved F1 absolute 90% coverage deviation by "
            "0.00647180 (difference −0.00647180, interval [−0.00889180,−0.00116560]), "
            "while CRPS worsened by 0.00031778 (interval [+0.00008975,+0.00057895]). "
            "Selected weighting worsened CRPS in five of six feature/seed cells. All "
            "raw/cap5/cap20 outputs remain; no alternative cap was promoted. This is a "
            "measured trade-off, not successful general debiasing."
        ),
        "",
        (
            "C3: both global and magnitude-group B3 calibration moved overall 90% "
            "coverage closer to nominal and increased widths. For moderate F1 B3, "
            "raw/global/group coverage was0.8753645/0.8921129/0.8962378 and width "
            "0.2003549/0.2084383/0.2132690. Per-seed absolute-deviation improvements and "
            "paired widths are reported in full. No unconditional shifted-target coverage "
            "guarantee follows. Separate nominal levels can remain nonnested; saved "
            "intervals are not repaired or clipped."
        ),
        "",
        (
            "C4 and ablation: random-control F1 P1 had lower CRPS than B1 (delta "
            "−0.01335238, interval [−0.01391551,−0.01284437]). Adding WISE improved the "
            "random P1 mean CRPS from F0’s 0.03255149 to F1’s 0.02537667. Population "
            "rankings still require direct inspection: for F0, P1’s mean-redshift bias "
            "exceeded B1’s despite better CRPS, whereas its geometric error was smaller. "
            "No single individual score orders every population endpoint."
        ),
        "",
        (
            "B1 assigned zero mass to the observed bin for 1115–1302 test objects per "
            "fit. Its common-grid and bin-mass mean NLLs are therefore genuinely "
            "infinite; no epsilon or row removal hides this. All 30 P1 fits had zero such "
            "rows and finite native/grid likelihood diagnostics. Native PIT, continuous "
            "piecewise-uniform PIT and randomized bin-label PIT are reported distinctly."
        ),
        "",
        "## Population and geometric findings",
        "",
        (
            "Primary 150-bin masses on [.001,1.5],300/600 sensitivities, lens.05–.8 "
            "at.01/.005/.0025, quadrature 8/16, uniform weights and H0=70 "
            "km/s/Mpc,Om0=.3,Tcmb0=0 K remain the Phase07 choices. n(z) values are "
            "densities per redshift. g is dimensionless; its integrated absolute residual "
            "integrates over lens redshift. These are fixed-cosmology diagnostics, not "
            "lensing data or parameter estimates."
        ),
        "",
        "| F1 estimator | Absolute mean-z bias | W1 | Integrated absolute g error |",
        "|---|---:|---:|---:|",
    ]
    for method in [
        "random_control/B0/point_histogram",
        "random_control/B1/point_histogram",
        "random_control/B1/density_stack",
        "random_control/P1/point_histogram",
        "random_control/P1/density_stack",
        "moderate/P1_none/point_histogram",
        "moderate/P1_none/density_stack",
        "moderate/P1_selected/point_histogram",
        "moderate/P1_selected/density_stack",
    ]:
        rec = next(x for x in pa if x["cohort"] == "all" and x["family"] == "F1/" + method)
        lines.append(
            "| "
            + method
            + " | "
            + " | ".join(
                fmt(rec["metrics"][k])
                for k in [
                    "absolute_mean_z_bias",
                    "wasserstein_1",
                    "geometric_integrated_absolute_error",
                ]
            )
            + " |"
        )
    lines += [
        "",
        (
            "F1 P1 stacking improved the geometric endpoint against B1 stacking (delta "
            "−0.00168713, paired95% interval [−0.00273656,−0.00049714]); its absolute "
            "mean-z bias contrast crossed zero. Selected weighting versus unweighted "
            "moderate P1 increased absolute mean-z bias by 0.00130627 and geometric "
            "integrated error by 0.00005269, but both paired intervals crossed zero. Mean "
            "metrics and uncertainty must be read together; individual calibration "
            "improvement does not establish population improvement."
        ),
        "",
        (
            f"Maximum normalization error: {v['max_mass_sum_error']:.5g}; quadrature 8/16 "
            f"discrepancy: {v['max_quadrature8_16_error']:.5g}; reference-grid/direct g "
            f"difference: {v['max_reference_grid_direct_g_difference']:.7g}. Maximum "
            f"source-grid refinement g change across estimators: "
            f"{v['max_source_refinement_g_change']:.7g}; maximum primary-to-fine lens "
            f"integral change: {v['max_lens_refinement_integral_change']:.7g}. Point "
            f"histograms retain quantization effects; sensitivity outputs do not select a "
            f"new resolution."
        ),
        "",
        "## Cohorts, uncertainty and limitations",
        "",
        "| Frozen cohort | Objects | Sky blocks |",
        "|---|---:|---:|",
    ]
    for g in v["cohorts"]:
        lines.append(f"| {g['cohort']} | {g['rows']} | {g['blocks']} |")
    lines += [
        "",
        (
            "Two empty predeclared cohorts remain explicit. The North subgroup has only "
            "two blocks; its 2000 rows are not 2000 independent spatial replicates. Test "
            "North/South diagnostics do not create the deferred South-trained "
            "natural-transfer experiment. The separate adaptation sample still has only "
            "three blocks and the original North validation pool is empty."
        ),
        "",
        (
            "All intervals use 200 paired whole-block bootstrap draws with seed 271828 "
            "and are conditional on the fixed fits, ratios, calibrators and previous "
            "development choices. The seed mean is not additional sky replication. "
            "Within-cohort correlations, only eight skies, the two-block North group, "
            "limited bootstrap Monte Carlo resolution and multiple reported endpoints "
            "limit inference. No p-values or general hypothesis-confirmation/novelty "
            "claim is made. Magnitude groups and selection are deployment-available; "
            "true-z residual plots are diagnostics only."
        ),
        "",
        (
            "Sampling/query caps, quality cuts, label availability, unknown BGS/LRG "
            "prevalence, unresolved blending/matching systematics and possible "
            "conditional rather than pure covariate shift restrict external validity. The "
            "source-only representation preceded ratio folds, so ratio group exclusion is "
            "conditional on that representation. Weighting cannot repair absent support. "
            "Calibration levels need not nest. The five largest absolute normalized "
            "residuals per model are retained as failure examples, without deleting "
            "objects."
        ),
        "",
        (
            "Deferred/not executed: severe fitted comparisons, support-gap fitted "
            "comparisons, the unsupported natural South→North setup, weighted "
            "conformal/CDF recalibration, tomography, relative geometric-error floors and "
            "cosmological inference. Their absence was accepted in earlier phase gates; "
            "Phase08 preserves that frozen scope and does not claim the full aspirational "
            "master matrix is complete."
        ),
        "",
        "## Resources, preservation and reproducibility",
        "",
        (
            f"The corrected 256-row profile took 18.81s with 346,062,848 bytes peak RSS. "
            f"Locked execution took{m['elapsed_seconds']:.2f}s "
            f"with{m['runtime']['process_peak_rss_bytes']:,} bytes peak RSS on one CPU "
            f"thread. At scientific acceptance, cumulative Phase08 artifacts "
            f"were{v['phase_artifact_bytes']:,} bytes; total logical "
            f"data/artifacts{v['storage']['logical_bytes']:,} and allocated file "
            f"bytes{v['storage']['allocated_file_bytes']:,}. Package/final-seal storage is "
            f"checked separately. Limits remain 7200s/execution,1800s/cell,4GB RSS,600MB "
            f"Phase08 outputs and5GB working data/artifacts. No new downloads, "
            f"installation, network requests or paid resources occurred."
        ),
        "",
        (
            f"All{v['historical_files_checked']:,} inventoried historical "
            f"data/artifact/master/lock files are byte-identical. The master matches the "
            f"original Downloads file. Frozen Phase06 model/calibrator/cap states and "
            f"comparison manifest are unchanged; all pilot exclusions, failed campaigns "
            f"and both Phase07 result generations remain. New pre-opening failures are "
            f"retained in data/raw/phase08-preopening-access-failure and "
            f"phase08-preopening-resource-review. No post-test implementation repair "
            f"occurred."
        ),
        "",
        "| Checkpoint | SHA256 |",
        "|---|---|",
        f"| Production source | `{m['runtime']['source_tree_sha256']}` |",
        f"| Final run | `{v['run_manifest_sha256']}` |",
        f"| Primary predictions | `{v['prediction_manifest_sha256']}` |",
        f"| Prediction freeze | `{v['prediction_freeze_manifest_sha256']}` |",
        f"| Phase06 comparisons | `{v['phase06_comparison_manifest_sha256']}` |",
        "",
        (
            "Exact code is archived before opening in "
            "data/raw/phase08-final-v1-preflight/source.tar.gz. The dirty base commit "
            "remains91f04f054bbf734a53c5f5fc13a081fe27d2df7d; no new commit/push "
            "occurred. Reproduction from a source clone needs the local pinned "
            "benchmark/model/raw provenance archive. Source distributions and wheel smoke "
            "checks exclude survey data/artifacts. Tests have 21 existing scikit-learn "
            "C-parameter deprecation warnings, with no test failures."
        ),
        "",
        "Historical execution, already completed once (do not re-open under a new identity):",
        "```bash",
        "redshiftlab final-preflight --tests research/evidence/phase08/tests_preopening_v3.json",
        "redshiftlab final-run --execute",
        "```",
        "",
        "Safe inspection/replay from this project and the existing environment:",
        "```bash",
        "REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib .venv/bin/python -m pytest -q",
        ".venv/bin/ruff check src tests research/evidence/phase08",
        ".venv/bin/python -m redshiftlab final-run --dry-run",
        (
            "OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 "
            "LOKY_MAX_CPU_COUNT=1 REDSHIFTLAB_OFFLINE=1 MPLCONFIGDIR=.cache/matplotlib "
            ".venv/bin/python -m redshiftlab final-replay --bundle "
            "artifacts/phase08-final-v1"
        ),
        "```",
        "",
        (
            "The dry-run “closed” state means that operation performs no value access; it "
            "does not make this already exposed campaign blind again. The legacy evaluate "
            "path does not grant new final access. The frozen run refuses "
            "overwrite/re-execution, and exact-source replay reads its cache only."
        ),
        "",
        (
            "Changed implementation: "
            "evaluation/final_access.py, final_inputs.py, final_metrics.py, final_summary.py, "
            "final_workflow.py, final_report.py "
            "and CLI routing. New synthetic integration and score tests exercise all "
            "57+15 records, prediction-before-label order, prohibited fits, immutable "
            "campaign/plan pins, nonlinear paired metrics, infinite likelihoods and exact "
            "replay. Existing model, feature, calibration, split and Phase07 scientific "
            "methods are unchanged. New config/protocol/evidence, experiment registry, "
            "context and this handoff record the phase."
        ),
        "",
        "## Reviewable outputs",
        "",
        (
            "- artifacts/phase08-final-v1: complete prediction/context seals, "
            "exposure/access journal, observations cache, per-seed/cohort scores, paired "
            "bootstraps, 93 population estimators, sensitivities and immutable manifest."
        ),
        (
            "- artifacts/phase08-final-v1/report: all individual "
            "per-seed/seed-mean/paired CSVs, population means/paired CSVs, "
            "predictions/residuals, PIT conventions, coverage/width, spatial/selection "
            "context, n(z), geometry, individual-population and inference runtime "
            "figures."
        ),
        (
            "- artifacts/phase08-review-v1: prespecified conditional interval panels and "
            "frozen training-weight/ESS context. No test label reads or fitting."
        ),
        (
            "- research/evidence/phase08: preservation inventory, all pre-opening "
            "test/source evidence, validation/replay, derived findings, "
            "review/handoff/finalize scripts and final package/acceptance checks."
        ),
        (
            "- data/raw/phase08-acceptance-v1: final scoped gate seal; review its "
            "manifest and final_validation.json before advancing."
        ),
        "",
        "**Stop at the Phase08 acceptance gate. Await separate explicit Phase09 authorization.**",
    ]
    (r / "docs/phase08.md").write_text("\n".join(lines) + "\n")
    if doc_only:
        return
    summary = (
        "Phase08 locked evaluation checks pass for the frozen completed comparisons: 9,374 test "
        "objects / eight sky blocks, 57 models + 15 calibrated intervals, "
        "93 population estimators, 138 offline "
        "tests and exact numerical replay. All 72,470 historical files/master/lock and the frozen "
        "comparisons are preserved. The final holdout was opened once after prediction freeze "
        "and is now exposed; no test-driven changes or new fits occurred. "
        "Weighting shows calibration/CRPS "
        "trade-offs; severe/gap/natural-transfer fits remain deferred. Stop at Phase08 review; no "
        "Phase09, commit, push or publication. See docs/phase08.md and research/evidence/phase08."
    )
    tracker = r / "research/phase_tracker.md"
    text = tracker.read_text()
    start = text.index("**Current status:")
    end = text.index("**", start + 2) + 2
    tracker.write_text(
        text[:start]
        + "**Current status: "
        + summary
        + "**"
        + text[end:]
        + "\n\n## Phase08 final gate\n\n"
        + summary
        + "\n"
    )
    ag = r / "AGENTS.md"
    text = ag.read_text()
    old = text.splitlines()[2]
    text = text.replace(
        old,
        (
            "**Current state: Phase08 final checks pass; STOP for review. Final holdout "
            "is exposed in one registered locked campaign. Preserve frozen "
            "comparisons/failures and exact-source cache replay. No Phase09 or scientific "
            "tuning. Read docs/phase08.md.**"
        ),
        1,
    )
    ag.write_text(
        text
        + "\n\n## Phase08 completed scoped gate — latest authoritative handoff\n\n"
        + summary
        + "\n"
    )
    readme = r / "README.md"
    text = readme.read_text()
    start = text.index("**Phase07 population")
    end = text.index("\n\n", start)
    text = text[:start] + "**" + summary + "**" + text[end:]
    marker = "## Current evidence\n\n"
    text = text.replace(
        marker,
        marker
        + (
            "The [Phase08 handoff](docs/phase08.md), "
            "[locked protocol](research/phase08_protocol.md), "
            "[scientific acceptance](research/evidence/phase08/validation.json) and "
            "[final gate evidence](research/evidence/phase08/final_validation.json) "
            "describe the latest state. All prespecified outputs for the fitted matrix "
            "are retained, including negative findings and infinite zero-mass NLL. "
            "Default test loaders remain closed; the final holdout is already exposed "
            "and must not be reused for tuning.\n\n"
        ),
        1,
    )
    text = text.replace("record the current gate.", "record the prior accepted gate.", 1)
    readme.write_text(text)
    for path in ["research/decisions.md", "research/ai_log.md", "research/limitations.md"]:
        with (r / path).open("a") as f:
            f.write(
                "\n\n## Phase08 locked final assessment\n\n"
                + summary
                + (
                    "\n\nThe Phase08 pre-opening access and resource/plot failures are preserved. "
                    "Scientific production source remained unchanged after test exposure; "
                    "exact replay used cached outcomes only. Paired uncertainty is conditional "
                    "on eight skies (North: two); seeds are not independent skies. B1 zero "
                    "observed-bin mass remains infinite NLL. CQR coverage/width and selected-"
                    "weighting CRPS/population trade-offs do not establish universal debiasing "
                    "or coverage. No independent human validation, novelty, survey "
                    "representativeness or cosmological measurement is claimed.\n"
                )
            )
    with (r / "docs/architecture.md").open("a") as f:
        f.write("""

## Phase08 implemented locked final path

```mermaid
flowchart TD
  A[Pinned models/comparisons/numerics] --> B[Synthetic tests and validation-only resource profile]
  B --> C[Immutable source/protocol/preflight and campaign opening]
  C --> D[Scoped test covariates, inference only, no-fit guard]
  D --> E[Seal 57 model and 15 calibrated outputs]
  E --> F[Prediction freeze verifies before one test-label read]
  F --> G[Sealed outcomes and fixed individual/population analysis]
  G --> H[Paired sky-block uncertainty, all seeds/cohorts and failures]
  H --> I[Exact cache replay, preservation/package audit, Phase08 stop]
```

`evaluation/final_access.py` isolates identity verification and prospective X/Y grants;
default role loaders remain unchanged. `final_inputs.py` pins the accepted matrix, numerical plan
and cohorts. `final_metrics.py` preserves nonlinear resampling and extended-real
likelihood/interval
status. `final_summary.py` averages per-seed metrics and paired contrasts.
`final_workflow.py` forbids
fits, seals predictions before labels and replays cached outcomes; it reuses unchanged Phase07
population/geometry methods. `final_report.py` renders the prespecified local tables/plots.
No service, data source or dependency is added. The holdout is now exposed; further development
must preserve that fact.
""")
    registry = {
        "phase": "08",
        "status": "scientific_checks_passed",
        "gate_scope": v["scope"],
        "campaign": "phase08-final-v1",
        "config": "configs/phase08.json",
        "protocol": "research/phase08_protocol.md",
        "run_manifest_sha256": v["run_manifest_sha256"],
        "source_tree_sha256": m["runtime"]["source_tree_sha256"],
        "individual_records": 72,
        "population_estimators": 93,
        "test_objects": 9374,
        "test_sky_blocks": 8,
        "test_state": v["test_state"],
        "training_performed": False,
        "phase09_started": False,
        "gate_evidence": "research/evidence/phase08/final_validation.json",
    }
    (r / "experiments/phase08_final.json").write_bytes(json_bytes(registry))
    print(
        json.dumps({"status": "written", "handoff": "docs/phase08.md", "new_test_value_reads": 0})
    )


if __name__ == "__main__":
    main(doc_only="--doc-only" in sys.argv)
