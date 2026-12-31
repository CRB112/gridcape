"""How much MetPy PR 4067 (the LFC/LCL fix) changes CAPE and CIN on the storm map.

    uv run scripts/lcl_bug.py

MetPy 1.7.1's lfc() and el() work out the LCL again from virtual temperature, which puts it
too high. The fix is patched in at run time: cape_cin() gives lfc() and el() the LCL of the
real temperature, as the PR does. Nothing is written to disk.
"""

import doctest
import time
from contextlib import nullcontext
from multiprocessing import Pool
from unittest import mock

import metpy
import metpy.calc.thermo as thermo
import numpy as np
import xarray as xr
from metpy_answers import DATA, load_columns, solve

real_lcl, real_cape_cin = thermo.lcl, thermo.cape_cin


def fixed_cape_cin(pressure, temperature, dewpoint, *args, **kwargs):
    # Every lcl() call inside 1.7.1's cape_cin is at the surface, so one answer serves all.
    surface_lcl = real_lcl(pressure[0], temperature[0], dewpoint[0])
    with mock.patch.object(thermo, "lcl", lambda *_, **__: surface_lcl):
        return real_cape_cin(pressure, temperature, dewpoint, *args, **kwargs)


def fixed():
    return mock.patch.object(thermo, "cape_cin", fixed_cape_cin)


def solve_fixed(column):
    with fixed():
        return solve(column)


def self_check():
    """Run cape_cin's own docstring example and compare it with PR 4067's numbers."""
    examples = doctest.DocTestParser().get_examples(real_cape_cin.__doc__)
    names = {}
    for example in examples:
        if not example.source.startswith("cape_cin("):
            exec(example.source, names)
    call = next(e.source for e in examples if e.source.startswith("cape_cin("))
    for label, expected, patch in (("unpatched", 4830.74608, nullcontext()),
                                   ("patched", 4902.33809, fixed())):
        with patch:
            cape = eval(call, {**names, "cape_cin": thermo.cape_cin})[0].m_as("J/kg")
        assert round(cape, 5) == expected, f"{label} docstring CAPE {cape}, PR says {expected}"
        print(f"Self-check {label}: docstring CAPE {cape:.5f} J/kg, as PR 4067 says")


def show(i, before, after, lat, lon):
    print(f"  {i:6d} {lat[i]:7.2f} {lon[i]:8.2f}  {before[i, 0]:8.1f} -> {after[i, 0]:8.1f}"
          f"  {before[i, 1]:8.1f} -> {after[i, 1]:8.1f}")


if __name__ == "__main__":
    assert metpy.__version__ == "1.7.1", "the patch relies on MetPy 1.7.1's internals"
    self_check()
    start = time.perf_counter()
    columns = list(zip(*load_columns(), strict=True))
    with Pool() as pool:
        before = np.array(pool.map(solve, columns, 100))
        after = np.array(pool.map(solve_fixed, columns, 100))
    saved = xr.load_dataset(DATA / "storm_metpy.nc")
    np.testing.assert_array_equal(before, np.column_stack([saved.cape, saved.cin]))
    print("Unpatched run matches data/storm_metpy.nc exactly")

    grid = xr.open_dataset(DATA / "storm.nc")
    lat, lon = (a.ravel() for a in np.meshgrid(grid.latitude.values, grid.longitude.values,
                                                    indexing="ij"))
    nan_before, nan_after = np.isnan(before).any(axis=1), np.isnan(after).any(axis=1)
    one_nan = np.flatnonzero(nan_before != nan_after)
    finite = ~nan_before & ~nan_after
    diff = np.where(finite[:, None], after - before, 0)
    beyond = np.abs(diff) > np.maximum(1, 0.01 * np.abs(np.nan_to_num(before)))
    print(f"\n{len(columns)} columns. MetPy failed (NaN) on {nan_before.sum()} unpatched, "
          f"{nan_after.sum()} patched")
    print(f"Changed at all: {(diff != 0).any(axis=1).sum() + len(one_nan)}. "
          f"Changed by more than 1 J/kg or 1%: {beyond.any(axis=1).sum() + len(one_nan)}")
    print(f"NaN in only one run: {one_nan.tolist()}")

    for k, name in enumerate(("CAPE", "CIN")):
        d = diff[diff[:, k] != 0, k]
        if d.size:
            print(f"{name} changed in {d.size} columns: median |change| "
                  f"{np.median(np.abs(d)):.3f}, largest {np.abs(d).max():.3f} J/kg, "
                  f"{(d > 0).sum()} up, {(d < 0).sum()} down")
        else:
            print(f"{name} changed in no columns")

    print("\nBiggest changes  column     lat      lon      CAPE before -> after"
          "     CIN before -> after")
    biggest = np.abs(diff).max(axis=1)
    for i in np.argsort(-biggest, kind="stable")[:5]:
        show(i, before, after, lat, lon)

    cape_changed = np.flatnonzero(diff[:, 0] != 0)
    if cape_changed.size:
        size = np.abs(diff[cape_changed, 0])
        typical = cape_changed[np.argmin(np.abs(size - np.median(size)))]
        print("\nColumn nearest the median CAPE change, for checking by hand:")
        show(typical, before, after, lat, lon)
        print(f"  uv run scripts/metpy_answers.py --column {typical}")
    print(f"\n{time.perf_counter() - start:.0f} seconds for both runs of the map")
