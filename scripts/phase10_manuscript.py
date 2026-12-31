"""Generate presentation tables and a traced manuscript from immutable aggregates only."""

import argparse
import csv
import hashlib
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scalar(value):
    if isinstance(value, dict):
        return value.get("value"), value["status"]
    if value is None:
        return None, "not_applicable"
    return value, "finite"


def formatted(value, precision=6):
    v, status = scalar(value)
    if status == "positive_infinity":
        return "+inf"
    if status == "negative_infinity":
        return "-inf"
    if v is None:
        return "NA"
    return format(v, f".{precision}f")


def pointer(document, location):
    for part in location.strip("/").split("/") if location else []:
        part = part.replace("~1", "/").replace("~0", "~")
        document = document[int(part)] if isinstance(document, list) else document[part]
    return document


def record_index(records, **criteria):
    matches = [i for i, v in enumerate(records) if all(v.get(k) == x for k, x in criteria.items())]
    if len(matches) != 1:
        raise ValueError("A traced claim must match one frozen record: " + str(criteria))
    return matches[0]


def table(headers, rows):
    return "\n".join(
        [
            "| " + " | ".join(headers) + " |",
            "| " + " | ".join("---" for _ in headers) + " |",
            *("| " + " | ".join(map(str, row)) + " |" for row in rows),
        ]
    )


def family(row):
    if "family" in row:
        return row["family"]
    d = row["descriptor"]
    return "/".join(d[k] for k in ["feature_set", "condition", "method", "calibration_variant"])


def label(name):
    pieces = name.split("/")
    condition = "control" if pieces[1] == "random_control" else "moderate"
    end = {"uncalibrated": "raw", "density_stack": "density", "point_histogram": "point"}.get(
        pieces[3], pieces[3]
    )
    return condition + " / " + pieces[2] + " / " + end


class Sources:
    def __init__(self, root):
        self.root = root
        self.plan = json.loads((root / "configs/phase10.json").read_text())
        self.public = root / self.plan["aggregate_export"]
        if sha(self.public / "manifest.json") != self.plan["aggregate_manifest_sha256"]:
            raise ValueError("Frozen aggregate manifest changed")
        self.manifest = json.loads((self.public / "manifest.json").read_text())
        self.documents = {}
        self.claims = {}

    def document(self, name):
        if name not in self.documents:
            if name not in self.manifest["files"]:
                raise ValueError("Unlisted public aggregate")
            path = self.public / name
            if sha(path) != self.manifest["files"][name]["sha256"]:
                raise ValueError("Aggregate checksum changed")
            self.documents[name] = json.loads(path.read_text())
        return self.documents[name]

    def data(self, name):
        return self.document(name)["data"]

    def claim(self, key, name, location, fmt=".8f"):
        value = pointer(self.document(name), location)
        number, status = scalar(value)
        display = format(number, fmt) if number is not None else formatted(value)
        self.claims[key] = {
            "source": str((self.public / name).relative_to(self.root)),
            "source_sha256": sha(self.public / name),
            "json_pointer": location,
            "original": value,
            "value": number,
            "status": status,
            "format": fmt,
            "display": display,
        }
        return display

    def metric(self, key, file, name, metric, fmt=".8f"):
        rows = self.data(file)["aggregate"]
        index = record_index(rows, family=name, cohort="all")
        return self.claim(key, file, f"/data/aggregate/{index}/metrics/{metric}", fmt)

    def acceptance_claim(self, key, location, fmt):
        bundle = self.root / "data/raw/phase08-acceptance-v1"
        manifest = json.loads((bundle / "manifest.json").read_text())
        expected = self.manifest["input_manifests"]["acceptance"]
        assert sha(bundle / "manifest.json") == expected
        path = bundle / "validation.json"
        assert sha(path) == manifest["files"]["validation.json"]["sha256"]
        value = pointer(json.loads(path.read_text()), location)
        self.claims[key] = {
            "source": str(path.relative_to(self.root)),
            "source_sha256": sha(path),
            "source_manifest_sha256": expected,
            "json_pointer": location,
            "original": value,
            "value": value,
            "status": "finite",
            "format": fmt,
            "display": format(value, fmt),
        }

    def contrast(self, key, file, contrast, first, second, metric):
        rows = self.data(file)["paired"]
        index = record_index(rows, contrast=contrast, first=first, second=second, metric=metric)
        for suffix, path in [
            ("", "difference"),
            ("_low", "uncertainty/interval/0"),
            ("_high", "uncertainty/interval/1"),
        ]:
            self.claim(key + suffix, file, f"/data/paired/{index}/{path}")


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def metric_rows(sources, category):
    rows = []
    for feature in ["F1", "F0"]:
        for cohort in sources.manifest["cohorts"]:
            filename = f"{category}/{feature}/{cohort['id'].replace(':', '_')}.json"
            data = sources.data(filename)
            for group in ["aggregate", "per_seed"]:
                for i, row in enumerate(data[group]):
                    base = {
                        "family": family(row),
                        "cohort": row["cohort"],
                        "seed": row.get("descriptor", {}).get("seed", row.get("seed", "mean")),
                        "rows": row["rows"],
                        "blocks": row["blocks"],
                        "record_status": row["status"],
                        "source_file": filename,
                        "json_pointer": f"/data/{group}/{i}",
                    }
                    for metric, val in (row.get("metrics") or {"": None}).items():
                        number, status = scalar(val)
                        ci = (row.get("uncertainty") or {}).get(metric, {})
                        bounds = ci.get("interval")
                        lo, los = scalar(bounds[0]) if bounds else (None, "not_available")
                        hi, his = scalar(bounds[1]) if bounds else (None, "not_available")
                        rows.append(
                            {
                                **base,
                                "metric": metric,
                                "value": number,
                                "value_status": status,
                                "unit": sources.manifest["definitions"]
                                .get(metric, {})
                                .get("unit", "see frozen definition"),
                                "ci_low": lo,
                                "ci_low_status": los,
                                "ci_high": hi,
                                "ci_high_status": his,
                                "ci_status": ci.get("status", "not_available"),
                            }
                        )
    return rows


