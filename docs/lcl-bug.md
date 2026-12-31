# How much does MetPy's LFC bug change the storm map?

**Not measured yet: run `uv run scripts/lcl_bug.py`.** The machine this was written on had no
Python environment with MetPy, so this page explains the question and the method but has no
results. Every number below comes from MetPy's code or from PR 4067, not from this map.

## The words

Picture a bubble of air lifted from the ground. It cools as it rises. At the **LCL** (lifting
condensation level) it cools to its dewpoint, and a cloud forms. Above that, the bubble may
become warmer than the air around it, and from then on it rises by itself. That height is the
**LFC** (level of free convection). **CAPE** is the energy the bubble gains while it's warmer
than its surroundings, in J/kg. More CAPE means stronger storms are possible. **CIN** is the
energy that has to be pushed in first to lift the bubble through the layer where it's colder
than its surroundings. It's zero or negative.

## The bug

MetPy compares the bubble with the air using *virtual* temperature, a slightly warmer
temperature that accounts for water vapour. In MetPy 1.7.1, `lfc()` and `el()` also work out
the LCL again from that virtual temperature. Warmer air needs to rise further before it
reaches its dewpoint, so this LCL comes out too high. The LFC can't be below the LCL, so when
the bubble is warmer than the air right from the cloud base, the LFC lands too high too. The
energy of the slice between the real LCL and the too-high one is then left out of CAPE and
added into the CIN sum instead.
[MetPy PR 4067](https://github.com/Unidata/MetPy/pull/4067) fixes this by giving `lfc()` and
`el()` the LCL from the real temperature. gridcape copies the bug on purpose
(`src/cape.cpp:164`) so it matches 1.7.1.

## How it is measured

`scripts/lcl_bug.py` runs MetPy 1.7.1's `surface_based_cape_cin` twice on all 24,341 columns of
`data/storm.nc` (GFS, August 6, 2024 18z): once as it is, and once with the PR's fix patched in
while the script runs. The installed MetPy isn't changed. Before it touches the map, the
script runs the example from `cape_cin`'s own documentation. The PR says that example should
give 4830.74608 J/kg before the fix and 4902.33809 J/kg after it, and the script stops if
either doesn't match. It also stops unless the unfixed run reproduces `data/storm_metpy.nc`
exactly. Then it prints how many columns change, the median and largest change in CAPE and
CIN, the five biggest changes, and one typical column to check by hand with
`uv run scripts/metpy_answers.py --column N`.

## Results

Not measured yet.

## Why the answer will be uncertain

- PR 4067 is still open and hasn't been reviewed. The fix that gets merged could be different.
  An earlier attempt, PR 4176, was closed.
- The script copies what the PR *does* on this path, not its exact code. It is checked
  against one of the PR's numbers, not all of them.
- This is one map at one time, and only surface-based CAPE. The PR also changes most-unstable
  CAPE, which isn't measured here.
- The size of the change depends on how far apart the model's pressure levels are, because
  the lost slice ends at the first level above the too-high LCL.
- gridcape still has the bug, so its answers match the unfixed MetPy.

## Rerun it

```sh
uv run scripts/lcl_bug.py
```
