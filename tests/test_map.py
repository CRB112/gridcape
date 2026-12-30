"""CAPE and CIN on the August 6, 2024 map against MetPy's saved answers."""

import json
import subprocess
from pathlib import Path

import metpy.calc as mpcalc
import numpy as np
import pytest
import xarray as xr
from metpy.units import units

import gridcape

ROOT = Path(__file__).parent.parent
BROWSER_BUILD = ROOT / "web" / "gridcape.mjs"


@pytest.fixture(scope="module")
def columns():
    ds = xr.load_dataset(ROOT / "data" / "storm.nc")
    return [ds[v].values.reshape(-1, ds.sizes["level"]).astype(float)
            for v in ("pressure", "temperature", "dewpoint")]


@pytest.fixture(scope="module")
def answers():
    ds = xr.load_dataset(ROOT / "data" / "storm_metpy.nc")
    return ds.cape.values, ds.cin.values


def close(ours, theirs):
    return np.abs(ours - theirs) <= np.maximum(1, 0.01 * np.abs(theirs))


def test_100_columns(columns, answers):
    pick = np.random.default_rng(0).choice(len(columns[0]), 100, replace=False)
    ours = gridcape.cape_cin(*(v[pick] for v in columns))
    for mine, theirs in zip(ours, answers, strict=True):
        assert close(mine, theirs[pick]).sum() >= 99


def test_whole_map(columns, answers):
    for ours, theirs in zip(gridcape.cape_cin(*columns), answers, strict=True):
        assert close(ours, theirs).mean() >= 0.99


def test_browser_matches_python(columns):
    if not BROWSER_BUILD.exists():
        pytest.skip("run web/build.sh first")
    some = [v[::250] for v in columns]
    message = json.dumps([np.where(np.isnan(v), None, v).tolist() for v in some])
    done = subprocess.run(["node", ROOT / "web" / "check.mjs"], input=message, text=True,
                          capture_output=True, check=True)
    browser = np.array(json.loads(done.stdout), dtype=float)
    assert np.isfinite(browser).all()
    np.testing.assert_allclose(browser, gridcape.cape_cin(*some), rtol=1e-6, atol=1e-6)


def test_chart_path_matches_metpy():
    if not BROWSER_BUILD.exists():
        pytest.skip("run web/build.sh first")
    p = np.linspace(100000, 10000, 40)
    module = (ROOT / "web" / "cape.mjs").as_uri()
    script = (f"import {{ parcelPath }} from {json.dumps(module)};"
              f"console.log(JSON.stringify([...parcelPath({p.tolist()}, 303, 295).path]))")
    done = subprocess.run(["node", "--input-type=module", "-e", script], text=True,
                          capture_output=True, check=True)
    expected = mpcalc.parcel_profile(p * units.Pa, 303 * units.K, 295 * units.K).m_as("K")
    np.testing.assert_allclose(json.loads(done.stdout), expected, atol=1e-2)


def test_units_and_shape(columns):
    p, t, td = (v[:6].reshape(2, 3, -1) for v in columns)
    plain = gridcape.cape_cin(p, t, td)
    converted = gridcape.cape_cin(p / 100 * units.hPa, (t - 273.15) * units.degC, td * units.K)
    assert plain[0].shape == (2, 3)
    np.testing.assert_allclose(plain, converted, rtol=1e-6)


def test_bad_input():
    p, t, td = np.array([100000.0, 90000]), np.array([300.0, 290]), np.array([290.0, 280])
    with pytest.raises(ValueError, match="hPa"):
        gridcape.cape_cin(p / 100, t, td)
    with pytest.raises(ValueError, match="Celsius"):
        gridcape.cape_cin(p, t - 273.15, td)
    assert np.isnan(gridcape.cape_cin(p[::-1], t, td)).all()  # pressure increases
    assert np.isnan(gridcape.cape_cin(p, t, [290, np.nan])).all()  # only one usable level
