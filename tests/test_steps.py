"""Each C++ step against the MetPy function it copies, in the order to write them."""

import metpy.calc as mpcalc
import metpy.constants.nounit as metpy_constants
import numpy as np
import pytest
from metpy.units import units

from gridcape import _core

T = np.linspace(200, 315, 24)  # K
P = np.linspace(20000, 102000, 24)  # Pa


def test_constants():
    for name, value in _core.constants.items():
        assert value == pytest.approx(getattr(metpy_constants, name), rel=1e-12), name


def test_saturation_vapor_pressure():
    expected = mpcalc.saturation_vapor_pressure(T * units.K).m_as("Pa")
    np.testing.assert_allclose(_core.saturation_vapor_pressure(T), expected, rtol=1e-9)


def test_saturation_mixing_ratio():
    expected = mpcalc.saturation_mixing_ratio(P * units.Pa, T * units.K).m_as("")
    np.testing.assert_allclose(_core.saturation_mixing_ratio(P, T), expected, rtol=1e-9)


def test_virtual_temperature():
    w = np.linspace(0, 0.03, 24)
    expected = mpcalc.virtual_temperature(T * units.K, w * units("")).m_as("K")
    np.testing.assert_allclose(_core.virtual_temperature(T, w), expected, rtol=1e-9)


@pytest.mark.parametrize(("p", "t", "td"), [
    (100000, 303, 295),  # warm and humid
    (85000, 300, 265),  # hot and dry
    (101000, 268, 260),  # cold
    (97000, 290, 289.9),  # almost saturated
    (97000, 290, 290),  # saturated
])
def test_lcl(p, t, td):
    expected_p, expected_t = mpcalc.lcl(p * units.Pa, t * units.K, td * units.K)
    level_p, level_t = _core.lcl(p, t, td)
    assert level_p == pytest.approx(expected_p.m_as("Pa"), rel=1e-7)
    assert level_t == pytest.approx(expected_t.m_as("K"), rel=1e-7)


def test_dry_lapse():
    expected = mpcalc.dry_lapse(P * units.Pa, 300 * units.K, 100000 * units.Pa).m_as("K")
    np.testing.assert_allclose(_core.dry_lapse(P, 300, 100000), expected, rtol=1e-9)


@pytest.mark.parametrize("start", [255, 280, 298])
def test_moist_lapse(start):
    p = np.linspace(95000, 10000, 18)
    expected = mpcalc.moist_lapse(p * units.Pa, start * units.K, 95000 * units.Pa).m_as("K")
    np.testing.assert_allclose(_core.moist_lapse(p, start, 95000), expected, atol=1e-3)
