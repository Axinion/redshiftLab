"""AB nanomaggy transformations; errors are propagated, never inferred from flux sign."""

import numpy as np

from redshiftlab.data.schema import BANDS
from redshiftlab.errors import RedshiftLabError


def physical_photometry(measurements) -> dict[str, np.ndarray]:
    """Return corrected flux/ivar/error, signed SNR, positive-flux AB magnitudes.

    Invalid measurements produce NaN plus explicit flags. A valid measurement
    needs finite F, ivar>0, and 0<T<=1. Negative and zero F remain valid.
    Uncertainty in the extinction map itself is not modeled.
    """
    result = {}
    length = None
    for band in BANDS:
        try:
            flux, ivar, trans = (
                np.asarray(measurements[f"{prefix}_{band}"], dtype=np.float64)
                for prefix in ("flux", "ivar", "mw_transmission")
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise RedshiftLabError(f"Missing/non-numeric photometry for {band}") from exc
        if flux.ndim != 1 or flux.shape != ivar.shape or flux.shape != trans.shape:
            raise RedshiftLabError("Photometry must contain equal-length one-dimensional arrays")
        if length is not None and len(flux) != length:
            raise RedshiftLabError("Photometry bands differ in row count")
        length = len(flux)
        valid = (
            np.isfinite(flux)
            & np.isfinite(ivar)
            & (ivar > 0)
            & np.isfinite(trans)
            & (trans > 0)
            & (trans <= 1)
        )
        with np.errstate(divide="ignore", invalid="ignore", over="ignore", under="ignore"):
            corrected_flux = flux / trans
            corrected_ivar = ivar * trans**2
            sigma = 1 / np.sqrt(corrected_ivar)
            snr = flux * np.sqrt(ivar)
        valid &= (
            np.isfinite(corrected_flux)
            & np.isfinite(corrected_ivar)
            & (corrected_ivar > 0)
            & np.isfinite(sigma)
            & (sigma > 0)
            & np.isfinite(snr)
        )
        for name, values in (
            ("flux_corrected", corrected_flux),
            ("ivar_corrected", corrected_ivar),
            ("sigma_corrected", sigma),
            ("snr", snr),
        ):
            result[f"{name}_{band}"] = np.where(valid, values, np.nan)
        magnitude = np.full(flux.shape, np.nan)
        positive = valid & (corrected_flux > 0)
        magnitude[positive] = 22.5 - 2.5 * np.log10(corrected_flux[positive])
        result[f"mag_{band}"] = magnitude
        result[f"valid_{band}"] = valid
        result[f"nonpositive_flux_{band}"] = np.isfinite(flux) & (flux <= 0)
        result[f"missing_{band}"] = ~valid
    for a, b in (("g", "r"), ("r", "z"), ("z", "w1"), ("w1", "w2")):
        result[f"color_{a}_{b}"] = result[f"mag_{a}"] - result[f"mag_{b}"]
    return result
