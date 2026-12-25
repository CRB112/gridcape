"""Compare gridcape with MetPy on every column of the storm map, and list the worst misses.

    uv run scripts/accuracy.py
"""

import time

import numpy as np
import xarray as xr
from metpy_answers import DATA, load_columns

import gridcape

columns = load_columns()
metpy = xr.load_dataset(DATA / "storm_metpy.nc")
start = time.perf_counter()
answers = dict(zip(("cape", "cin"), gridcape.cape_cin(*columns), strict=True))
print(f"{len(columns[0])} columns in {time.perf_counter() - start:.2f} seconds")

for name, ours in answers.items():
    theirs = metpy[name].values
    miss = np.nan_to_num(np.abs(ours - theirs), nan=np.inf)
    within = miss <= np.maximum(1, 0.01 * np.abs(theirs))
    print(f"\n{name.upper()}: {within.mean():.2%} within 1 J/kg or 1% of MetPy, "
          f"median miss {np.median(miss):.2g} J/kg")
    print("  worst columns    gridcape      MetPy")
    for i in np.argsort(-miss, kind="stable")[:5]:
        print(f"  {i:13d} {ours[i]:11.2f} {theirs[i]:10.2f}")
print("\nTo see MetPy's steps for one: uv run scripts/metpy_answers.py --column NUMBER")
