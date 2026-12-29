"""Phase07 validation-only integration, per-block sufficient statistics, and no-refit replay."""

import json
import re
import signal
import time
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from redshiftlab.calibration.workflow import seal
from redshiftlab.cosmology.access import PopulationAccess
from redshiftlab.cosmology.diagnostics import assess, uncertainty
from redshiftlab.cosmology.geometry import Geometry, efficiency, geometric_metrics
from redshiftlab.cosmology.inputs import (
    estimates,
    estimator_id,
    load_plan,
    read,
    validation_input,
    verify_inputs,
)
from redshiftlab.cosmology.population import (
    bootstrap_multiplicities,
    histogram,
    mass_metrics,
    masses_array,
    sufficient_statistics,
)
from redshiftlab.errors import RedshiftLabError
from redshiftlab.models.experiment import Budget, write_json
from redshiftlab.models.probabilistic import verify_artifacts
from redshiftlab.provenance import (
    create_bundle,
    digest,
    json_bytes,
    runtime_context,
    utc_now,
    verify_bundle,
)
from redshiftlab.splits.bundle import file_hash


def numerical_setup(c):
    geometry = Geometry(c["cosmology"]["H0_km_s_Mpc"], c["cosmology"]["Om0"])
    lg = c["lens_grid"]
    lenses = {
        step: np.linspace(
            lg["minimum"], lg["maximum"], round((lg["maximum"] - lg["minimum"]) / step) + 1
        )
        for step in lg["steps"]
    }
    lens = lenses[lg["primary_step"]]
    edges = {n: np.linspace(*c["support"], n + 1) for n in c["bins"]}
    kernels, errors = {}, []
    for n, e in edges.items():
        k = geometry.grid_kernel(e, lens, c["quadrature_orders"][0])
        refined = geometry.grid_kernel(e, lens, c["quadrature_orders"][1])
        error = float(np.max(np.abs(k - refined)))
        if error > c["quadrature_tolerance"]:
            raise RedshiftLabError("Geometric bin quadrature failed declared numerical tolerance")
        kernels[n] = k
        errors.append({"bins": n, "lens_step": 0.01, "max_kernel_order8_order16_difference": error})
    lk = {step: geometry.grid_kernel(edges[150], z, 8) for step, z in lenses.items()}
    for step, z in lenses.items():
        if step == 0.01:
            continue
        error = float(np.max(np.abs(lk[step] - geometry.grid_kernel(edges[150], z, 16))))
        if error > c["quadrature_tolerance"]:
            raise RedshiftLabError("Fine lens-grid quadrature exceeds declared numerical tolerance")
        errors.append(
            {"bins": 150, "lens_step": step, "max_kernel_order8_order16_difference": error}
        )
    return geometry, edges, lenses, kernels, lk, errors


