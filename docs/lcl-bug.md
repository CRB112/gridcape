# How much does MetPy's LFC bug change the storm map?

**In short:** on the August 6, 2024 map, the proposed fix changes CAPE or CIN by more than
1 J/kg or 1% in 9,076 of 24,341 columns (37%). Half of the CAPE changes are under 17 J/kg. The
largest is 552 J/kg.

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
The bug is reported in [MetPy issue 4260](https://github.com/Unidata/MetPy/issues/4260). Two
open pull requests fix it by using the LCL from the real temperature:
[PR 4067](https://github.com/Unidata/MetPy/pull/4067) and
[PR 4268](https://github.com/Unidata/MetPy/pull/4268). gridcape copies the bug on purpose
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

Measured January 1, 2027, with MetPy 1.7.1.

| | Columns changed | Median change | Largest change | Up | Down |
|---|---|---|---|---|---|
| CAPE | 11,918 (49%) | 16.6 J/kg | 552.1 J/kg | 11,834 | 84 |
| CIN | 796 (3%) | 0.3 J/kg | 96.8 J/kg | 78 | 718 |

The medians and largest changes ignore the sign, and count only the columns that changed.

The five biggest changes:

| Column | Latitude | Longitude | CAPE before | CAPE after |
|---|---|---|---|---|
| 16809 | 32.75 | -80.00 | 23.3 | 575.4 |
| 16567 | 33.00 | -80.25 | 16.8 | 558.6 |
| 16109 | 33.50 | -74.25 | 6.3 | 474.9 |
| 22490 | 26.75 | -105.75 | 33.3 | 292.3 |
| 3109 | 47.00 | -70.75 | 0.6 | 237.6 |

The 11,918 CAPE changes come from three situations:

- **The LFC sits at the too-high LCL (10,836 columns).** This is the lost slice described above.
  The fix always adds CAPE here, 124 J/kg at most.
- **MetPy finds no LFC at all (946 columns),** so it reports zero CAPE.
- **The LFC jumps to a much higher level (136 columns).** The bubble turns warmer than the air
  just below the too-high LCL, so MetPy skips that point and uses the next one up. All five of
  the biggest changes are this kind. In column 16809 the LFC is at 285 hPa with the bug and
  979 hPa without it, so nearly all of the CAPE is missed.

The 84 drops in CAPE are also jumps. There, a cold layer that was counted as CIN moves into CAPE.
In column 8115, CAPE goes from 206.6 to 109.3 while CIN goes from -96.8 to 0.

To check the script, the energy between the two LFCs was added up separately for columns 4699 (a
typical one), 16809 and 8115. It matches the script's change in CAPE to 0.001 J/kg in all three.

## Do the two fixes agree?

Yes, on this map. `scripts/lcl_prs.py` runs the real code of both pull requests, and of MetPy's
`main` branch, on all 24,341 columns (commits from January 2, 2027):

| Compared | Columns that differ at all |
|---|---:|
| MetPy 1.7.1 and `main` | 0 |
| `main` and PR 4067 | 11,918 |
| `main` and PR 4268 | 11,918 |
| PR 4067 and PR 4268 | 0 |

So the bug is still in `main`, and the results above hold for both fixes. The two could still
differ in what wasn't run here: other kinds of CAPE, and the `which_lfc` and `which_el` options.

Neither fix removes negative CAPE ([issue 1336](https://github.com/Unidata/MetPy/issues/1336)).
MetPy gives it in 42 columns of this map before either fix and in 53 after.

## Why the answer will be uncertain

- Both PRs are still open, and no maintainer has reviewed either (checked January 2, 2027). The
  fix that gets merged could be different.
  An earlier attempt, PR 4176, was closed.
- This is one map at one time, and only surface-based CAPE. The PR also changes most-unstable
  CAPE, which isn't measured here.
- The size of the change depends on how far apart the model's pressure levels are, because
  the lost slice ends at the first level above the too-high LCL.
- gridcape still has the bug, so its answers match the unfixed MetPy.

## Rerun it

```sh
uv run scripts/lcl_bug.py    # the results
uv run scripts/lcl_prs.py    # the two fixes compared
```
