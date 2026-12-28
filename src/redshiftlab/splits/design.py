"""Seeded spatial allocation and covariate-only controlled selection."""

import numpy as np
from scipy.special import expit

from redshiftlab.data.schema import parse_int64
from redshiftlab.errors import RedshiftLabError
from redshiftlab.provenance import digest, json_bytes

ROLES = ("train", "validation", "calibration", "test", "adaptation")
FRACTIONS = (0.55, 0.15, 0.10, 0.15, 0.05)
CONDITIONS = ("moderate", "severe", "support_gap")


def exact_ids(values):
    ids = np.asarray(
        [parse_int64(str(v), "target_id", identifier=True) for v in values], dtype=np.int64
    )
    if len(set(ids.tolist())) != len(ids):
        raise RedshiftLabError("Selection/partition identities must be unique")
    return ids


def assign_groups(groups, *, seed: int):
    g = np.asarray(groups)
    if g.ndim != 1 or g.dtype.kind not in "iu" or np.any(g < 0):
        raise RedshiftLabError("Spatial groups must be nonnegative integer IDs")
    unique, counts = np.unique(g, return_counts=True)
    if len(unique) < 2 * len(ROLES):
        raise RedshiftLabError("Need at least ten occupied groups for two whole blocks per role")
    rng = np.random.default_rng(seed)
    shuffled = rng.permutation(len(unique))
    allocation = {}
    totals = np.zeros(len(ROLES), dtype=np.int64)
    # Two initial whole groups per role; remaining groups balance pre-quality counts.
    for j, index in enumerate(shuffled[: 2 * len(ROLES)]):
        role = j % len(ROLES)
        allocation[int(unique[index])] = ROLES[role]
        totals[role] += counts[index]
    target = np.asarray(FRACTIONS) * counts.sum()
    order = sorted(shuffled[2 * len(ROLES) :].tolist(), key=lambda i: (-int(counts[i]), int(i)))
    for index in order:
        role = int(np.argmin(totals / target))
        allocation[int(unique[index])] = ROLES[role]
        totals[role] += counts[index]
    return allocation


def fit_selection_design(ids, magnitudes, *, role: str, seed: int = 20261225):
    if role != "train":
        raise RedshiftLabError("Selection thresholds may fit only the unselected training pool")
    ids = exact_ids(ids)
    m = np.asarray(magnitudes, dtype=float)
    if m.shape != ids.shape or not len(ids):
        raise RedshiftLabError("Invalid training selection design rows")
    valid = m[np.isfinite(m)]
    if len(valid) < 4:
        raise RedshiftLabError("Too few valid training magnitudes")
    q25, median, q75 = np.quantile(valid, [0.25, 0.5, 0.75])
    iqr = q75 - q25
    if not np.isfinite(iqr) or iqr <= 0:
        raise RedshiftLabError("Training magnitude IQR is zero/invalid; amend explicitly")
    edges = np.unique(np.quantile(valid, np.linspace(0, 1, 21)[1:-1])).tolist()
    return {
        "design_version": 1,
        "fit_role": "train",
        "fit_rows": len(ids),
        "fit_ids_sha256": digest(json_bytes(sorted(ids.tolist()))),
        "seed": seed,
        "m50": float(median),
        "iqr": float(iqr),
        "q75": float(q75),
        "moderate_floor": 0.25,
        "moderate_slope": 2.0,
        "severe_floor": 0.05,
        "severe_slope": 4.0,
        "bin_edges": [None, *edges, None],
        "units": "extinction-corrected r AB magnitude",
        "invalid_magnitude_probability": 1.0,
        "support_gap": "zero only for finite m_r > training q75",
        "scope": "Selection design only; no preprocessing/model/calibrator/ratio fitted",
    }


def probabilities(magnitudes, design, condition: str, *, role: str):
    if role not in {"train", "calibration"}:
        raise RedshiftLabError("Controlled selection may affect only training/calibration sources")
    if design.get("fit_role") != "train" or design.get("design_version") != 1:
        raise RedshiftLabError("Selection design must be frozen on train")
    if condition not in CONDITIONS:
        raise RedshiftLabError("Unknown selection condition")
    m = np.asarray(magnitudes, dtype=float)
    valid = np.isfinite(m)
    p = np.ones(m.shape, dtype=float)
    if condition == "support_gap":
        p[valid] = (m[valid] <= design["q75"]).astype(float)
    else:
        floor = design[f"{condition}_floor"]
        slope = design[f"{condition}_slope"]
        p[valid] = floor + (1 - floor) * expit(-slope * (m[valid] - design["m50"]) / design["iqr"])
    if not np.all(np.isfinite(p) & (p >= 0) & (p <= 1)):
        raise RedshiftLabError("Invalid acceptance probabilities")
    return p