def compute_case(
    d, densities, point, data, c, geometry, edges, lenses, kernels, lens_kernels, profile
):
    n = c["primary_bins"]
    lens = lenses[c["lens_grid"]["primary_step"]]
    p = masses_array(densities[n], edges[n])
    reps = c["bootstrap_replicates"]
    stats_arrays, curves, boot_arrays, records = {}, {}, {}, []
    for j, (group, keep) in enumerate(data["groups"].items()):
        rows, blocks = int(keep.sum()), len(np.unique(data["sky"][keep]))
        base = {
            **d,
            "cohort": group,
            "cohort_index": j,
            "rows": rows,
            "blocks": blocks,
            "population_weights": "uniform",
            "retained_fraction": 1.0,
            "status": "validation_development" if rows else "empty",
        }
        if not rows:
            records.append({**base, "metrics": None, "uncertainty": None})
            continue
        stats = sufficient_statistics(
            data["y"][keep],
            p[keep],
            edges[n],
            data["sky"][keep],
            geometry,
            lens,
            point=None if point is None else point[keep],
        )
        stats_arrays.update({f"G{j}_{k}": v for k, v in stats.items()})
        result, cur = assess(stats, np.ones((1, blocks)), edges[n], lens, kernels[n])
        for k, v in cur.items():
            curves[f"G{j}_{k}"] = v[0]
        metrics = {k: float(v[0]) for k, v in result.items()}
        if (
            abs(metrics["reference_grid_minus_actual_mean_z"])
            > np.max(np.diff(edges[n])) / 2 + 1e-12
        ):
            raise RedshiftLabError("Reference mean quantization exceeds bin-width bound")
        if (
            point is not None
            and abs(metrics["point_grid_minus_actual_mean_z"])
            > np.max(np.diff(edges[n])) / 2 + 1e-12
        ):
            raise RedshiftLabError("Point mean quantization exceeds bin-width bound")
        mult = bootstrap_multiplicities(blocks, reps, c["bootstrap_seed"])
        bootstrap = {} if mult is None else assess(stats, mult, edges[n], lens, kernels[n])[0]
        boot_arrays.update({f"G{j}_{k}": v for k, v in bootstrap.items()})
        intervals = {
            k: uncertainty(bootstrap.get(k), blocks, replicates=reps, seed=c["bootstrap_seed"])
            for k in metrics
        }
        records.append({**base, "metrics": metrics, "uncertainty": intervals})
    # Convergence uses the same full validation population, never a new selection or fit.
    refinement = []
    previous = None
    actual_mean = float(data["y"].mean())
    for n, e in edges.items():
        obj = masses_array(densities[n], e)
        pred = obj.mean(axis=0)
        ref = histogram(data["y"], e)
        g = efficiency(pred, e, kernels[n])
        gr = efficiency(ref, e, kernels[n])
        direct = geometry.kernel(data["y"], lens).mean(axis=1)
        if (
            np.any(g < -1e-12)
            or np.any(g > 1 + 1e-12)
            or np.any(np.diff(g) > 1e-12)
            or np.any(np.diff(gr) > 1e-12)
        ):
            raise RedshiftLabError("Geometric efficiency failed range/monotonicity")
        refbound = ref @ geometry.bin_span(e, lens).T
        if np.any(np.abs(gr - direct) > refbound + 1e-12):
            raise RedshiftLabError("Direct/grid reference exceeds within-bin geometry bound")
        mm = mass_metrics(pred, ref, e, reference_mean=np.asarray(actual_mean))
        mm.update(geometric_metrics(g, gr, lens))
        item = {
            "bins": n,
            "metrics": {k: float(v) for k, v in mm.items()},
            "max_object_mass_sum_error": float(np.max(np.abs(obj.sum(axis=1) - 1))),
            "reference_grid_direct_max_g_difference": float(np.max(np.abs(gr - direct))),
            "reference_geometry_error_bound_max": float(np.max(refbound)),
            "predicted_grid_reference_grid_normalized": True,
        }
        if previous is not None:
            old_n, old_pred, old_ref, old_g, old_gr = previous
            ratio = n // old_n
            rebin = obj.reshape(len(obj), old_n, ratio).sum(axis=-1)
            consistency = float(np.max(np.abs(rebin - densities[old_n])))
            if consistency > c["mass_tolerance"]:
                raise RedshiftLabError("Refinement changed coarse-bin probability masses")
            if (
                np.max(np.abs(ref.reshape(old_n, ratio).sum(axis=-1) - old_ref))
                > c["mass_tolerance"]
            ):
                raise RedshiftLabError("Reference population changed across source-grid refinement")
            bound = old_pred @ geometry.bin_span(edges[old_n], lens).T
            if np.any(np.abs(g - old_g) > bound + 1e-12):
                raise RedshiftLabError(
                    "Refinement exceeds positive within-bin redistribution bound"
                )
            item.update(
                previous_bins=old_n,
                coarse_mass_consistency_error=consistency,
                max_prediction_g_change=float(np.max(np.abs(g - old_g))),
                max_reference_g_change=float(np.max(np.abs(gr - old_gr))),
                within_bin_redistribution_bound_max=float(np.max(bound)),
                absolute_mean_z_bias_change=float(
                    mm["absolute_mean_z_bias"] - refinement[-1]["metrics"]["absolute_mean_z_bias"]
                ),
            )
        refinement.append(item)
        previous = n, pred, ref, g, gr
    lens_refinement = []
    pred = densities[150].mean(axis=0)
    ref = histogram(data["y"], edges[150])
    for step, z in lenses.items():
        gm = geometric_metrics(
            efficiency(pred, edges[150], lens_kernels[step]),
            efficiency(ref, edges[150], lens_kernels[step]),
            z,
        )
        lens_refinement.append(
            {"step": step, "nodes": len(z), **{k: float(v) for k, v in gm.items()}}
        )
    return (
        {
            "descriptor": d,
            "records": records,
            "refinement": refinement,
            "lens_refinement": lens_refinement,
        },
        stats_arrays,
        curves,
        boot_arrays,
    )


