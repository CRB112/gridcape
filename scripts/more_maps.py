"""Download four more weather maps and compare gridcape with MetPy on every column.

    uv run scripts/more_maps.py

The dates were chosen before the results were known. Takes a few minutes and saves nothing.
"""

from datetime import datetime
from multiprocessing import Pool

import numpy as np
from metpy_answers import solve
from prepare_data import from_aws

import gridcape

MAPS = {
    "Winter cold outbreak": datetime(2024, 1, 16, 12),
    "Spring": datetime(2024, 5, 7, 0),
    "Summer night": datetime(2025, 7, 15, 6),
    "Late autumn": datetime(2024, 11, 20, 18),
}

if __name__ == "__main__":
    for name, time in MAPS.items():
        ds = from_aws(time)
        columns = [ds[v].values.reshape(-1, ds.sizes["level"]).astype(float)
                   for v in ("pressure", "temperature", "dewpoint")]
        ours = np.stack(gridcape.cape_cin(*columns), axis=1)
        with Pool() as pool:
            theirs = np.array(pool.map(solve, zip(*columns, strict=True), 100))
        # A column either library failed on counts as a miss.
        miss = np.nan_to_num(np.abs(ours - theirs), nan=np.inf)
        within = (miss <= np.maximum(1, 0.01 * np.abs(theirs))).all(axis=1)
        print(f"{name}, {time:%Y-%m-%d %H}z: {within.sum()} of {len(ours)} columns within "
              f"1 J/kg or 1%, {(theirs[:, 0] > 0).sum()} with CAPE, "
              f"highest CAPE {np.nanmax(theirs[:, 0]):.0f}, "
              f"largest miss CAPE {miss[:, 0].max():.3f}, CIN {miss[:, 1].max():.4f}",
              flush=True)