def magnitude_groups(magnitudes, design):
    m = np.asarray(magnitudes, dtype=float)
    return np.where(
        ~np.isfinite(m), "invalid_r", np.where(m <= design["m50"], "r_bright", "r_faint")
    )


def make_selection(ids, magnitudes, design, condition, seed, *, role):
    ids = exact_ids(ids)
    m = np.asarray(magnitudes, dtype=float)
    if m.shape != ids.shape:
        raise RedshiftLabError("Selection identity/covariate shape mismatch")
    order = np.argsort(ids)
    ids = ids[order]
    m = m[order]
    p = probabilities(m, design, condition, role=role)
    rolecode = {"train": 0, "calibration": 1}[role]
    conditioncode = CONDITIONS.index(condition) + 1
    rng = np.random.default_rng(np.random.SeedSequence([seed, rolecode, conditioncode, 0]))
    selected = rng.random(len(ids)) < p
    n = int(selected.sum())
    control = np.zeros(len(ids), dtype=bool)
    crng = np.random.default_rng(np.random.SeedSequence([seed, rolecode, conditioncode, 1]))
    if n:
        control[crng.choice(len(ids), size=n, replace=False)] = True
    if np.any(p[selected] <= 0):
        raise RedshiftLabError("A zero-probability row was selected")
    weights = 1 / p[selected]
    ess = float(weights.sum() ** 2 / np.square(weights).sum()) if n else None
    tags = magnitude_groups(m, design)
    group_counts = {
        tag: int(np.sum(selected & (tags == tag))) for tag in ("r_bright", "r_faint", "invalid_r")
    }
    summary = {
        "role": role,
        "condition": condition,
        "seed": seed,
        "parent_rows": len(ids),
        "selected_rows": n,
        "matched_control_rows": int(control.sum()),
        "expected_selected_rows": float(p.sum()),
        "p_min": float(p.min()) if len(p) else None,
        "p_max": float(p.max()) if len(p) else None,
        "zero_probability_rows": int((p == 0).sum()),
        "group_counts": group_counts,
        "oracle_acceptance_ess": ess,
        "oracle_weight_scope": "Artificial acceptance diagnostic; no estimated ratio fit",
        "calibration_group_fallbacks": {tag: (count < 200) for tag, count in group_counts.items()}
        if role == "calibration"
        else {},
    }
    return {
        "target_id": ids,
        "acceptance_probability": p,
        "selected": selected,
        "matched_control": control,
        "control_inclusion_probability": np.full(len(ids), n / len(ids) if len(ids) else 0),
    }, summary


def overlap_summary(parent_magnitudes, selected, adaptation_magnitudes, design):
    m = np.asarray(parent_magnitudes, dtype=float)
    a = np.asarray(adaptation_magnitudes, dtype=float)
    edges = np.array(
        [
            -np.inf if i == 0 else np.inf if i == len(design["bin_edges"]) - 1 else x
            for i, x in enumerate(design["bin_edges"])
        ]
    )
    full = np.histogram(m[np.isfinite(m)], bins=edges)[0]
    source = np.histogram(m[np.asarray(selected) & np.isfinite(m)], bins=edges)[0]
    target = np.histogram(a[np.isfinite(a)], bins=edges)[0]
    return {
        "bin_edges": design["bin_edges"],
        "training_parent_counts": full.tolist(),
        "selected_source_counts": source.tolist(),
        "adaptation_counts": target.tolist(),
        "adaptation_occupied_source_empty_bins": int(np.sum((target > 0) & (source == 0))),
        "adaptation_above_gap_threshold": int(np.sum(np.isfinite(a) & (a > design["q75"]))),
        "invalid_training_magnitudes": int((~np.isfinite(m)).sum()),
        "invalid_adaptation_magnitudes": int((~np.isfinite(a)).sum()),
        "scope": "Source/adaptation covariates only; no final-test covariates or labels",
    }