def family_summaries(output, c, data, lens, kernel):
    """Mean per-seed nonlinear metrics and paired contrasts; seeds never multiply cohort N."""
    registry = read(output / "estimators.json")
    families = {}
    for d in registry:
        key = f"{d['feature_set']}/{d['condition']}/{d['method']}/{d['representation']}"
        families.setdefault(key, []).append(d)
        if d.get("selected_for_C2"):
            alias = f"{d['feature_set']}/moderate/P1_selected/{d['representation']}"
            families.setdefault(alias, []).append(d)
    aggregates, curves = [], {}
    metric_samples = {}
    family_cohorts = {}
    for family, ds in families.items():
        ds = sorted(ds, key=lambda d: d["seed"])
        for j, group in enumerate(data["groups"]):
            rows = []
            samples = []
            g_samples = []
            g_values = []
            m_values = []
            for d in ds:
                cell = output / estimator_id(d)
                rec = next(
                    v for v in read(cell / "metrics.json")["records"] if v["cohort"] == group
                )
                rows.append(rec)
                if rec["status"] == "empty":
                    continue
                with np.load(cell / "bootstrap.npz", allow_pickle=False) as b:
                    samples.append({k: b[f"G{j}_{k}"] for k in rec["metrics"] if f"G{j}_{k}" in b})
                with np.load(cell / "curves.npz", allow_pickle=False) as f:
                    g_values.append(f[f"G{j}_prediction_g"] - f[f"G{j}_reference_g"])
                    m_values.append(f[f"G{j}_prediction_mass"])
                with np.load(cell / "statistics.npz", allow_pickle=False) as f:
                    stats = {
                        k.removeprefix(f"G{j}_"): f[k] for k in f.files if k.startswith(f"G{j}_")
                    }
                mult = bootstrap_multiplicities(
                    rec["blocks"], c["bootstrap_replicates"], c["bootstrap_seed"]
                )
                if mult is not None:
                    g_samples.append(
                        assess(stats, mult, np.linspace(*c["support"], 151), lens, kernel)[1][
                            "signed_g_residual"
                        ]
                    )
            n, blocks = rows[0]["rows"], rows[0]["blocks"]
            if not n:
                aggregates.append(
                    {
                        "family": family,
                        "cohort": group,
                        "rows": 0,
                        "blocks": 0,
                        "status": "empty",
                        "metrics": None,
                        "uncertainty": None,
                    }
                )
                continue
            metrics = {
                k: float(np.mean([v["metrics"][k] for v in rows])) for k in rows[0]["metrics"]
            }
            boot = (
                {k: np.mean([s[k] for s in samples], axis=0) for k in metrics} if blocks > 1 else {}
            )
            aggregates.append(
                {
                    "family": family,
                    "cohort": group,
                    "rows": n,
                    "blocks": blocks,
                    "seeds": [d["seed"] for d in ds],
                    "status": "validation_development",
                    "aggregation": "mean per-seed metrics, nonlinear operations before averaging",
                    "metrics": metrics,
                    "uncertainty": {
                        k: uncertainty(
                            boot.get(k),
                            blocks,
                            replicates=c["bootstrap_replicates"],
                            seed=c["bootstrap_seed"],
                        )
                        for k in metrics
                    },
                }
            )
            metric_samples[family, group] = boot
            family_cohorts[family, group] = aggregates[-1]
            key = f"F{len(aggregates) - 1}"
            curves[key + "_mean_mass"] = np.mean(m_values, axis=0)
            curves[key + "_mean_residual_g"] = np.mean(g_values, axis=0)
            if g_samples:
                curves[key + "_residual_g_pointwise_95"] = np.quantile(
                    np.mean(g_samples, axis=0), [0.025, 0.975], axis=0
                )
            aggregates[-1]["curve_key"] = key
    pairs = []
    contrasts = []
    for feature in c["feature_sets"]:
        root = feature + "/"
        contrasts.extend(
            [
                (
                    root + "random_control/P1/density_stack",
                    root + "random_control/B1/density_stack",
                    "C4",
                ),
                (
                    root + "moderate/P1_none/density_stack",
                    root + "random_control/P1/density_stack",
                    "C1_moderate",
                ),
                (
                    root + "moderate/P1_selected/density_stack",
                    root + "moderate/P1_none/density_stack",
                    "C2",
                ),
            ]
        )
        for v in ("raw", "cap5", "cap20"):
            contrasts.append(
                (
                    root + f"moderate/P1_{v}/density_stack",
                    root + "moderate/P1_none/density_stack",
                    "cap_ablation",
                )
            )
        for cond, method in (
            ("random_control", "P1"),
            ("random_control", "B1"),
            ("moderate", "P1_none"),
            ("moderate", "P1_selected"),
        ):
            contrasts.append(
                (
                    root + f"{cond}/{method}/density_stack",
                    root + f"{cond}/{method}/point_histogram",
                    "stack_minus_point_histogram",
                )
            )
    for first, second, contrast in contrasts:
        for group in data["groups"]:
            if (first, group) not in family_cohorts or (second, group) not in family_cohorts:
                continue
            a, b = family_cohorts[first, group], family_cohorts[second, group]
            common = {
                "first": first,
                "second": second,
                "contrast": contrast,
                "cohort": group,
                "rows": a["rows"],
                "blocks": a["blocks"],
                "seeds": a["seeds"],
            }
            for metric in (
                "absolute_mean_z_bias",
                "wasserstein_1",
                "integrated_absolute_density_difference",
                "geometric_integrated_absolute_error",
            ):
                boot_a, boot_b = metric_samples[first, group], metric_samples[second, group]
                delta = boot_a[metric] - boot_b[metric] if a["blocks"] > 1 else None
                pairs.append(
                    {
                        **common,
                        "metric": metric,
                        "difference": a["metrics"][metric] - b["metrics"][metric],
                        "uncertainty": uncertainty(
                            delta,
                            a["blocks"],
                            replicates=c["bootstrap_replicates"],
                            seed=c["bootstrap_seed"],
                        ),
                    }
                )
    return aggregates, pairs, curves


