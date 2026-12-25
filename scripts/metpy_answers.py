"""Get MetPy's answers for data/storm.nc.

    uv run scripts/metpy_answers.py              every column, saved to data/storm_metpy.nc
    uv run scripts/metpy_answers.py --column 42  every step for one column, for debugging
"""

import argparse
import warnings
from multiprocessing import Pool
from pathlib import Path

import metpy
import metpy.calc as mpcalc
import numpy as np
import xarray as xr
from metpy.units import units

DATA = Path(__file__).parent.parent / "data"


def load_columns():
    """Return pressure, temperature and dewpoint as (column, level) arrays in Pa and K."""
    ds = xr.load_dataset(DATA / "storm.nc")
    return [ds[v].values.reshape(-1, ds.sizes["level"]).astype(float)
            for v in ("pressure", "temperature", "dewpoint")]


def with_units(p, t, td):
    ok = ~np.isnan(p)
    return p[ok] / 100 * units.hPa, t[ok] * units.K, td[ok] * units.K


def solve(column):
    warnings.simplefilter("ignore")
    try:
        cape, cin = mpcalc.surface_based_cape_cin(*with_units(*column))
        return cape.m_as("J/kg"), cin.m_as("J/kg")
    except Exception as e:
        print("MetPy failed on a column:", repr(e))
        return np.nan, np.nan


def show(number):
    p, t, td = with_units(*(v[number] for v in load_columns()))
    p, t, td, parcel = mpcalc.parcel_profile_with_lcl(p, t, td)
    lcl_p, lcl_t = mpcalc.lcl(p[0], t[0], td[0])
    # The same virtual temperature step that cape_cin does internally.
    w = np.where(p > lcl_p, mpcalc.saturation_mixing_ratio(p[0], td[0]),
                 mpcalc.saturation_mixing_ratio(p, parcel))
    air_v = mpcalc.virtual_temperature_from_dewpoint(p, t, td)
    parcel_v = mpcalc.virtual_temperature(parcel, w)
    lfc_p, _ = mpcalc.lfc(p, air_v, td, parcel_temperature_profile=parcel_v, which="bottom")
    el_p, _ = mpcalc.el(p, air_v, td, parcel_temperature_profile=parcel_v, which="top")
    cape, cin = mpcalc.cape_cin(p, t, td, parcel)

    print(f"LCL {lcl_p.m_as('Pa'):.2f} Pa, {lcl_t.m_as('K'):.4f} K")
    print(f"LFC {lfc_p.m_as('Pa'):.2f} Pa   EL {el_p.m_as('Pa'):.2f} Pa")
    print(f"CAPE {cape.m:.3f}   CIN {cin.m:.3f} J/kg\n")
    print("pressure Pa      air K   dewpoint   parcel K  air virt.  parcel virt.")
    for row in zip(p.m_as("Pa"), t.m_as("K"), td.m_as("K"), parcel.m_as("K"),
                   air_v.m_as("K"), parcel_v.m_as("K"), strict=True):
        print("{:11.2f} {:10.4f} {:10.4f} {:10.4f} {:10.4f} {:13.4f}".format(*row))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--column", type=int)
    number = parser.parse_args().column
    if number is not None:
        show(number)
    else:
        with Pool() as pool:
            answers = np.array(pool.map(solve, zip(*load_columns(), strict=True), 100))
        ds = xr.Dataset({"cape": ("column", answers[:, 0], {"units": "J/kg"}),
                         "cin": ("column", answers[:, 1], {"units": "J/kg"})},
                        attrs={"source": f"MetPy {metpy.__version__} surface_based_cape_cin"})
        ds.to_netcdf(DATA / "storm_metpy.nc",
                     encoding={v: {"zlib": True} for v in ds.data_vars})
        print(f"{len(answers)} columns, {np.isnan(answers).any(axis=1).sum()} failed, "
              f"highest CAPE {np.nanmax(answers[:, 0]):.0f} J/kg")
