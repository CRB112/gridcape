"""Time gridcape and MetPy on every column of the storm map. Takes about 10 minutes.

    uv run scripts/speed.py

Loading the file and attaching MetPy's units are not timed.
"""

import time
import warnings
from multiprocessing import Pool
from statistics import median

import metpy
import metpy.calc as mpcalc
import numpy as np
import xarray as xr
from metpy_answers import DATA, load_columns, with_units

import gridcape

RUNS = 3


def metpy_cape(column):
    cape, cin = mpcalc.surface_based_cape_cin(*column)
    return cape.m_as("J/kg"), cin.m_as("J/kg")


def timed(name, job, runs=RUNS):
    seconds = []
    for _ in range(runs):
        start = time.perf_counter()
        answers = job()
        seconds.append(time.perf_counter() - start)
    print(f"{name:22} median {median(seconds):9.3f} s   "
          f"all runs: {', '.join(f'{s:.3f}' for s in seconds)}", flush=True)
    return median(seconds), np.array(answers)


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    columns = load_columns()
    ready = [with_units(*column) for column in zip(*columns, strict=True)]
    saved = xr.load_dataset(DATA / "storm_metpy.nc")
    saved = np.stack([saved.cape.values, saved.cin.values], axis=1)
    print(f"{len(ready)} columns, MetPy {metpy.__version__}")

    ours, _ = timed("gridcape, 1 core", lambda: gridcape.cape_cin(*columns), runs=21)
    one, answers = timed("MetPy, 1 core", lambda: [metpy_cape(c) for c in ready])
    assert np.allclose(answers, saved, rtol=0, atol=1e-6), "MetPy's answers changed"
    with Pool(initializer=warnings.simplefilter, initargs=("ignore",)) as pool:
        pool.map(metpy_cape, ready[:1000], 10)  # warm up the workers
        every, answers = timed(f"MetPy, {pool._processes} processes",
                               lambda: pool.map(metpy_cape, ready, 100))
    assert np.allclose(answers, saved, rtol=0, atol=1e-6), "MetPy's answers changed"
    print(f"gridcape on 1 core is {one / ours:.0f} times faster than MetPy on 1 core, "
          f"{every / ours:.0f} times faster than MetPy on every core")
