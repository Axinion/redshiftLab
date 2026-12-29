"""Small CPU mixture-density network with normalized truncated Gaussian components."""

import json
import zipfile
from pathlib import Path

import numpy as np
from scipy.special import expit, logsumexp, ndtr
from threadpoolctl import threadpool_limits

from redshiftlab.errors import RedshiftLabError
from redshiftlab.models.baselines import matrix
from redshiftlab.probability import unit_probability
from redshiftlab.provenance import digest, json_bytes, read_bounded


def normal_interval(low, high):
    """Stable standard-normal interval probability, including far upper tails."""
    return np.where(low >= 0, ndtr(-low) - ndtr(-high), ndtr(high) - ndtr(low))


class MixtureDensity:
    def __init__(
        self,
        *,
        components=3,
        hidden=(64, 64),
        support=(0.001, 1.5),
        scale_bounds=(0.005, 0.5),
        seed=17,
        batch_rows=256,
    ):
        if type(components) is not int or not 1 <= components <= 5:
            raise RedshiftLabError("Invalid component count")
        if len(hidden) != 2 or any(type(n) is not int or not 2 <= n <= 128 for n in hidden):
            raise RedshiftLabError("Expected two bounded hidden layers")
        if (
            len(support) != 2
            or not np.all(np.isfinite(support))
            or support[0] >= support[1]
            or len(scale_bounds) != 2
            or not 0 < scale_bounds[0] < scale_bounds[1]
            or scale_bounds[1] > (support[1] - support[0])
        ):
            raise RedshiftLabError("Invalid density support/scales")
        if type(batch_rows) is not int or not 1 <= batch_rows <= 512:
            raise RedshiftLabError("Invalid prediction batch size")
        self.k, self.hidden, self.support = components, list(hidden), list(support)
        self.scale_bounds, self.seed, self.batch_rows = list(scale_bounds), seed, batch_rows
        self.arrays, self.metadata = {}, None

    def initialize(self, x, y):
        self.n_features = x.shape[1]
        rng = np.random.default_rng(np.random.SeedSequence([self.seed, self.k]))
        dims = [self.n_features, *self.hidden, 3 * self.k]
        for j in range(3):
            self.arrays[f"w{j}"] = rng.normal(
                0, np.sqrt(2 / (dims[j] + dims[j + 1])), (dims[j], dims[j + 1])
            )
            self.arrays[f"b{j}"] = np.zeros(dims[j + 1])
        self.arrays["w2"] *= 0.05
        a, b = self.support
        centers = (np.quantile(y, np.linspace(0.15, 0.85, self.k)) - a) / (b - a)
        centers = np.clip(centers, 0.001, 0.999)  # Parameter initialization only, never labels.
        scale = np.clip(np.std(y) / self.k, self.scale_bounds[0] * 2, self.scale_bounds[1] * 0.9)
        q = (scale - self.scale_bounds[0]) / np.diff(self.scale_bounds)[0]
        self.arrays["b2"][self.k : 2 * self.k] = np.log(centers / (1 - centers))
        self.arrays["b2"][2 * self.k :] = np.log(q / (1 - q))
        return self

    def forward(self, x):
        x = np.asarray(x, float)
        h1 = np.tanh(x @ self.arrays["w0"] + self.arrays["b0"])
        h2 = np.tanh(h1 @ self.arrays["w1"] + self.arrays["b1"])
        raw = h2 @ self.arrays["w2"] + self.arrays["b2"]
        logits, m, s = np.split(raw, 3, axis=1)
        log_weights = logits - logsumexp(logits, axis=1, keepdims=True)
        um, us = expit(m), expit(s)
        mu = self.support[0] + np.diff(self.support)[0] * um
        sigma = self.scale_bounds[0] + np.diff(self.scale_bounds)[0] * us
        alpha = (self.support[0] - mu) / sigma
        beta = (self.support[1] - mu) / sigma
        norm = normal_interval(alpha, beta)
        if np.any(norm <= 0) or not np.all(np.isfinite(norm)):
            raise RedshiftLabError("Invalid truncation normalization")
        return log_weights, mu, sigma, norm, (x, h1, h2, um, us, alpha, beta)

    def loss_gradient(self, x, y, *, l2=0.0, gradient=True, sample_weight=None):
        logw, mu, sigma, norm, cache = self.forward(x)
        t = (np.asarray(y)[:, None] - mu) / sigma
        component = logw - 0.5 * t * t - np.log(sigma) - 0.5 * np.log(2 * np.pi) - np.log(norm)
        logp = logsumexp(component, axis=1)
        if sample_weight is not None:
            sample_weight = np.asarray(sample_weight, float)
            if (
                sample_weight.shape != (len(logp),)
                or not np.all(np.isfinite(sample_weight))
                or np.any(sample_weight <= 0)
            ):
                raise RedshiftLabError("Positive finite aligned sample weights required")
        loss = -float(
            np.mean(logp if sample_weight is None else sample_weight * logp)
        ) + l2 / 2 * sum(np.sum(self.arrays[f"w{j}"] ** 2) for j in range(3))
        if not np.isfinite(loss):
            raise RedshiftLabError("Nonfinite density likelihood; no epsilon fallback")
        if not gradient:
            return loss
        x, h1, h2, um, us, alpha, beta = cache
        responsibility = np.exp(component - logp[:, None])
        phi_a, phi_b = (
            np.exp(-0.5 * alpha**2) / np.sqrt(2 * np.pi),
            np.exp(-0.5 * beta**2) / np.sqrt(2 * np.pi),
        )
        dmu = -responsibility * (t - (phi_a - phi_b) / norm) / sigma
        dsigma = -responsibility * (t * t - 1 - (alpha * phi_a - beta * phi_b) / norm) / sigma
        delta = np.concatenate(
            [
                np.exp(logw) - responsibility,
                dmu * np.diff(self.support)[0] * um * (1 - um),
                dsigma * np.diff(self.scale_bounds)[0] * us * (1 - us),
            ],
            axis=1,
        ) / len(x)
        if sample_weight is not None:
            delta *= sample_weight[:, None]
        grads = {"w2": h2.T @ delta + l2 * self.arrays["w2"], "b2": delta.sum(axis=0)}
        d2 = (delta @ self.arrays["w2"].T) * (1 - h2 * h2)
        grads.update(w1=h1.T @ d2 + l2 * self.arrays["w1"], b1=d2.sum(axis=0))
        d1 = (d2 @ self.arrays["w1"].T) * (1 - h1 * h1)
        grads.update(w0=x.T @ d1 + l2 * self.arrays["w0"], b0=d1.sum(axis=0))
        if any(not np.all(np.isfinite(v)) for v in grads.values()):
            raise RedshiftLabError("Nonfinite density gradient")
        return float(loss), grads

    def fit(
        self,
        x,
        y,
        *,
        fit_ids,
        role,
        validation,
        max_epochs=80,
        patience=10,
        min_delta=1e-4,
        learning_rate=0.001,
        l2=1e-5,
        gradient_norm=5.0,
        on_epoch=None,
        sample_weight=None,
    ):
        if role != "train":
            raise RedshiftLabError("Density fitting requires train role")
        x, y = matrix(x), np.asarray(y, float)
        xv, yv = matrix(validation[0], x.shape[1]), np.asarray(validation[1], float)
        ids = list(fit_ids)
        for features, labels in ((x, y), (xv, yv)):
            if (
                labels.shape != (len(features),)
                or not np.all(np.isfinite(labels))
                or np.any(labels < self.support[0])
                or np.any(labels > self.support[1])
            ):
                raise RedshiftLabError("Invalid density labels/support; no dropping/clipping")
        if len(ids) != len(x) or len(set(ids)) != len(ids) or any(type(i) is not int for i in ids):
            raise RedshiftLabError("Aligned unique exact training IDs required")
        if not 1 <= max_epochs <= 100 or not 1 <= patience <= max_epochs or gradient_norm <= 0:
            raise RedshiftLabError("Invalid bounded training schedule")
        weight_mean = None
        if sample_weight is not None:
            sample_weight = np.asarray(sample_weight, float)
            if (
                sample_weight.shape != y.shape
                or not np.all(np.isfinite(sample_weight))
                or np.any(sample_weight <= 0)
            ):
                raise RedshiftLabError("Invalid global training weights")
            weight_mean = float(sample_weight.mean())
            sample_weight = sample_weight / weight_mean
        self.initialize(x, y)
        self.metadata = {
            "version": 1,
            "kind": "truncated_gaussian_mdn",
            "fit_role": role,
            "fit_rows": len(x),
            "fit_ids_sha256": digest(json_bytes(sorted(ids))),
            "n_features": x.shape[1],
            "seed": self.seed,
            "components": self.k,
            "hidden": self.hidden,
            "support": self.support,
            "scale_bounds": self.scale_bounds,
            "batch_rows": self.batch_rows,
            "training": "Adam float64 CPU",
            "weighting": {
                "weighted": sample_weight is not None,
                "global_normalization_mean": weight_mean,
                "objective": "mean(global_mean_one_weight * NLL); no minibatch normalization",
            },
            "schedule": {
                "max_epochs": max_epochs,
                "patience": patience,
                "min_delta": min_delta,
                "learning_rate": learning_rate,
                "l2": l2,
                "gradient_norm": gradient_norm,
            },
        }
        rng = np.random.default_rng(np.random.SeedSequence([self.seed, self.k, 1]))
        first = {k: np.zeros_like(v) for k, v in self.arrays.items()}
        second = {k: np.zeros_like(v) for k, v in self.arrays.items()}
        best_loss, best, stale, step, history = float("inf"), None, 0, 0, []
        with threadpool_limits(limits=1):
            for epoch in range(1, max_epochs + 1):
                order = rng.permutation(len(x))
                online_loss = 0.0
                for start in range(0, len(x), self.batch_rows):
                    ix = order[start : start + self.batch_rows]
                    loss, grads = self.loss_gradient(
                        x[ix],
                        y[ix],
                        l2=l2,
                        sample_weight=None if sample_weight is None else sample_weight[ix],
                    )
                    online_loss += loss * len(ix)
                    norm = np.sqrt(sum(np.sum(g * g) for g in grads.values()))
                    factor = min(1.0, gradient_norm / max(norm, np.finfo(float).tiny))
                    step += 1
                    for key, g in grads.items():
                        g = g * factor
                        first[key] = 0.9 * first[key] + 0.1 * g
                        second[key] = 0.999 * second[key] + 0.001 * g * g
                        self.arrays[key] -= (
                            learning_rate
                            * (first[key] / (1 - 0.9**step))
                            / (np.sqrt(second[key] / (1 - 0.999**step)) + 1e-8)
                        )
                val_loss = -float(np.mean(self.log_prob(xv, yv)))
                significant = val_loss < best_loss - min_delta
                improved = val_loss < best_loss
                if improved:
                    best_loss = val_loss
                    best = {k: v.copy() for k, v in self.arrays.items()}
                    self.metadata["best_epoch"] = epoch
                stale = 0 if significant else stale + 1
                event = {
                    "epoch": epoch,
                    "online_train_regularized_loss": online_loss / len(x),
                    "validation_native_nll": val_loss,
                    "best_checkpoint": improved,
                }
                history.append(event)
                if on_epoch is not None:
                    on_epoch(event, self)
                if stale >= patience:
                    break
        self.arrays = best
        self.metadata.update(
            best_validation_native_nll=best_loss, epochs_completed=len(history), history=history
        )
        return self

    def parameters(self, x):
        if self.metadata is None:
            raise RedshiftLabError("Unfitted density")
        x = matrix(x, self.n_features)
        parts = [
            self.forward(x[i : i + self.batch_rows])[:4] for i in range(0, len(x), self.batch_rows)
        ]
        return tuple(np.concatenate([p[j] for p in parts], axis=0) for j in range(4))

    def log_prob(self, x, y):
        logw, mu, sigma, norm = self.parameters(x)
        y = np.asarray(y, float)
        if y.shape != (len(mu),) or not np.all(np.isfinite(y)):
            raise RedshiftLabError("Expected aligned finite observations")
        result = logsumexp(
            logw
            - 0.5 * ((y[:, None] - mu) / sigma) ** 2
            - np.log(sigma)
            - 0.5 * np.log(2 * np.pi)
            - np.log(norm),
            axis=1,
        )
        return np.where((y >= self.support[0]) & (y <= self.support[1]), result, -np.inf)

    def predict_distribution(self, x, edges):
        edges = np.asarray(edges, float)
        if (
            edges.ndim != 1
            or len(edges) < 2
            or not np.all(np.diff(edges) > 0)
            or edges[0] != self.support[0]
            or edges[-1] != self.support[1]
        ):
            raise RedshiftLabError("Grid must span exact density support")
        logw, mu, sigma, norm = self.parameters(x)
        chunks = []
        for start in range(0, len(mu), self.batch_rows):
            sl = slice(start, start + self.batch_rows)
            t = (edges[None, :, None] - mu[sl, None, :]) / sigma[sl, None, :]
            component = normal_interval(t[:, :-1, :], t[:, 1:, :]) / norm[sl, None, :]
            chunks.append(np.sum(np.exp(logw[sl, None, :]) * component, axis=2))
        return np.concatenate(chunks)

    def cdf(self, x, values, *, return_roundoff=False):
        logw, mu, sigma, norm = self.parameters(x)
        values = np.asarray(values, float)
        if values.ndim == 1:
            values = values[:, None]
        if values.shape[0] != len(mu) or not np.all(np.isfinite(values)):
            raise RedshiftLabError("CDF values must align with features")
        a = (self.support[0] - mu) / sigma
        t = (values[:, :, None] - mu[:, None, :]) / sigma[:, None, :]
        result = np.sum(
            np.exp(logw[:, None, :]) * (ndtr(t) - ndtr(a[:, None, :])) / norm[:, None, :], axis=2
        )
        bounded = np.where(
            values <= self.support[0], 0.0, np.where(values >= self.support[1], 1.0, result)
        )
        result, repairs = unit_probability(bounded)
        return (result, repairs) if return_roundoff else result

    def predict_quantiles(self, x, levels):
        levels = np.asarray(levels, float)
        if (
            levels.ndim != 1
            or not np.all((levels > 0) & (levels < 1))
            or not np.all(np.diff(levels) > 0)
        ):
            raise RedshiftLabError("Quantile levels must strictly increase in (0,1)")
        logw, mu, sigma, norm = self.parameters(x)
        low = np.full((len(mu), len(levels)), self.support[0])
        high = np.full_like(low, self.support[1])
        alpha = ndtr((self.support[0] - mu) / sigma)
        for _ in range(45):
            mid = (low + high) / 2
            cdf = np.sum(
                np.exp(logw[:, None, :])
                * (ndtr((mid[:, :, None] - mu[:, None, :]) / sigma[:, None, :]) - alpha[:, None, :])
                / norm[:, None, :],
                axis=2,
            )
            left = cdf < levels
            low, high = np.where(left, mid, low), np.where(left, high, mid)
        return (low + high) / 2

    def predict_point(self, x):
        return self.predict_quantiles(x, [0.5])[:, 0]

    def save(self, path):
        if self.metadata is None:
            raise RedshiftLabError("Cannot save unfitted density")
        path = Path(path)
        path.mkdir(parents=True, exist_ok=False)
        np.savez_compressed(path / "state.npz", **self.arrays)
        (path / "model.json").write_bytes(
            json_bytes({**self.metadata, "state_sha256": digest((path / "state.npz").read_bytes())})
        )

    @classmethod
    def load(cls, path):
        path = Path(path)
        meta = json.loads(read_bounded(path / "model.json", 65536))
        payload = read_bounded(path / "state.npz", 4_000_000)
        if (
            meta.get("version") != 1
            or meta.get("kind") != "truncated_gaussian_mdn"
            or meta.get("fit_role") != "train"
            or digest(payload) != meta.get("state_sha256")
        ):
            raise RedshiftLabError("Density state integrity/version mismatch")
        with zipfile.ZipFile(path / "state.npz") as z:
            if sum(i.file_size for i in z.infolist()) > 8_000_000:
                raise RedshiftLabError("Density state exceeds expanded bound")
        model = cls(
            components=meta["components"],
            hidden=meta["hidden"],
            support=meta["support"],
            scale_bounds=meta["scale_bounds"],
            seed=meta["seed"],
            batch_rows=meta["batch_rows"],
        )
        model.n_features = meta["n_features"]
        model.metadata = meta
        dims = [model.n_features, *model.hidden, 3 * model.k]
        with np.load(path / "state.npz", allow_pickle=False) as data:
            model.arrays = {k: data[k] for k in data.files}
        expected = {f"{p}{j}" for j in range(3) for p in ("w", "b")}
        if set(model.arrays) != expected:
            raise RedshiftLabError("Unexpected density state entries")
        for j in range(3):
            for key, shape in ((f"w{j}", (dims[j], dims[j + 1])), (f"b{j}", (dims[j + 1],))):
                if model.arrays[key].shape != shape or not np.all(np.isfinite(model.arrays[key])):
                    raise RedshiftLabError("Invalid numerical density state")
        return model
