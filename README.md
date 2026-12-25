# gridcape

CAPE and CIN for every point on a weather map, in C++, checked against
[MetPy](https://github.com/Unidata/MetPy) 1.7.1. The same C++ runs from Python and in a
web browser.

**Status: in progress.** The math in `src/cape.cpp` is not written yet.

## Setup

```sh
./setup.sh browser    # leave out "browser" to skip the web compiler
```

## Working on the C++

Fill in `src/cape.cpp` from top to bottom. `src/cape.hpp` says what each function has to
match. After each change:

```sh
uv run pytest -x                 # recompiles, then stops at the first step that is wrong
```

Other commands:

```sh
uv run pytest -k moist_lapse                  # test one step
uv run scripts/accuracy.py                    # whole map against MetPy, with the worst misses
uv run scripts/metpy_answers.py --column 42   # MetPy's steps for one column
uv run asv run                                # speed (first time: uv run asv machine --yes)
web/build.sh                                  # compile for the browser, then run pytest again
uv run scripts/prepare_data.py latest         # download the newest forecast
```

## Files

| Path | What it is |
|---|---|
| `src/cape.cpp` | The math |
| `src/columns.cpp` | Runs the math on every column |
| `src/python.cpp`, `src/gridcape/` | The Python package |
| `web/` | The browser build |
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

The build files, data scripts, tests and CI were set up with Claude Code. Weather data is
from NOAA's GFS model.
