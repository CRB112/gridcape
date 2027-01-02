"""Run the two open MetPy fixes for the LFC/LCL bug on the storm map and compare them.

    uv run scripts/lcl_prs.py

Each version of MetPy is installed from GitHub into its own temporary environment, at the
commit that was current on January 2, 2027. Takes a few minutes and saves nothing.
"""

import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import xarray as xr
from metpy_answers import DATA, load_columns, solve

VERSIONS = {
    "main": "db468230",
    "PR 4067": "3cee184afa56d910b0da83b31e031c03d685b023",
    "PR 4268": "d93b0c83127ac106c49ad9ae0602674265f4fdf7",
}


def compare(title, before, after):
    diff = after - before
    beyond = (np.abs(diff) > np.maximum(1, 0.01 * np.abs(before))).any(axis=1)
    print(f"\n{title}: {beyond.sum()} columns differ by more than 1 J/kg or 1%, "
          f"{(diff != 0).any(axis=1).sum()} differ at all")
    for k, name in enumerate(("CAPE", "CIN")):
        d = diff[diff[:, k] != 0, k]
        if d.size:
            print(f"  {name}: {d.size} changed, median {np.median(np.abs(d)):.3g}, "
                  f"largest {np.abs(d).max():.4g} J/kg, {(d > 0).sum()} up, "
                  f"{(d < 0).sum()} down")
    for i in np.argsort(-np.abs(diff).max(axis=1), kind="stable")[:3]:
        if diff[i].any():
            print(f"  column {i}: CAPE {before[i, 0]:.2f} -> {after[i, 0]:.2f}, "
                  f"CIN {before[i, 1]:.2f} -> {after[i, 1]:.2f}")


if __name__ == "__main__":
    if len(sys.argv) == 2:  # started below, inside one version's environment
        with Pool() as pool:
            np.save(sys.argv[1], pool.map(solve, zip(*load_columns(), strict=True), 100))
        sys.exit()

    saved = xr.load_dataset(DATA / "storm_metpy.nc")
    answers = {"1.7.1": np.column_stack([saved.cape, saved.cin])}
    with TemporaryDirectory() as folder:
        for name, commit in VERSIONS.items():
            # A PR's commits can be fetched from the main repository.
            path = Path(folder) / f"{commit}.npy"
            subprocess.run(["uv", "run", "--no-project", "--with", "netcdf4", "--with",
                            f"metpy @ git+https://github.com/Unidata/MetPy@{commit}",
                            __file__, path], check=True)
            answers[name] = np.load(path)
            failed = np.isnan(answers[name]).any(axis=1).sum()
            print(f"{name}: failed on {failed} columns, "
                  f"negative CAPE in {(answers[name][:, 0] < 0).sum()}", flush=True)
    for before, after in (("1.7.1", "main"), ("main", "PR 4067"), ("main", "PR 4268"),
                          ("PR 4067", "PR 4268")):
        compare(f"{before} -> {after}", answers[before], answers[after])
