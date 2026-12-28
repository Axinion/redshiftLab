"""B0–B3 adapters with non-executable JSON/NPZ numerical persistence."""

import json
from pathlib import Path

import numpy as np
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.neighbors import NearestNeighbors
from threadpoolctl import threadpool_limits

from redshiftlab.errors import RedshiftLabError
from redshiftlab.provenance import digest, json_bytes, read_bounded


def matrix(x, features=None):
    x = np.asarray(x, dtype=np.float32)
    if x.ndim != 2 or not len(x) or not x.shape[1] or not np.all(np.isfinite(x)):
        raise RedshiftLabError("Nonempty finite feature matrix required")
    if features is not None and x.shape[1] != features:
        raise RedshiftLabError("Model feature width mismatch")
    return x


def histogram_median(masses, edges):
    cdf = np.cumsum(masses, axis=1)
    j = np.argmax(cdf >= 0.5, axis=1)
    before = np.where(j > 0, cdf[np.arange(len(j)), np.maximum(j - 1, 0)], 0)
    return edges[j] + (0.5 - before) / masses[np.arange(len(j)), j] * np.diff(edges)[j]


class Baseline:
    def __init__(self, method, *, settings=None, seed=17, edges=None, batch_rows=256):
        if method not in {"B0", "B1", "B2", "B3"}:
            raise RedshiftLabError("Unknown baseline")
        if type(batch_rows) is not int or not 1 <= batch_rows <= 1024:
            raise RedshiftLabError("Prediction batch must be 1–1024")
        self.method, self.settings, self.seed = method, settings or {}, seed
        self.edges = np.asarray(edges if edges is not None else np.linspace(0.001, 1.5, 151))
        if (
            self.edges.ndim != 1
            or len(self.edges) < 2
            or not np.all(np.isfinite(self.edges))
            or np.any(np.diff(self.edges) <= 0)
        ):
            raise RedshiftLabError("Invalid histogram edges")
        self.batch_rows, self.arrays, self.metadata = batch_rows, {}, None

    def fit(self, x, y, *, fit_ids, role):
        if role != "train":
            raise RedshiftLabError("Models may fit only the designated train role")
        x, y = matrix(x), np.asarray(y, float)
        ids = list(fit_ids)
        if (
            y.shape != (len(x),)
            or not np.all(np.isfinite(y))
            or np.any(y < self.edges[0])
            or np.any(y > self.edges[-1])
            or len(ids) != len(x)
            or any(type(i) is not int for i in ids)
            or len(set(ids)) != len(ids)
        ):
            raise RedshiftLabError("Invalid aligned training labels/support/exact IDs")
        self.arrays = {}
        self.metadata = {
            "version": 1,
            "method": self.method,
            "settings": self.settings,
            "seed": self.seed,
            "n_features": x.shape[1],
            "fit_rows": len(x),
            "fit_role": role,
            "fit_ids_sha256": digest(json_bytes(sorted(ids))),
            "sklearn_version": sklearn.__version__,
            "edges": self.edges.tolist(),
            "batch_rows": self.batch_rows,
            "output": {
                "B0": "point",
                "B1": "bin_masses_piecewise_uniform_and_median",
                "B2": "point",
                "B3": "ordered_quantiles_no_pdf",
            }[self.method],
        }
        if self.method == "B0":
            self.arrays["median"] = np.array([np.median(y)])
        elif self.method == "B1":
            k = self.settings["k"]
            if type(k) is not int or not 1 <= k <= len(y):
                raise RedshiftLabError("k exceeds training rows or is invalid")
            # Fixed exact-ID order makes repeated-distance ties repeatable with the pinned library.
            order = np.argsort(np.asarray(ids, dtype=np.int64))
            self.arrays = {"x": x[order], "y": y[order]}
            self._index()
        else:
            quantiles = self.settings.get("quantiles", [0.5]) if self.method == "B3" else [None]
            if self.method == "B3" and (not np.all(np.diff(quantiles) > 0) or 0.5 not in quantiles):
                raise RedshiftLabError("Quantile grid must increase and include median")
            max_error = 0.0
            with threadpool_limits(limits=1):
                for j, q in enumerate(quantiles):
                    params = {
                        key: value for key, value in self.settings.items() if key != "quantiles"
                    }
                    model = HistGradientBoostingRegressor(
                        loss="quantile" if q is not None else "squared_error",
                        quantile=q,
                        early_stopping=False,
                        categorical_features=None,
                        random_state=self.seed,
                        **params,
                    ).fit(x, y)
                    self.arrays[f"baseline_{j}"] = model._baseline_prediction.ravel().copy()
                    for t, predictor in enumerate(model._predictors):
                        nodes = predictor[0].nodes
                        if np.any(nodes["is_categorical"]):
                            raise RedshiftLabError("Portable exporter supports numeric trees only")
                        self.arrays[f"tree_{j}_{t}"] = np.column_stack(
                            [
                                nodes[key]
                                for key in (
                                    "value",
                                    "feature_idx",
                                    "num_threshold",
                                    "left",
                                    "right",
                                    "is_leaf",
                                )
                            ]
                        )
                    error = np.max(np.abs(model.predict(x) - self._boost_predict(x, j)))
                    max_error = max(max_error, float(error))
                    if error > 1e-12:
                        raise RedshiftLabError("Portable tree prediction disagrees with sklearn")
            self.metadata["portable_training_prediction_max_abs_error"] = max_error
        return self

    def _index(self):
        self.index = NearestNeighbors(
            n_neighbors=self.settings["k"], algorithm="kd_tree", metric="euclidean", n_jobs=1
        ).fit(self.arrays["x"])

    def _check(self, x):
        if self.metadata is None:
            raise RedshiftLabError("Model is not fitted")
        return matrix(x, self.metadata["n_features"])

    def predict_distribution(self, x):
        x = self._check(x)
        if self.method != "B1":
            raise RedshiftLabError("This baseline has no predictive distribution")
        result = np.zeros((len(x), len(self.edges) - 1))
        for start in range(0, len(x), self.batch_rows):
            stop = min(start + self.batch_rows, len(x))
            neighbors = self.index.kneighbors(x[start:stop], return_distance=False)
            z = self.arrays["y"][neighbors]
            bins = np.minimum(np.searchsorted(self.edges, z, side="right") - 1, result.shape[1] - 1)
            np.add.at(
                result,
                (np.arange(start, stop).repeat(z.shape[1]), bins.ravel()),
                1 / self.settings["k"],
            )
        return result

    def _boost_predict(self, x, j):
        result = np.full(len(x), self.arrays[f"baseline_{j}"][0])
        for t in range(self.settings["max_iter"]):
            nodes = self.arrays[f"tree_{j}_{t}"]
            indices = np.zeros(len(x), dtype=int)
            for _ in range(len(nodes)):
                active = np.flatnonzero(nodes[indices, 5] == 0)
                if not len(active):
                    break
                rows = nodes[indices[active]]
                left = x[active, rows[:, 1].astype(int)] <= rows[:, 2]
                indices[active] = np.where(left, rows[:, 3], rows[:, 4]).astype(int)
            else:
                raise RedshiftLabError("Invalid cyclic tree state")
            result += nodes[indices, 0]
        return result

    def predict_quantiles(self, x, *, repair=True):
        x = self._check(x)
        if self.method != "B3":
            raise RedshiftLabError("Only B3 exposes quantiles")
        raw = np.column_stack(
            [self._boost_predict(x, j) for j in range(len(self.settings["quantiles"]))]
        )
        return np.sort(raw, axis=1) if repair else raw

    def predict_point(self, x):
        x = self._check(x)
        if self.method == "B0":
            return np.full(len(x), self.arrays["median"][0])
        if self.method == "B1":
            return histogram_median(self.predict_distribution(x), self.edges)
        if self.method == "B2":
            return self._boost_predict(x, 0)
        return self.predict_quantiles(x)[:, self.settings["quantiles"].index(0.5)]

    def save(self, directory):
        if self.metadata is None:
            raise RedshiftLabError("Cannot save unfitted model")
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=False)
        with (directory / "state.npz").open("xb") as f:
            np.savez_compressed(f, **self.arrays)
        metadata = {**self.metadata, "state_sha256": digest((directory / "state.npz").read_bytes())}
        (directory / "model.json").write_bytes(json_bytes(metadata))

    @classmethod
    def load(cls, directory):
        """Read bounded numeric state, never Python executable serialization."""
        directory = Path(directory)
        meta = json.loads(read_bounded(directory / "model.json", 65536))
        payload = read_bounded(directory / "state.npz", 32_000_000)
        if (
            meta.get("version") != 1
            or meta.get("fit_role") != "train"
            or digest(payload) != meta.get("state_sha256")
            or meta.get("sklearn_version") != sklearn.__version__
        ):
            raise RedshiftLabError("Model state/version/library integrity mismatch")
        import zipfile

        with zipfile.ZipFile(directory / "state.npz") as z:
            if sum(i.file_size for i in z.infolist()) > 64_000_000:
                raise RedshiftLabError("Model expanded state exceeds memory bound")
        model = cls(
            meta["method"],
            settings=meta["settings"],
            seed=meta["seed"],
            edges=meta["edges"],
            batch_rows=meta["batch_rows"],
        )
        with np.load(directory / "state.npz", allow_pickle=False) as saved:
            model.arrays = {key: saved[key] for key in saved.files}
        if any(not np.all(np.isfinite(a)) for a in model.arrays.values()):
            raise RedshiftLabError("Nonfinite model state")
        model.metadata = meta
        if model.method == "B1":
            model._index()
        return model
