"""CAPE and CIN for every point on a weather map, checked against MetPy."""

import numpy as np

from . import _core

__all__ = ["cape_cin"]


def _values(x, unit):
    """Convert to floats in the given unit. Plain arrays must already be in it."""
    return np.asarray(x.m_as(unit) if hasattr(x, "m_as") else x, dtype=float)


def cape_cin(pressure, temperature, dewpoint):
    """Surface-based CAPE and CIN, in J/kg, for one column or a whole map.

    Levels are the last dimension, surface first, with pressure decreasing. Pass Pint
    quantities in any unit, or plain arrays in Pa and K. Levels with a missing value (NaN)
    are skipped. Columns with fewer than two usable levels, or with pressure that does not
    decrease, come back as NaN.
    """
    p = _values(pressure, "Pa")
    t = _values(temperature, "K")
    td = _values(dewpoint, "K")
    p, t, td = np.broadcast_arrays(p, t, td)
    if p.ndim == 0:
        raise ValueError("need at least one dimension of levels")
    # Catches hPa and Celsius passed without units, which would give wrong answers quietly.
    if np.nanmax(p, initial=0) < 5000:
        raise ValueError("pressure must be in Pa; these values look like hPa")
    if np.nanmin(t, initial=300) < 100 or np.nanmin(td, initial=300) < 50:
        raise ValueError("temperature and dewpoint must be in K; these look like Celsius")

    columns = (-1, p.shape[-1])
    cape, cin = _core.cape_cin_columns(p.reshape(columns), t.reshape(columns),
                                       td.reshape(columns))
    shape = p.shape[:-1]
    return cape.reshape(shape), cin.reshape(shape)
