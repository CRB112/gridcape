# gridcape

gridcape calculates CAPE and CIN, two numbers weather forecasters use to judge whether
thunderstorms can grow, for every point on a weather map at once. It is written in C++, runs
from Python and in a web browser, and gives the same answers as
[MetPy](https://github.com/Unidata/MetPy) 1.7.1, the standard Python weather library.

That includes a known MetPy 1.7.1 bug in where the rising air starts to float, which gridcape
copies on purpose so the answers match. Two fixes are proposed, MetPy PRs
[4067](https://github.com/Unidata/MetPy/pull/4067) and
[4268](https://github.com/Unidata/MetPy/pull/4268). On the test map they give identical answers,
and change CAPE or CIN by more than 1 J/kg or 1% in 37% of columns. [docs/lcl-bug.md](https://github.com/CRB112/gridcape/blob/main/docs/lcl-bug.md)
has the measurements.

![The gridcape web page: a US map colored by CAPE, with the air column at one point drawn on the right](https://raw.githubusercontent.com/CRB112/gridcape/main/docs/page.png)

## What are CAPE and CIN?

Picture a bubble of air at the ground that gets pushed upward. As it rises it cools. If it
stays warmer than the air around it, it keeps floating up on its own, like a hot air balloon,
and can build a thunderstorm cloud.

- **CAPE** (Convective Available Potential Energy) is how much energy that rising bubble
  gains from floating, in joules per kilogram of air (J/kg). More CAPE means stronger updrafts
  and the chance of stronger storms.
- **CIN** (Convective Inhibition) is the energy needed to push the bubble up to the point where
  it starts to float. It is zero or negative. The more negative, the harder it is for a storm to
  get started, even when CAPE is large.

To calculate them you need the pressure, temperature and dewpoint (how humid the air is) at
several heights above one place: one *column* of air. A weather model like NOAA's GFS gives
you those columns for every point on a map.

## Try it in your browser

The web page shows CAPE over the US on August 6, 2024. Click any point to see its air column,
or move the sliders to make the ground warmer or wetter and watch the whole map change. Your
browser runs the C++ itself; no server does the math. Open it at
<https://crb112.github.io/gridcape/>.

## Use it from Python

gridcape isn't on PyPI yet. Install it from GitHub, which needs Git and a C++ compiler:

```sh
pip install git+https://github.com/CRB112/gridcape
```

```python
import numpy as np
import gridcape

# One column of air, from the ground up: pressure in Pa, temperature and dewpoint in K
pressure = np.array([1000, 925, 850, 700, 600, 500, 400, 300, 250, 200, 150, 100]) * 100.0
temperature = np.array([303, 297, 291, 281, 273, 263, 250, 233, 223, 214, 208, 205.0])
dewpoint = np.array([296, 293, 287, 271, 258, 245, 232, 213, 203, 194, 188, 185.0])

cape, cin = gridcape.cape_cin(pressure, temperature, dewpoint)
print(f"CAPE {cape:.0f} J/kg, CIN {cin:.0f} J/kg")
```

This prints `CAPE 4899 J/kg, CIN -7 J/kg`. MetPy gives 4898.5 and -7.1 for the same column.

For a whole map, pass arrays with the levels as the last dimension, for example shape
`(rows, cols, levels)`; you get back CAPE and CIN with shape `(rows, cols)`. You can also pass
[Pint](https://pint.readthedocs.io) quantities, as MetPy uses, in any unit.

## How close is it to MetPy?

`uv run scripts/accuracy.py` compares gridcape with MetPy on all 24,341 columns of the test map
(`data/storm.nc`). CAPE and CIN both came within 1 J/kg or 1% of MetPy on 100.00% of columns.
The median miss was 0.00073 J/kg for CAPE and 0 J/kg for CIN.

The worst misses:

| Column | gridcape CAPE | MetPy CAPE | | Column | gridcape CIN | MetPy CIN |
|---:|---:|---:|---|---:|---:|---:|
| 18117 | 4698.54 | 4698.50 | | 9538 | -581.55 | -581.55 |
| 18360 | 4778.41 | 4778.37 | | 9059 | -483.54 | -483.55 |
| 18119 | 4822.01 | 4821.98 | | 10257 | -559.71 | -559.71 |
| 17876 | 5081.77 | 5081.73 | | 9778 | -470.70 | -470.70 |
| 18118 | 4865.07 | 4865.04 | | 10733 | -488.99 | -488.99 |

The largest miss anywhere on the map was 0.036 J/kg for CAPE and 0.0075 J/kg for CIN.

### Other days

`uv run scripts/more_maps.py` repeats the comparison on four more US maps from the GFS model,
chosen before seeing the results. Every column was again within 1 J/kg or 1% of MetPy.

| Map | Columns with CAPE, of 24,341 | Highest CAPE | Largest CAPE miss | Largest CIN miss |
|---|---:|---:|---:|---:|
| Winter cold outbreak, January 16, 2024 12z | 6,383 | 2065 | 0.016 | 0.004 |
| Spring, May 7, 2024 00z | 13,048 | 4903 | 0.027 | 0.003 |
| Summer night, July 15, 2025 06z | 12,312 | 4511 | 0.031 | 0.007 |
| Late autumn, November 20, 2024 18z | 8,559 | 2667 | 0.030 | 0.004 |

CAPE and misses are in J/kg. Columns without CAPE are easier to match, because both answers are
zero. Other regions, other models and weather balloon data haven't been tested.

## How fast is it?

On the real storm map (24,341 columns, up to 22 levels each), **gridcape takes 0.49 seconds and
MetPy takes 2 minutes 42 seconds**, each on one CPU core. That is 333 times faster.

| Whole US map | Time | Columns per second | gridcape is faster by |
|---|---:|---:|---:|
| gridcape, 1 core | 0.488 s | 49,900 | |
| MetPy 1.7.1, 12 processes (every core) | 24.4 s | 996 | 50 times |
| MetPy 1.7.1, 1 core | 162.5 s | 150 | 333 times |

MetPy's `surface_based_cape_cin` takes one column at a time, so its time is for calling it once
per column. Loading the data and attaching units are not counted. Each time is the median of
several runs (21 for gridcape, 3 for MetPy), and the slowest and fastest runs were within 0.5%
of each other.

For a single 12-level column, gridcape takes 36.6 µs and MetPy 7.47 ms, about 200 times faster.

Measured January 2, 2027 on an AMD Ryzen 5 5500 desktop (6 cores, 12 threads) with 16 GB of
memory, running Debian 13 Linux. `uv run scripts/speed.py` repeats the map timing, and
`uv run asv run` the single column.

## Working on gridcape

### Setup

```sh
./setup.sh browser    # leave out "browser" to skip the web compiler
```

### Working on the C++

The math is in `src/cape.cpp`. `src/cape.hpp` says what each function has to match. After each
change:

```sh
uv run pytest -x                 # recompiles, then stops at the first step that is wrong
```

Other commands:

```sh
uv run pytest -k moist_lapse                  # test one step
uv run scripts/accuracy.py                    # whole map against MetPy, with the worst misses
uv run scripts/metpy_answers.py --column 42   # MetPy's steps for one column
uv run scripts/speed.py                       # whole map speed against MetPy, about 10 minutes
uv run asv run                                # speed (first time: uv run asv machine --yes)
web/build.sh                                  # build the web page, then run pytest again
python3 -m http.server -d web                 # see the page at http://localhost:8000
uv run scripts/prepare_data.py latest         # download the newest forecast
```

### Files

| Path | What it is |
|---|---|
| `src/cape.cpp` | The math |
| `src/columns.cpp` | Runs the math on every column |
| `src/python.cpp`, `src/gridcape/` | The Python package |
| `web/` | The web page, and the build that compiles the C++ for it |
| `docs/lcl-bug.md` | How much a known MetPy 1.7.1 bug changes this map |
| `docs/release.md` | How to publish a release |
| `data/storm.nc` | US map for August 6, 2024 18z: 24,341 columns from the GFS model |
| `data/storm_metpy.nc` | MetPy's answers for that map |

## Similar projects

[SHARPlib](https://github.com/keltonhalbert/SHARPlib),
[xcape](https://github.com/xgcm/xcape),
[nzthermo](https://github.com/leaver2000/nzthermo) and
[metpy_mojo](https://github.com/thyn-ai/mojo-kernels/tree/main/python/metpy_mojo) also
calculate CAPE quickly.

## Credits

The math is a C++ translation of MetPy's CAPE code, by the MetPy Developers (BSD-3).

The math in `src/cape.cpp` was written by hand. Claude Code wrote the rest: the other files in
`src/` (including `parcel_path`, which draws the web page's chart line), the build files, data
scripts, tests, CI, docs and web page. Weather data is from NOAA's GFS model. Borders on the web page are from Natural Earth.
