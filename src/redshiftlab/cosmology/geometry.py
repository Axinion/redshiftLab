"""Dimensionless flat-geometry D_ls/D_s, integrated against distributions per unit redshift."""

import astropy
import astropy.units as u
import numpy as np
from astropy.cosmology import FlatLambdaCDM
from numpy.polynomial.legendre import leggauss

from redshiftlab.cosmology.population import absolute_linear_integral, edges_array, masses_array
from redshiftlab.errors import RedshiftLabError


def redshifts(values):
    z = np.asarray(values, float)
    if z.ndim != 1 or not len(z) or not np.all(np.isfinite(z)) or np.any(z < 0):
        raise RedshiftLabError("Finite nonnegative redshift vector required")
    return z


class Geometry:
    def __init__(self, H0=70, Om0=0.3):
        if not np.isfinite(H0) or H0 <= 0 or not np.isfinite(Om0) or not 0 < Om0 < 1:
            raise RedshiftLabError("Positive H0 and matter fraction in (0,1) required")
        self.cosmology = FlatLambdaCDM(H0=H0 * u.km / u.s / u.Mpc, Om0=Om0, Tcmb0=0 * u.K)

    def metadata(self):
        c = self.cosmology
        return {
            "class": "FlatLambdaCDM",
            "astropy_version": astropy.__version__,
            "H0_km_s_Mpc": float(c.H0.value),
            "Om0": c.Om0,
            "Ode0": c.Ode0,
            "Ok0": c.Ok0,
            "Ogamma0": c.Ogamma0,
            "Onu0": c.Onu0,
            "Tcmb0_K": float(c.Tcmb0.value),
            "Neff": c.Neff,
            "m_nu": None,
            "Ob0": c.Ob0,
            "distance_unit": "Mpc",
            "efficiency_unit": "dimensionless",
            "radiation": "photons/neutrinos off, Tcmb0=0 K; fixed illustrative cosmology",
        }

    def kernel(self, source, lens):
        zs, zl = redshifts(source), redshifts(lens)
        cs = self.cosmology.comoving_distance(zs).to_value(u.Mpc)
        cl = self.cosmology.comoving_distance(zl).to_value(u.Mpc)
        ratio = np.divide(
            cl[:, None], cs[None, :], out=np.zeros((len(zl), len(zs))), where=cs[None, :] > 0
        )
        return np.where(zs[None, :] > zl[:, None], 1 - ratio, 0.0)

    def grid_kernel(self, edges, lens, order=8):
        e, zl = edges_array(edges), redshifts(lens)
        if e[0] < 0 or type(order) is not int or not 2 <= order <= 32:
            raise RedshiftLabError("Nonnegative source support and bounded quadrature required")
        nodes, weights = leggauss(order)
        low = np.maximum(e[:-1][None, :], zl[:, None])
        width = np.maximum(e[1:][None, :] - low, 0)
        z = low[..., None] + width[..., None] * (nodes + 1) / 2
        cs = self.cosmology.comoving_distance(z).to_value(u.Mpc)
        cl = self.cosmology.comoving_distance(zl).to_value(u.Mpc)
        ratio = np.divide(cl[:, None, None], cs, out=np.zeros_like(cs), where=cs > 0)
        result = np.sum((1 - ratio) * weights, axis=-1) / 2 * width / np.diff(e)
        result[width == 0] = 0
        return result

    def bin_span(self, edges, lens):
        """Monotone-source kernel range bounds every within-bin redistribution error."""
        k = self.kernel(edges_array(edges), lens)
        return np.diff(k, axis=-1)


def efficiency(masses, edges, kernel):
    p = masses_array(masses, edges)
    k = np.asarray(kernel, float)
    if (
        k.ndim != 2
        or k.shape[1] != p.shape[-1]
        or not np.all(np.isfinite(k))
        or np.any(k < -1e-12)
        or np.any(k > 1 + 1e-12)
    ):
        raise RedshiftLabError("Aligned finite dimensionless geometric kernel required")
    return p @ k.T


def geometric_metrics(prediction, reference, lens):
    p, q, z = np.asarray(prediction, float), np.asarray(reference, float), redshifts(lens)
    if (
        p.shape != q.shape
        or len(z) < 2
        or p.shape[-1] != len(z)
        or np.any(np.diff(z) <= 0)
        or not np.all(np.isfinite(p))
        or not np.all(np.isfinite(q))
    ):
        raise RedshiftLabError("Aligned efficiency curves on increasing lens redshifts required")
    residual = p - q
    integral = np.sum(
        absolute_linear_integral(residual[..., :-1], residual[..., 1:], np.diff(z)), axis=-1
    )
    return {
        "geometric_integrated_absolute_error": integral,
        "geometric_range_normalized_absolute_error": integral / (z[-1] - z[0]),
        "geometric_max_absolute_error": np.max(np.abs(residual), axis=-1),
    }