def run_population(config, root, *, execute=False, profile=False, run_id=None):
    root = Path(root).resolve()
    c = load_plan(config)
    if run_id is not None:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", run_id):
            raise RedshiftLabError("Invalid explicit population run ID")
        c["run_id"] = run_id
    if not execute:
        return {
            "status": "dry_run",
            "phase": "07",
            "role": "validation",
            "profile": profile,
            "plan": c,
            "final_test_state": "closed",
            "training_performed": False,
        }
    out = root / "artifacts" / c["run_id"]
    out.mkdir(parents=True, exist_ok=False)
    write_json(out / "config.json", c)
    budget = Budget(root, out, c["resources"])
    access = PopulationAccess()
    previous = signal.signal(signal.SIGALRM, budget.check)
    signal.setitimer(signal.ITIMER_REAL, 1, 1)
    try:
        budget.disk()
        with access, threadpool_limits(limits=1):
            start_input = time.monotonic()
            selected = verify_inputs(root, c)
            data = validation_input(root, c, profile)
            load_seconds = time.monotonic() - start_input
            start_numerics = time.monotonic()
            geometry, edges, lenses, kernels, lk, errors = numerical_setup(c)
            numerical_seconds = time.monotonic() - start_numerics
            write_json(out / "cosmology.json", geometry.metadata())
            write_json(out / "quadrature.json", errors)
            np.savez_compressed(
                out / "grids.npz",
                **{f"edges_{n}": e for n, e in edges.items()},
                **{f"lens_{i}": z for i, z in enumerate(lenses.values())},
                **{f"kernel_{n}": k for n, k in kernels.items()},
            )
            registry = []
            start_loop = time.monotonic()
            for d, densities, point in estimates(root, c, data, profile):
                budget.cell_start = time.monotonic()
                cell = out / estimator_id(d)
                cell.mkdir()
                start = time.monotonic()
                result, stats, curves, boot = compute_case(
                    d, densities, point, data, c, geometry, edges, lenses, kernels, lk, profile
                )
                write_json(cell / "metrics.json", result)
                for name, arrays in (
                    ("statistics", stats),
                    ("curves", curves),
                    ("bootstrap", boot),
                ):
                    np.savez_compressed(cell / f"{name}.npz", **arrays)
                registry.append(d)
                with (out / "progress.jsonl").open("a") as f:
                    f.write(
                        json.dumps(
                            {"estimator": estimator_id(d), "seconds": time.monotonic() - start}
                        )
                        + "\n"
                    )
                if len(registry) % 16 == 0:
                    budget.disk()
            write_json(out / "estimators.json", registry)
            if len(registry) != (16 if profile else 93):
                raise RedshiftLabError("The frozen population estimator matrix is incomplete")
            loop_seconds = time.monotonic() - start_loop
            start_family = time.monotonic()
            # Engineering profile is not a full scientific family comparison.
            if not profile:
                aggregates, pairs, curves = family_summaries(
                    out, c, data, lenses[0.01], kernels[150]
                )
                write_json(out / "aggregate.json", aggregates)
                write_json(out / "paired.json", pairs)
                np.savez_compressed(out / "aggregate_curves.npz", **curves)
            write_json(
                out / "timing.json",
                {
                    "input_verification_and_load_seconds": load_seconds,
                    "numerical_setup_seconds": numerical_seconds,
                    "estimator_loop_seconds": loop_seconds,
                    "family_summary_seconds": time.monotonic() - start_family,
                    "case_progress_scope": "statistics only; loop timing includes inference",
                    "profile_bootstrap_replicates": c["bootstrap_replicates"],
                },
            )
            write_json(out / "access_audit.json", access.events)
            write_json(
                out / "population.json",
                {
                    "role": "validation",
                    "rows": len(data["ids"]),
                    "blocks": len(np.unique(data["sky"])),
                    "ids_sha256": digest(json_bytes(data["ids"].tolist())),
                    "cohorts": list(data["groups"]),
                    "population_weights": "uniform, no evaluation ratio weights",
                    "input_reference": "sampled BGS/LRG cohort; unknown survey prevalence",
                    "interval_only": "CQR changes intervals only; supplies no new density or point",
                    "selected_weighted_choices": selected,
                },
            )
        m = seal(
            out,
            root,
            "phase07_population_run",
            {
                "phase": "07",
                "profile_only": profile,
                "elapsed_seconds": time.monotonic() - budget.start,
                "resources": budget.disk(),
                "estimators": len(registry),
                "validation_rows": len(data["ids"]),
                "training_performed": False,
                "calibration_performed": False,
                "labels_used": ["validation"],
                "comparison_freeze_manifest_sha256": c["comparison_freeze_manifest_sha256"],
            },
        )
        freeze = create_bundle(
            root,
            c["run_id"] + "-numerics",
            {
                "population_manifest.json": (out / "manifest.json").read_bytes(),
                "plan.json": json_bytes(c),
                "cosmology.json": (out / "cosmology.json").read_bytes(),
                "quadrature.json": json_bytes(errors),
                "estimators.json": json_bytes(registry),
                "phase06_comparison_manifest.json": (
                    root / c["comparison_freeze"] / "manifest.json"
                ).read_bytes(),
            },
            {
                "kind": "phase07_numerical_freeze",
                "status": "frozen",
                "profile_only": profile,
                "phase": "07",
                "population_manifest_sha256": file_hash(out / "manifest.json"),
                "phase06_comparison_manifest_sha256": c["comparison_freeze_manifest_sha256"],
                "final_test_state": "closed",
                "phase08_started": False,
            },
        )
        return {
            "status": "success",
            "bundle": str(out),
            "numerical_freeze": str(freeze),
            "estimators": len(registry),
            "profile_only": profile,
            "training_performed": False,
            "elapsed_seconds": m["elapsed_seconds"],
            "peak_rss_bytes": m["runtime"]["process_peak_rss_bytes"],
            "final_test_state": "closed",
        }
    except BaseException as exc:
        write_json(
            out / "failure.json",
            {"utc": utc_now(), "error_type": type(exc).__name__, "message": str(exc)},
        )
        write_json(out / "failure_access_audit.json", access.events)
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def reproduce_population(bundle, root):
    bundle, root = Path(bundle), Path(root)
    m = verify_artifacts(bundle)
    if m.get("kind") != "phase07_population_run" or m.get("phase") != "07":
        raise RedshiftLabError("Phase07 population kind/phase required; inspect correction lineage")
    c = load_plan(bundle / "config.json")
    ctx = runtime_context(root)
    for key in ("master_sha256", "dependency_lock_sha256"):
        if ctx[key] != m["runtime"][key]:
            raise RedshiftLabError("Population input master/lock context changed")
    frozen = root / "data/raw" / (c["run_id"] + "-numerics")
    fm = verify_bundle(frozen)
    if fm["population_manifest_sha256"] != file_hash(bundle / "manifest.json"):
        raise RedshiftLabError("Population freeze mismatch")

    def same_json(path, value):
        if read(path) != value:
            raise RedshiftLabError("Population numerical replay metadata mismatch")

    def same_npz(path, values):
        with np.load(path, allow_pickle=False) as f:
            if set(f.files) != set(values):
                raise RedshiftLabError("Population replay array schema mismatch")
            for key, value in values.items():
                np.testing.assert_array_equal(f[key], value, err_msg=str(path) + ":" + key)

    with PopulationAccess(), threadpool_limits(limits=1):
        verify_inputs(root, c)
        data = validation_input(root, c, m["profile_only"])
        geometry, edges, lenses, kernels, lk, errors = numerical_setup(c)
        same_json(bundle / "quadrature.json", errors)
        same_json(bundle / "cosmology.json", geometry.metadata())
        count = 0
        for d, density, point in estimates(root, c, data, m["profile_only"]):
            result, stats, curves, boot = compute_case(
                d, density, point, data, c, geometry, edges, lenses, kernels, lk, m["profile_only"]
            )
            cell = bundle / estimator_id(d)
            same_json(cell / "metrics.json", result)
            for name, arrays in (("statistics", stats), ("curves", curves), ("bootstrap", boot)):
                same_npz(cell / f"{name}.npz", arrays)
            count += 1
        if count != m["estimators"]:
            raise RedshiftLabError("Population estimator count changed")
        if not m["profile_only"]:
            aggregates, pairs, curves = family_summaries(
                bundle, c, data, lenses[0.01], kernels[150]
            )
            same_json(bundle / "aggregate.json", aggregates)
            same_json(bundle / "paired.json", pairs)
            same_npz(bundle / "aggregate_curves.npz", curves)
    return {
        "status": "verified",
        "kind": m["kind"],
        "estimators_replayed": count,
        "profile_only": m["profile_only"],
        "training_performed": False,
        "labels_used": ["validation"],
        "recorded_source_tree_sha256": m["runtime"]["source_tree_sha256"],
        "current_source_tree_sha256": ctx["source_tree_sha256"],
        "exact_source_snapshot": m["runtime"]["source_tree_sha256"] == ctx["source_tree_sha256"],
        "final_test_state": "closed",
    }
