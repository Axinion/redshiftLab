"""Explicit probability roundoff handling, never a repair for invalid distributions."""

import numpy as np

from redshiftlab.errors import RedshiftLabError


def unit_probability(values, *, tolerance=1e-12):
    values = np.asarray(values, float)
    if (
        not np.all(np.isfinite(values))
        or np.any(values < -tolerance)
        or np.any(values > 1 + tolerance)
    ):
        raise RedshiftLabError("CDF probability violates unit range beyond roundoff tolerance")
    repaired = (values < 0) | (values > 1)
    return np.clip(values, 0, 1), repaired
