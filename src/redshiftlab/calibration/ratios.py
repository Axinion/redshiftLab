"""Group-cross-fitted calibrated domain classifiers and explicit prior-corrected ratios."""

import json
import zipfile
from pathlib import Path

import numpy as np
import sklearn
from scipy.special import expit
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from threadpoolctl import threadpool_limits

from redshiftlab.errors import RedshiftLabError
from redshiftlab.models.baselines import matrix
from redshiftlab.provenance import digest, json_bytes, read_bounded


def odds_ratio(log_odds, source_prior=0.5, target_prior=0.5):
    if (
        not 0 < source_prior < 1
        or not 0 < target_prior < 1
        or abs(source_prior + target_prior - 1) > 1e-12
    ):
        raise RedshiftLabError("Invalid effective domain priors")
    with np.errstate(over="ignore"):
        result = np.exp(np.asarray(log_odds, float)) * source_prior / target_prior
    if not np.all(np.isfinite(result)) or np.any(result <= 0):
        raise RedshiftLabError("Nonfinite/nonpositive density ratio; no hidden clipping")
    return result


def weight_summary(values, cap=None):
    raw = np.asarray(values, float)
    if raw.ndim != 1 or not len(raw) or not np.all(np.isfinite(raw)) or np.any(raw <= 0):
        raise RedshiftLabError("Expected finite positive training ratios")
    clipped = raw if cap is None else np.minimum(raw, cap)
    if cap is not None and (not np.isfinite(cap) or cap <= 0):
        raise RedshiftLabError("Invalid weight cap")
    mean = float(clipped.mean())
    weights = clipped / mean
    return weights, {
        "rows": len(raw),
        "cap": cap,
        "global_normalization_mean": mean,
        "normalized_mean": float(weights.mean()),
        "ess": float(clipped.sum() ** 2 / np.sum(clipped**2)),
        "ess_fraction": float(clipped.sum() ** 2 / np.sum(clipped**2) / len(raw)),
        "clipped_rows": int(np.sum(raw > cap)) if cap is not None else 0,
        "removed_weight_fraction": float(1 - clipped.sum() / raw.sum()),
        "raw_quantiles": np.quantile(raw, [0, 0.5, 0.9, 0.99, 1]).tolist(),
        "normalized_quantiles": np.quantile(weights, [0, 0.5, 0.9, 0.99, 1]).tolist(),
    }


def balanced_weights(y):
    y = np.asarray(y, int)
    counts = np.bincount(y, minlength=2)
    if len(counts) != 2 or np.any(counts == 0):
        raise RedshiftLabError("Both domain classes required")
    return len(y) / (2 * counts[y])


def group_folds(groups, seed):
    groups = np.asarray(groups)
    unique, counts = np.unique(groups, return_counts=True)
    if len(unique) < 3:
        raise RedshiftLabError("Three occupied source/adaptation blocks required")
    rng = np.random.default_rng(seed)
    permutation = rng.permutation(len(unique))
    total = np.zeros(3, int)
    mapping = {}
    for j in sorted(permutation, key=lambda i: -counts[i]):
        fold = int(np.argmin(total))
        mapping[int(unique[j])] = fold
        total[fold] += counts[j]
    return np.asarray([mapping[int(g)] for g in groups]), mapping


def domain_metrics(labels, logits):
    y = np.asarray(labels, int)
    raw = np.asarray(logits, float)
    w = balanced_weights(y)
    p = expit(raw)
    return {
        "balanced_log_loss": float(np.average(np.logaddexp(0, raw) - y * raw, weights=w)),
        "balanced_brier": float(np.average((p - y) ** 2, weights=w)),
        "auc": float(roc_auc_score(y, p, sample_weight=w)),
        "source_rows": int(np.sum(y == 0)),
        "target_rows": int(np.sum(y == 1)),
        "effective_priors": [0.5, 0.5],
    }


