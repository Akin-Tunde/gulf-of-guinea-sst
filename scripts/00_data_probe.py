"""Probe data access for NOAA OISST v2.1 and OSCAR currents.

All access is anonymous (no account needed).
"""
import xarray as xr
import numpy as np
import time

LON_MIN, LON_MAX = -15.0, 10.0
LAT_MIN, LAT_MAX = 0.0, 12.0


def try_opendap():
    url = ("https://psl.noaa.gov/thredds/dodsC/Datasets/noaa.oisst.v2.highres/"
           "sst.day.mean.2025.nc")
    t0 = time.time()
    ds = xr.open_dataset(url)
    print("Method 1 (PSL OpenDAP daily mean): OK in %.1fs" % (time.time() - t0))
    print("  vars:", list(ds.data_vars), "dims:", dict(ds.dims))
    lon = ds.lon.values; lat = ds.lat.values
    print("  lon:", lon.min(), lon.max(), "lat:", lat.min(), lat.max(),
          "time:", str(ds.time.values[0])[:10], "->", str(ds.time.values[-1])[:10],
          "n=", len(ds.time))
    ds.close()
    return True


def try_oscar():
    urls = [
        "https://oceandata.sci.gsfc.nasa.gov/dods/OSCAR_L4_OC_CURRENT_V2",
        "https://opendap.earthdata.nasa.gov/collections/C1214447496-POCLOUD/granules/OSCAR_L4_OC_CURRENT_V2",
    ]
    for url in urls:
        try:
            t0 = time.time()
            ds = xr.open_dataset(url)
            print("Method OSCAR (%s): OK in %.1fs" % (url[:60], time.time() - t0))
            print("  vars:", list(ds.data_vars))
            ds.close()
            return True
        except Exception as e:
            print("Method OSCAR (%s): FAILED %s" % (url[:60], e))
    return False


if __name__ == "__main__":
    try_opendap()
    try_oscar()
