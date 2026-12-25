"""Download a US weather map and save it as columns ready for cape_cin.

    uv run scripts/prepare_data.py storm    August 6, 2024 18z, GRIB2 from AWS
    uv run scripts/prepare_data.py latest   newest GFS forecast, netCDF from Unidata's THREDDS

Writes data/storm.nc or data/latest.nc. Level 0 is the surface, then pressure decreases.
Pressure levels that are below ground are NaN.
"""

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import requests
import xarray as xr
from metpy.calc import dewpoint_from_relative_humidity
from metpy.units import units

DATA = Path(__file__).parent.parent / "data"
STORM = datetime(2024, 8, 6, 18)
SOUTH, NORTH, WEST, EAST = 25, 50, 235, 295
LEVELS = np.array([1000, 975, 950, 925, 900, *range(850, 99, -50)])  # hPa


def from_aws(time):
    """Read only the fields we need out of the 500 MB GRIB2 file."""
    import eccodes

    url = ("https://noaa-gfs-bdp-pds.s3.amazonaws.com/"
           f"gfs.{time:%Y%m%d}/{time:%H}/atmos/gfs.t{time:%H}z.pgrb2.0p25.f000")
    session = requests.Session()
    index = session.get(url + ".idx", timeout=60)
    index.raise_for_status()
    # Each index line is number:start byte:date:variable:level:...
    lines = [line.split(":") for line in index.text.splitlines()]
    where = {(line[3], line[4]): (int(line[1]), int(following[1]) - 1)
             for line, following in zip(lines, lines[1:], strict=False)}

    lat, lon = np.arange(90, -90.1, -0.25), np.arange(0, 360, 0.25)
    rows, cols = (lat >= SOUTH) & (lat <= NORTH), (lon >= WEST) & (lon <= EAST)

    def field(variable, level):
        start, end = where[variable, level]
        reply = session.get(url, headers={"Range": f"bytes={start}-{end}"}, timeout=60)
        reply.raise_for_status()
        message = eccodes.codes_new_from_message(reply.content)
        values = eccodes.codes_get_values(message).reshape(lat.size, lon.size)
        eccodes.codes_release(message)
        return values[np.ix_(rows, cols)]

    return build(
        time, lat[rows], lon[cols],
        surface_pressure=field("PRES", "surface"),
        surface_temperature=field("TMP", "2 m above ground"),
        surface_dewpoint=field("DPT", "2 m above ground"),
        temperature=np.stack([field("TMP", f"{p} mb") for p in LEVELS], axis=-1),
        humidity=np.stack([field("RH", f"{p} mb") for p in LEVELS], axis=-1),
        gfs_cape=field("CAPE", "surface"),
    )


def from_thredds():
    from siphon.catalog import TDSCatalog

    catalog = TDSCatalog("https://thredds.ucar.edu/thredds/catalog/grib/NCEP/GFS/"
                         "Global_0p25deg/catalog.xml")
    server = catalog.datasets["Latest Collection for GFS Quarter Degree Forecast"].subset()
    query = server.query().accept("netcdf4").time(datetime.now(UTC).replace(tzinfo=None))
    query.lonlat_box(WEST, EAST, SOUTH, NORTH)
    query.variables("Temperature_isobaric", "Relative_humidity_isobaric", "Pressure_surface",
                    "Temperature_height_above_ground",
                    "Dewpoint_temperature_height_above_ground",
                    "Convective_available_potential_energy_surface")
    ds = xr.open_dataset(xr.backends.NetCDF4DataStore(server.get_data(query)))

    def field(name, **pick):
        data = ds[name].isel({ds[name].dims[0]: 0})
        # The name of the height dimension changes between model runs.
        heights = [d for d in data.dims if d.startswith("height_above_ground")]
        for d in heights:
            data = data.sel({d: 2})
        return data.sel(pick).transpose("latitude", "longitude", ...)

    temperature = field("Temperature_isobaric", isobaric=LEVELS * 100.0)
    time_name = ds["Temperature_isobaric"].dims[0]
    return build(
        ds[time_name].values[0], ds.latitude.values, ds.longitude.values,
        surface_pressure=field("Pressure_surface").values,
        surface_temperature=field("Temperature_height_above_ground").values,
        surface_dewpoint=field("Dewpoint_temperature_height_above_ground").values,
        temperature=temperature.values,
        humidity=field("Relative_humidity_isobaric", isobaric=LEVELS * 100.0).values,
        gfs_cape=field("Convective_available_potential_energy_surface").values,
    )


def build(time, lat, lon, *, surface_pressure, surface_temperature, surface_dewpoint,
          temperature, humidity, gfs_cape):
    # Zero humidity has no dewpoint, so use 0.5% as the floor.
    dewpoint = dewpoint_from_relative_humidity(
        temperature * units.K, np.clip(humidity, 0.5, 100) * units.percent).m_as("K")
    pressure = np.broadcast_to(LEVELS * 100.0, temperature.shape)

    # Drop levels at or below ground, with 1 hPa to spare.
    below_ground = pressure > surface_pressure[..., None] - 100
    columns = {
        "pressure": (surface_pressure, pressure, "Pa"),
        "temperature": (surface_temperature, temperature, "K"),
        "dewpoint": (np.minimum(surface_dewpoint, surface_temperature), dewpoint, "K"),
    }
    grid = ("latitude", "longitude")
    ds = xr.Dataset(coords={"latitude": lat, "longitude": lon - 360})
    for name, (surface, above, unit) in columns.items():
        above = np.where(below_ground, np.nan, above)
        values = np.concatenate([surface[..., None], above], axis=-1)
        ds[name] = ((*grid, "level"), values.astype("float32"), {"units": unit})
    ds["gfs_cape"] = (grid, gfs_cape.astype("float32"), {"units": "J/kg"})
    ds.attrs["valid_time"] = np.datetime_as_string(np.datetime64(time), unit="m") + "Z"
    return ds


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("which", choices=["storm", "latest"])
    which = parser.parse_args().which
    ds = from_aws(STORM) if which == "storm" else from_thredds()
    if ds[["temperature", "dewpoint", "pressure"]].isel(level=0).isnull().to_dataarray().any():
        sys.exit("The download has missing surface values. Nothing was saved.")
    path = DATA / f"{which}.nc"
    ds.to_netcdf(path, encoding={v: {"zlib": True, "shuffle": True} for v in ds.data_vars})
    print(f"{path}: {ds.sizes['latitude'] * ds.sizes['longitude']} columns, "
          f"valid {ds.attrs['valid_time']}, {path.stat().st_size / 1e6:.1f} MB")