def paired_rows(sources, category):
    rows = []
    for feature in ["F1", "F0"]:
        for cohort in sources.manifest["cohorts"]:
            filename = f"{category}/{feature}/{cohort['id'].replace(':', '_')}.json"
            for i, row in enumerate(sources.data(filename)["paired"]):
                val, status = scalar(row["difference"])
                ci = row.get("uncertainty") or {}
                bounds = ci.get("interval")
                lo, los = scalar(bounds[0]) if bounds else (None, "not_available")
                hi, his = scalar(bounds[1]) if bounds else (None, "not_available")
                rows.append(
                    {
                        "first": row["first"],
                        "second": row["second"],
                        "cohort": row["cohort"],
                        "contrast": row["contrast"],
                        "metric": row["metric"],
                        "difference": val,
                        "status": status,
                        "ci_low": lo,
                        "ci_low_status": los,
                        "ci_high": hi,
                        "ci_high_status": his,
                        "ci_status": ci.get("status", "not_available"),
                        "rows": row["rows"],
                        "blocks": row["blocks"],
                        "source_file": filename,
                        "json_pointer": f"/data/paired/{i}",
                    }
                )
    return rows


def build(root, output):
    root, output = Path(root), Path(output)
    output.mkdir(parents=True, exist_ok=False)
    (output / "figures").mkdir()
    s = Sources(root)
    b, p = "benchmark/F1/all.json", "population/F1/all.json"
    control = "F1/random_control/P1/uncalibrated"
    unweighted = "F1/moderate/P1_none/uncalibrated"
    weighted = "F1/moderate/P1_selected/uncalibrated"
    for key, file, fam, metric in [
        ("crps_p1", b, control, "crps"),
        ("crps_b1", b, "F1/random_control/B1/uncalibrated", "crps"),
        ("crps_moderate", b, unweighted, "crps"),
        ("crps_weighted", b, weighted, "crps"),
        ("coverage_raw", b, "F1/moderate/B3/uncalibrated", "coverage_90"),
        ("coverage_global", b, "F1/moderate/B3/global", "coverage_90"),
        ("coverage_group", b, "F1/moderate/B3/group", "coverage_90"),
        ("width_raw", b, "F1/moderate/B3/uncalibrated", "mean_width_90"),
        ("width_global", b, "F1/moderate/B3/global", "mean_width_90"),
        ("width_group", b, "F1/moderate/B3/group", "mean_width_90"),
        ("crps_f0_p1", "benchmark/F0/all.json", "F0/random_control/P1/uncalibrated", "crps"),
        ("nz_p1", p, "F1/random_control/P1/density_stack", "absolute_mean_z_bias"),
        ("nz_b1", p, "F1/random_control/B1/density_stack", "absolute_mean_z_bias"),
        ("g_p1", p, "F1/random_control/P1/density_stack", "geometric_integrated_absolute_error"),
        ("g_b1", p, "F1/random_control/B1/density_stack", "geometric_integrated_absolute_error"),
        ("nz_weighted", p, "F1/moderate/P1_selected/density_stack", "absolute_mean_z_bias"),
        ("nz_unweighted", p, "F1/moderate/P1_none/density_stack", "absolute_mean_z_bias"),
    ]:
        s.metric(key, file, fam, metric)
    for key, file, contrast, first, second, metric in [
        ("shift_crps", b, "C1_moderate", unweighted, control, "crps"),
        ("weighted_crps", b, "C2", weighted, unweighted, "crps"),
        ("weighted_coverage", b, "C2", weighted, unweighted, "absolute_coverage_deviation_90"),
        ("p1_b1_crps", b, "C4", control, "F1/random_control/B1/uncalibrated", "crps"),
        (
            "weighted_nz",
            p,
            "C2",
            "F1/moderate/P1_selected/density_stack",
            "F1/moderate/P1_none/density_stack",
            "absolute_mean_z_bias",
        ),
        (
            "weighted_g",
            p,
            "C2",
            "F1/moderate/P1_selected/density_stack",
            "F1/moderate/P1_none/density_stack",
            "geometric_integrated_absolute_error",
        ),
        (
            "p1_b1_g",
            p,
            "C4",
            "F1/random_control/P1/density_stack",
            "F1/random_control/B1/density_stack",
            "geometric_integrated_absolute_error",
        ),
    ]:
        s.contrast(key, file, contrast, first, second, metric)
    for key, location, fmt in [
        ("objects", "/data/counts/objects", "d"),
        ("blocks", "/data/counts/blocks", "d"),
        ("models", "/data/counts/models", "d"),
        ("calibrated_outputs", "/data/counts/calibrated_outputs", "d"),
        ("estimators", "/data/counts/population_estimators", "d"),
    ]:
        s.claim(key, "overview.json", location, fmt)
    s.claim("evaluation_seconds", "runtime.json", "/data/run/elapsed_seconds", ".2f")
    s.claim("evaluation_rss", "runtime.json", "/data/hardware/process_peak_rss_bytes", "d")
    for key, path, fmt in [
        ("mass_error", "/max_mass_sum_error", ".3g"),
        ("quadrature_error", "/max_quadrature8_16_error", ".3g"),
        ("direct_g_error", "/max_reference_grid_direct_g_difference", ".8f"),
        ("source_grid_change", "/max_source_refinement_g_change", ".8f"),
        ("lens_grid_change", "/max_lens_refinement_integral_change", ".8f"),
    ]:
        s.acceptance_claim(key, path, fmt)
    for key, field in [
        ("raw_source", "raw_source_rows"),
        ("spatial_candidates", "identity_clean_spatial_candidates"),
        ("eligible_reference", "eligible_reference_rows"),
    ]:
        s.claim(key, "survey.json", "/data/selection/" + field, ",d")
    for key, feature, model_id in [
        ("b1_zero_min", "F1", "F1_43_random_control_B1"),
        ("b1_zero_max", "F0", "F0_101_random_control_B1"),
    ]:
        file = f"benchmark/{feature}/all.json"
        rows = s.data(file)["per_seed"]
        index = next(i for i, q in enumerate(rows) if q["descriptor"]["id"] == model_id)
        s.claim(
            key, file, f"/data/per_seed/{index}/density_diagnostics/zero_mass_observed_rows", ",d"
        )
    selection = s.data("survey.json")["selection"]
    macros = {k: v["display"] for k, v in s.claims.items()}
    macros["table_roles"] = table(
        ["Role", "Objects", "Sky blocks"],
        [
            [role, selection["role_counts"][role], selection["role_occupied_groups"][role]]
            for role in ["train", "validation", "calibration", "test", "adaptation"]
        ],
    )
    macros["table_cohorts"] = table(
        ["Frozen test cohort", "Objects", "Sky blocks"],
        [[c["id"], c["rows"], c["blocks"]] for c in s.manifest["cohorts"]],
    )
    subgroup_rows = []
    for cohort in s.manifest["cohorts"]:
        name = f"benchmark/F1/{cohort['id'].replace(':', '_')}.json"
        q = next(q for q in s.data(name)["aggregate"] if q["family"] == control)
        subgroup_rows.append(
            [
                cohort["id"],
                cohort["rows"],
                cohort["blocks"],
                *[
                    formatted(q.get("metrics", {}).get(m))
                    for m in ["crps", "coverage_90", "mean_width_90"]
                ],
            ]
        )
    macros["table_subgroups"] = table(
        ["Test cohort", "N", "Blocks", "CRPS", "Cov90", "Width90"], subgroup_rows
    )
    metrics = [
        "normalized_rmse",
        "crps",
        "coverage_90",
        "mean_width_90",
        "absolute_coverage_deviation_90",
    ]
    macros["table_individual"] = table(
        ["F1 method/source", "nRMSE", "CRPS", "Cov90", "Width90", "AbsDev90"],
        [
            [label(q["family"])] + [formatted(q.get("metrics", {}).get(m)) for m in metrics]
            for q in s.data(b)["aggregate"]
        ],
    )
    metrics = ["absolute_mean_z_bias", "wasserstein_1", "geometric_integrated_absolute_error"]
    macros["table_population"] = table(
        ["F1 method/source/representation", "Abs mean-z bias", "W1", "Int abs g error"],
        [
            [label(q["family"])] + [formatted(q["metrics"].get(m)) for m in metrics]
            for q in s.data(p)["aggregate"]
        ],
    )
    for category in ["benchmark", "population"]:
        write_csv(output / "tables" / f"{category}_all_metrics.csv", metric_rows(s, category))
        write_csv(output / "tables" / f"{category}_all_paired.csv", paired_rows(s, category))
    write_csv(output / "tables/cohorts.csv", s.manifest["cohorts"])
    write_csv(
        output / "tables/roles.csv",
        [
            {"role": role, "rows": rows, "blocks": selection["role_occupied_groups"][role]}
            for role, rows in selection["role_counts"].items()
        ],
    )
    figure_names = [
        "selection_and_spatial_context",
        "frozen_selection_design",
        "redshift_predictions",
        "residual_diagnostics",
        "coverage_and_width",
        "pit_conventions",
        "population_and_geometry",
        "individual_population_tradeoffs",
        "inference_runtime_accuracy",
    ]
    figure_sources = []
    run = root / s.plan["source_run"]
    run_manifest = json.loads((run / "manifest.json").read_text())
    for name in figure_names:
        src = run / "report" / (name + ".png")
        expected = run_manifest["files"]["report/" + name + ".png"]
        assert sha(src) == expected["sha256"]
        shutil.copyfile(src, output / "figures" / (name + ".png"))
        figure_sources.append({"figure": name, "source": str(src.relative_to(root)), **expected})
    for name in ["frozen_training_weights", "conditional_interval_diagnostics"]:
        review = root / "artifacts/phase08-review-v1"
        assert sha(review / "manifest.json") == s.manifest["input_manifests"]["review"]
        src = review / (name + ".png")
        expected = json.loads((review / "manifest.json").read_text())["files"][name + ".png"]
        assert sha(src) == expected["sha256"]
        shutil.copyfile(src, output / "figures" / (name + ".png"))
        figure_sources.append(
            {
                "figure": name,
                "source": str(src.relative_to(root)),
                "sha256": sha(src),
                "bytes": src.stat().st_size,
            }
        )
    template = (root / "paper/manuscript.template.md").read_text()
    references = json.loads((root / "paper/references.json").read_text())
    macros["references"] = "\n\n".join(
        f"[{v['number']}] {v['authors']} ({v['year']}). {v['title']}. "
        f"{v.get('publication', '')} [{v.get('doi', v.get('identifier', 'Primary record'))}]"
        f"({v['url']}). {v.get('note', '')}"
        for v in references
    )
    used = set(re.findall(r"\{\{([a-z0-9_]+)\}\}", template))
    if used - macros.keys():
        raise ValueError("Unresolved manuscript source tokens: " + str(used - macros.keys()))
    manuscript = re.sub(r"\{\{([a-z0-9_]+)\}\}", lambda m: macros[m[1]], template)
    (output / "manuscript.md").write_text(manuscript)
    (output / "claim_ledger.json").write_text(
        json.dumps(
            {
                "phase": "10",
                "evidence_kind": "measured_locked",
                "claims": s.claims,
                "figures": figure_sources,
                "aggregate_manifest_sha256": s.plan["aggregate_manifest_sha256"],
                "limitations": "Copied/frozen values only; no new scientific comparison or metric.",
            },
            indent=2,
            allow_nan=False,
        )
        + "\n"
    )
    print(
        json.dumps(
            {
                "output": str(output),
                "claims": len(s.claims),
                "figures": len(figure_sources),
                "csv_rows": {
                    p.name: sum(1 for _ in csv.DictReader(p.open()))
                    for p in (output / "tables").glob("*.csv")
                },
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build(args.root, args.output)