class DomainRatio:
    def __init__(self, settings, seed=17):
        self.settings, self.seed = settings, seed
        self.arrays = {}
        self.state = None

    def _raw(self, x, fold):
        result = np.full(len(x), self.arrays[f"base_{fold}"][0])
        for t in range(self.settings["max_iter"]):
            nodes = self.arrays[f"tree_{fold}_{t}"]
            ix = np.zeros(len(x), int)
            for _ in range(len(nodes)):
                active = np.flatnonzero(nodes[ix, 5] == 0)
                if not len(active):
                    break
                r = nodes[ix[active]]
                left = x[active, r[:, 1].astype(int)] <= r[:, 2]
                ix[active] = np.where(left, r[:, 3], r[:, 4]).astype(int)
            else:
                raise RedshiftLabError("Invalid cyclic domain tree")
            result += nodes[ix, 0]
        return result

    def fit(self, source, target, *, source_ids, target_ids, source_groups, target_groups):
        x, z = matrix(source), matrix(target)
        if (
            x.shape[1] != z.shape[1]
            or set(source_ids) & set(target_ids)
            or set(source_groups) & set(target_groups)
        ):
            raise RedshiftLabError("Source/target identity or group overlap")
        for ids, n in ((source_ids, len(x)), (target_ids, len(z))):
            if len(ids) != n or len(set(ids)) != n or any(type(i) is not int for i in ids):
                raise RedshiftLabError("Exact aligned domain IDs required")
        sf, sm = group_folds(source_groups, self.seed)
        tf, tm = group_folds(target_groups, self.seed + 1)
        all_x = np.concatenate([x, z])
        labels = np.r_[np.zeros(len(x), int), np.ones(len(z), int)]
        folds = np.r_[sf, tf]
        ids = np.array([*source_ids, *target_ids], dtype=np.int64)
        raw_oof = np.empty(len(labels))
        cal_oof = np.empty(len(labels))
        records = []
        self.arrays = {}
        with threadpool_limits(limits=1):
            for hold in range(3):
                fit = folds == (hold + 2) % 3
                cal = folds == (hold + 1) % 3
                test = folds == hold
                parameters = {
                    k: v
                    for k, v in self.settings.items()
                    if k not in {"folds", "platt_C", "balanced_effective_priors"}
                }
                model = HistGradientBoostingClassifier(
                    early_stopping=False,
                    categorical_features=None,
                    random_state=self.seed + hold,
                    **parameters,
                )
                model.fit(all_x[fit], labels[fit], sample_weight=balanced_weights(labels[fit]))
                self.arrays[f"base_{hold}"] = model._baseline_prediction.ravel().copy()
                for j, predictors in enumerate(model._predictors):
                    nodes = predictors[0].nodes
                    if np.any(nodes["is_categorical"]):
                        raise RedshiftLabError("Numeric domain trees only")
                    self.arrays[f"tree_{hold}_{j}"] = np.column_stack(
                        [
                            nodes[k]
                            for k in (
                                "value",
                                "feature_idx",
                                "num_threshold",
                                "left",
                                "right",
                                "is_leaf",
                            )
                        ]
                    )
                exported = self._raw(all_x, hold)
                error = float(np.max(np.abs(exported - model.decision_function(all_x))))
                if error > 1e-12:
                    raise RedshiftLabError("Domain tree export differs from sklearn")
                platt = LogisticRegression(C=self.settings["platt_C"], solver="lbfgs", max_iter=300)
                platt.fit(
                    exported[cal, None], labels[cal], sample_weight=balanced_weights(labels[cal])
                )
                if platt.n_iter_[0] >= 300:
                    raise RedshiftLabError("Domain probability calibration did not converge")
                coeff = np.array([platt.coef_[0, 0], platt.intercept_[0]])
                self.arrays[f"platt_{hold}"] = coeff
                calibrated = coeff[0] * exported + coeff[1]
                raw_oof[test] = exported[test]
                cal_oof[test] = calibrated[test]
                records.append(
                    {
                        "holdout_fold": hold,
                        "fit_fold": (hold + 2) % 3,
                        "domain_calibration_fold": (hold + 1) % 3,
                        "fit_ids_sha256": digest(json_bytes(sorted(ids[fit].tolist()))),
                        "domain_calibration_ids_sha256": digest(
                            json_bytes(sorted(ids[cal].tolist()))
                        ),
                        "held_ids_sha256": digest(json_bytes(sorted(ids[test].tolist()))),
                        "raw_holdout": domain_metrics(labels[test], exported[test]),
                        "calibrated_holdout": domain_metrics(labels[test], calibrated[test]),
                        "export_max_error": error,
                        "platt_slope": float(coeff[0]),
                        "platt_intercept": float(coeff[1]),
                    }
                )
        self.state = {
            "version": 1,
            "kind": "crossfit_domain_ratio",
            "settings": self.settings,
            "seed": self.seed,
            "sklearn_version": sklearn.__version__,
            "n_features": x.shape[1],
            "source_ids_sha256": digest(json_bytes(sorted(source_ids))),
            "target_ids_sha256": digest(json_bytes(sorted(target_ids))),
            "source_group_map": {str(k): v for k, v in sm.items()},
            "target_group_map": {str(k): v for k, v in tm.items()},
            "source_prior": 0.5,
            "target_prior": 0.5,
            "prior_correction": 1.0,
            "folds": records,
            "limitations": (
                "Three adaptation blocks; one target block per subrole. "
                "Estimated ratios, no exact guarantee."
            ),
        }
        return {
            "source_fold": sf,
            "target_fold": tf,
            "source_ratio": odds_ratio(cal_oof[: len(x)]),
            "domain_labels": labels,
            "raw_oof_logit": raw_oof,
            "calibrated_oof_logit": cal_oof,
            "source_ids": np.asarray(source_ids, dtype=np.int64),
            "target_ids": np.asarray(target_ids, dtype=np.int64),
        }

    def predict(self, x):
        if self.state is None:
            raise RedshiftLabError("Unfitted ratio estimator")
        x = matrix(x, self.state["n_features"])
        ratios = []
        for fold in range(3):
            coeff = self.arrays[f"platt_{fold}"]
            logit = coeff[0] * self._raw(x, fold) + coeff[1]
            ratios.append(odds_ratio(logit, self.state["source_prior"], self.state["target_prior"]))
        return np.mean(ratios, axis=0)

    def replay_source(self, x, folds):
        x = matrix(x, self.state["n_features"])
        folds = np.asarray(folds)
        out = np.empty(len(x))
        if folds.shape != (len(x),) or not set(folds).issubset({0, 1, 2}):
            raise RedshiftLabError("Invalid OOF alignment")
        for f in range(3):
            keep = folds == f
            coeff = self.arrays[f"platt_{f}"]
            if keep.any():
                out[keep] = odds_ratio(coeff[0] * self._raw(x[keep], f) + coeff[1])
        return out

    def save(self, path):
        if self.state is None:
            raise RedshiftLabError("Unfitted ratio")
        path = Path(path)
        path.mkdir(parents=True, exist_ok=False)
        np.savez_compressed(path / "state.npz", **self.arrays)
        (path / "model.json").write_bytes(
            json_bytes({**self.state, "state_sha256": digest((path / "state.npz").read_bytes())})
        )

    @classmethod
    def load(cls, path):
        path = Path(path)
        state = json.loads(read_bounded(path / "model.json", 65536))
        payload = read_bounded(path / "state.npz", 8_000_000)
        if (
            state.get("version") != 1
            or state.get("kind") != "crossfit_domain_ratio"
            or state.get("sklearn_version") != sklearn.__version__
            or digest(payload) != state.get("state_sha256")
        ):
            raise RedshiftLabError("Ratio artifact integrity/version mismatch")
        with zipfile.ZipFile(path / "state.npz") as z:
            if sum(i.file_size for i in z.infolist()) > 32_000_000:
                raise RedshiftLabError("Expanded ratio state too large")
        obj = cls(state["settings"], state["seed"])
        obj.state = state
        with np.load(path / "state.npz", allow_pickle=False) as d:
            obj.arrays = {k: d[k] for k in d.files}
        if any(not np.all(np.isfinite(a)) for a in obj.arrays.values()):
            raise RedshiftLabError("Nonfinite ratio state")
        return obj
