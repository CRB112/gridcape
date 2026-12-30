"""Make the web page's data files.

    uv run scripts/prepare_page.py            web/storm.bin, from data/storm.nc
    uv run scripts/prepare_page.py --borders  web/borders.json, downloaded from Natural Earth
"""

import argparse
import gzip
import json
from pathlib import Path

import numpy as np
import requests
import xarray as xr

ROOT = Path(__file__).parent.parent
NATURAL_EARTH = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/"
                 "ne_50m_{}.geojson")


def storm():
    """Pressure, temperature and dewpoint, (point, level) float32 each, all gzipped."""
    ds = xr.load_dataset(ROOT / "data" / "storm.nc")
    raw = b"".join(ds[v].values.astype("<f4").tobytes()
                   for v in ("pressure", "temperature", "dewpoint"))
    path = ROOT / "web" / "storm.bin"
    path.write_bytes(gzip.compress(raw, 9, mtime=0))
    print(f"{path.name}: {path.stat().st_size / 1e6:.1f} MB")


def borders():
    """Coastlines, country borders and state lines near the map, as [longitude, latitude]."""
    lines = []
    for name in ("coastline", "admin_0_boundary_lines_land", "admin_1_states_provinces_lines"):
        reply = requests.get(NATURAL_EARTH.format(name), timeout=60)
        reply.raise_for_status()
        for feature in reply.json()["features"]:
            shape = feature["geometry"]
            parts = [shape["coordinates"]] if shape["type"] == "LineString" else (
                shape["coordinates"])
            for part in parts:
                xy = np.array(part)[:, :2]
                near = ((xy > (-127, 23)) & (xy < (-63, 52))).all(axis=1)
                # Split where the line leaves the map, so no stroke jumps across it.
                for run in np.split(np.arange(len(xy)), np.flatnonzero(np.diff(near)) + 1):
                    if near[run[0]] and len(run) > 1:
                        lines.append(xy[run].round(2).tolist())
    path = ROOT / "web" / "borders.json"
    path.write_text(json.dumps(lines, separators=(",", ":")) + "\n")
    print(f"{path.name}: {len(lines)} lines, {path.stat().st_size / 1e3:.0f} KB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--borders", action="store_true")
    borders() if parser.parse_args().borders else storm()
