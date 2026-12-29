"""Split residual and conservative nonnegative-score global/group CQR intervals."""

import json
from pathlib import Path

import numpy as np

from redshiftlab.errors import RedshiftLabError
from redshiftlab.provenance import digest, json_bytes, read_bounded

LEVELS = (68, 90, 95)
QUANTILES = (0.025, 0.05, 0.16, 0.5, 0.84, 0.95, 0.975)
ENDPOINTS = {68: (2, 4), 90: (1, 5), 95: (0, 6)}


def rank(n, coverage):
    if type(n) is not int or n < 0 or type(coverage) is not int or not 0 < coverage < 100:
        raise RedshiftLabError("Invalid finite-sample rank inputs")
    return (coverage * (n + 1) + 99) // 100


def threshold(scores, coverage):
    s = np.asarray(scores, float)
    if s.ndim != 1 or not np.all(np.isfinite(s)) or np.any(s < 0):
        raise RedshiftLabError("Nonnegative finite calibration scores required")
    k = rank(len(s), coverage)
    return {
        "n": len(s),
        "rank": k,
        "value": None if k > len(s) else float(np.partition(s, k - 1)[k - 1]),
        "status": "unbounded_rank" if k > len(s) else "finite",
    }


def repaired_quantiles(values):
    a = np.asarray(values, float)
    if a.ndim != 2 or a.shape[1] != 7 or not len(a) or not np.all(np.isfinite(a)):
        raise RedshiftLabError("Seven aligned finite raw quantiles required")
    return np.sort(a, axis=1)


