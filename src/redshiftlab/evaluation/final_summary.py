"""Seed means and prespecified paired final contrasts without method selection."""

import numpy as np

from redshiftlab.cosmology.inputs import read
from redshiftlab.evaluation.final_metrics import interval, number


def value(v):
    return (
        v["value"]
        if v["status"] == "finite"
        else np.inf
        if v["status"] == "positive_infinity"
        else -np.inf
        if v["status"] == "negative_infinity"
        else np.nan
    )


def family_name(d):
    return "/".join([d["feature_set"], d["condition"], d["method"], d["calibration_variant"]])


def summarize(output, registry, data, n):
    families = {}
    for d in registry:
        families.setdefault(family_name(d), []).append(d)
        if d.get("selected_for_C2"):
            alias = {**d, "method": "P1_selected"}
            families.setdefault(family_name(alias), []).append(d)
    aggregates, paired, samples, lookup = [], [], {}, {}
    for family, ds in families.items():
        records = [read(output / d["id"] / "metrics.json")["records"] for d in ds]
        boots = []
        for d in ds:
            with np.load(output / d["id"] / "bootstrap.npz", allow_pickle=False) as f:
                boots.append({k: f[k] for k in f.files})
        for j, group in enumerate(data["groups"]):
            rs = [r[j] for r in records]
            rows = rs[0]["rows"]
            blocks = rs[0]["blocks"]
            metrics = {
                k: number(np.mean([value(r["metrics"][k]) for r in rs])) for k in rs[0]["metrics"]
            }
            boot = (
                {k: np.mean([b[f"G{j}_{k}"] for b in boots], axis=0) for k in metrics}
                if blocks > 1
                else {}
            )
            rec = {
                "family": family,
                "cohort": group,
                "rows": rows,
                "blocks": blocks,
                "seeds": [d["seed"] for d in ds],
                "status": "locked_final_test" if rows else "empty",
                "aggregation": "mean per-seed nonlinear metrics; shared test population",
                "metrics": metrics,
                "uncertainty": {k: interval(boot.get(k), blocks, n) for k in metrics},
            }
            aggregates.append(rec)
            lookup[family, group] = rec
            samples[family, group] = boot
    contrasts = []
    for f in n["feature_sets"]:

        def name(cond, method, cal="uncalibrated", feature=f):
            return "/".join([feature, cond, method, cal])

        contrasts += [
            (name("moderate", "P1_none"), name("random_control", "P1"), "C1_moderate"),
            (name("moderate", "P1_selected"), name("moderate", "P1_none"), "C2"),
            (name("random_control", "P1"), name("random_control", "B1"), "C4"),
        ]
        for variant in ["raw", "cap5", "cap20"]:
            contrasts.append(
                (name("moderate", "P1_" + variant), name("moderate", "P1_none"), "cap_ablation")
            )
        for method in ["B1", "B2", "B3", "P1"]:
            contrasts.append(
                (name("random_control", method), name("random_control", "B0"), "baseline_minus_B0")
            )
        if f == "F1":
            contrasts.append((name("moderate", "B3"), name("random_control", "B3"), "C1_moderate"))
            for cond in ["random_control", "moderate"]:
                for cal in ["global", "group"]:
                    contrasts.append((name(cond, "B3", cal), name(cond, "B3"), "C3"))
                contrasts.append(
                    (name(cond, "B3", "group"), name(cond, "B3", "global"), "C3_group_minus_global")
                )
        if f == "F0":
            for method in ["B0", "B1", "B2", "B3", "P1"]:
                contrasts.append(
                    (
                        name("random_control", method, feature="F1"),
                        name("random_control", method),
                        "F1_minus_F0",
                    )
                )
            for method in ["P1_none", "P1_raw", "P1_cap5", "P1_cap20", "P1_selected"]:
                contrasts.append(
                    (
                        name("moderate", method, feature="F1"),
                        name("moderate", method),
                        "F1_minus_F0",
                    )
                )
    for a, b, contrast in contrasts:
        for group in data["groups"]:
            if (a, group) not in lookup or (b, group) not in lookup:
                continue
            ar, br = lookup[a, group], lookup[b, group]
            if not ar["rows"]:
                continue
            for metric in sorted(set(ar["metrics"]) & set(br["metrics"])):
                with np.errstate(invalid="ignore"):
                    delta = value(ar["metrics"][metric]) - value(br["metrics"][metric])
                    boot = (
                        samples[a, group][metric] - samples[b, group][metric]
                        if ar["blocks"] > 1
                        else None
                    )
                paired.append(
                    {
                        "first": a,
                        "second": b,
                        "contrast": contrast,
                        "cohort": group,
                        "rows": ar["rows"],
                        "blocks": ar["blocks"],
                        "metric": metric,
                        "difference": number(delta),
                        "uncertainty": interval(boot, ar["blocks"], n),
                    }
                )
    return aggregates, paired