class IntervalCalibrator:
    def __init__(self, kind="cqr", *, grouped=False, minimum_group=200):
        if kind not in {"cqr", "absolute"} or grouped and kind != "cqr":
            raise RedshiftLabError("Unsupported interval calibration kind")
        if type(minimum_group) is not int or minimum_group < 1:
            raise RedshiftLabError("Invalid group minimum")
        self.kind, self.grouped, self.minimum_group = kind, grouped, minimum_group
        self.state = None

    def fit(self, y, predictions, *, fit_ids, role, groups=None):
        if role != "calibration":
            raise RedshiftLabError("Thresholds fit calibration labels only")
        y = np.asarray(y, float)
        ids = list(fit_ids)
        if (
            y.ndim != 1
            or not len(y)
            or not np.all(np.isfinite(y))
            or len(ids) != len(y)
            or len(set(ids)) != len(ids)
            or any(type(i) is not int for i in ids)
        ):
            raise RedshiftLabError("Aligned unique exact calibration IDs/labels required")
        if self.kind == "cqr":
            q = repaired_quantiles(predictions)
            if len(q) != len(y):
                raise RedshiftLabError("Misaligned calibration quantiles")
            scores = np.column_stack(
                [
                    np.maximum.reduce([q[:, a] - y, y - q[:, b], np.zeros(len(y))])
                    for a, b in ENDPOINTS.values()
                ]
            )
        else:
            p = np.asarray(predictions, float)
            if p.shape != y.shape or not np.all(np.isfinite(p)):
                raise RedshiftLabError("Invalid calibration points")
            scores = np.repeat(np.abs(y - p)[:, None], 3, axis=1)
        global_t = {str(level): threshold(scores[:, j], level) for j, level in enumerate(LEVELS)}
        group_t = {}
        if self.grouped:
            g = np.asarray(groups)
            if g.shape != y.shape or not set(g).issubset({"r_bright", "r_faint", "invalid_r"}):
                raise RedshiftLabError("Invalid deployment-available group registry")
            for name in ("r_bright", "r_faint", "invalid_r"):
                keep = g == name
                n = int(keep.sum())
                group_t[name] = {
                    "n": n,
                    "status": "fitted_group" if n >= self.minimum_group else "global_fallback",
                    "thresholds": {
                        str(level): threshold(scores[keep, j], level)
                        for j, level in enumerate(LEVELS)
                    }
                    if n >= self.minimum_group
                    else global_t,
                }
        self.state = {
            "version": 1,
            "kind": self.kind,
            "grouped": self.grouped,
            "minimum_group": self.minimum_group,
            "fit_role": "calibration",
            "fit_rows": len(y),
            "fit_ids_sha256": digest(json_bytes(sorted(ids))),
            "score_convention": "max(lower-z,z-upper,0)"
            if self.kind == "cqr"
            else "absolute point residual",
            "rank": "ceil((n+1)*coverage_percent/100), exact integer arithmetic",
            "impossible_rank": "unbounded; no support clipping",
            "global": global_t,
            "groups": group_t,
        }
        return self

    def predict(self, predictions, *, groups=None):
        if self.state is None:
            raise RedshiftLabError("Unfitted interval calibrator")
        if self.kind == "cqr":
            q = repaired_quantiles(predictions)
            n = len(q)
        else:
            p = np.asarray(predictions, float)
            if p.ndim != 1 or not len(p) or not np.all(np.isfinite(p)):
                raise RedshiftLabError("Invalid prediction points")
            n = len(p)
        g = np.asarray(groups) if self.grouped else np.repeat("global", n)
        if g.shape != (n,) or self.grouped and not set(g).issubset(self.state["groups"]):
            raise RedshiftLabError("Misaligned/unknown prediction groups")
        result = np.empty((n, 3, 2))
        fallback = np.zeros(n, bool)
        for j, level in enumerate(LEVELS):
            values = []
            for name in g:
                entry = self.state["groups"][name] if self.grouped else None
                t = (entry["thresholds"] if entry else self.state["global"])[str(level)]
                values.append(np.inf if t["value"] is None else t["value"])
            radius = np.asarray(values)
            a, b = ENDPOINTS[level]
            lower, upper = (q[:, a], q[:, b]) if self.kind == "cqr" else (p, p)
            result[:, j, 0] = lower - radius
            result[:, j, 1] = upper + radius
        if self.grouped:
            fallback = np.array(
                [self.state["groups"][name]["status"] == "global_fallback" for name in g]
            )
        return result, fallback

    def save(self, path):
        if self.state is None:
            raise RedshiftLabError("Unfitted calibrator")
        with Path(path).open("xb") as f:
            f.write(json_bytes(self.state))
        Path(path).chmod(0o600)

    @classmethod
    def load(cls, path):
        state = json.loads(read_bounded(Path(path), 65536))
        if state.get("version") != 1 or state.get("fit_role") != "calibration":
            raise RedshiftLabError("Invalid calibrator state")
        obj = cls(state["kind"], grouped=state["grouped"], minimum_group=state["minimum_group"])
        for entry in [state["global"], *[v["thresholds"] for v in state["groups"].values()]]:
            if set(entry) != {str(v) for v in LEVELS}:
                raise RedshiftLabError("Incomplete nominal levels")
            for level, value in entry.items():
                if value["rank"] != rank(value["n"], int(level)) or (
                    value["value"] is not None
                    and (not np.isfinite(value["value"]) or value["value"] < 0)
                ):
                    raise RedshiftLabError("Invalid finite rank/threshold")
        obj.state = state
        return obj


def interval_metrics(y, intervals):
    y, a = np.asarray(y, float), np.asarray(intervals, float)
    if (
        y.ndim != 1
        or not len(y)
        or a.shape != (len(y), 3, 2)
        or not np.all(np.isfinite(y))
        or np.any(np.isnan(a))
        or np.any(a[:, :, 0] > a[:, :, 1])
    ):
        raise RedshiftLabError("Invalid aligned intervals")
    result = {}
    arrays = {}
    for j, level in enumerate(LEVELS):
        covered = (y >= a[:, j, 0]) & (y <= a[:, j, 1])
        width = a[:, j, 1] - a[:, j, 0]
        infinite = int(np.isinf(width).sum())
        result[str(level)] = {
            "coverage": float(covered.mean()),
            "absolute_coverage_deviation": abs(float(covered.mean()) - level / 100),
            "mean_width": None if infinite else float(width.mean()),
            "width_status": "unbounded" if infinite else "finite",
            "unbounded_rows": infinite,
            "rows": len(y),
            "retained_fraction": 1.0,
        }
        arrays[f"covered_{level}"] = covered
        arrays[f"width_{level}"] = width
    return result, arrays
