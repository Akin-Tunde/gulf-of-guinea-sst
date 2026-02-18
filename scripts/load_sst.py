"""Load the locally-downloaded Gulf of Guinea SST dataset.

Reads data/gog_sst_all.nc (time x lat x lon), applies the land mask, and
provides the standard domain coordinates used by all notebooks.
"""
import os
import numpy as np
import xarray as xr

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(HERE, "data")
ALL_FILE = os.path.join(DATA_DIR, "gog_sst_all.nc")

DOMAIN = {"lon_min": -15.0, "lon_max": 10.0, "lat_min": 0.0, "lat_max": 12.0}


def load_sst():
    """Return (data: ndarray T x Nlat x Nlon, ds: xarray.Dataset)."""
    if not os.path.exists(ALL_FILE):
        raise FileNotFoundError(
            "gog_sst_all.nc not found. Run scripts/download_sst.py first, "
            "then scripts/build_all.py to concatenate yearly files.")
    ds = xr.open_dataset(ALL_FILE)
    # land mask (NaN over land): OISST uses NaN for land cells.
    return ds, ds.sst.values


def load_land_mask():
    """Boolean ocean mask from the long-term mean (True = ocean)."""
    ds = xr.open_dataset(ALL_FILE)
    mean = ds.sst.mean(dim="time")
    mask = np.isfinite(mean.values)
    ds.close()
    return mask


def subset(ds_or_data, lat_slice=None, lon_slice=None):
    """Convenience subsetter on lat/lon values."""
    if isinstance(ds_or_data, xr.Dataset):
        return ds_or_data.sel(lat=lat_slice, lon=lon_slice)
    raise TypeError


def basin_mean(d, mask=None):
    """Mean SST over all valid ocean cells, ignoring NaNs."""
    return np.nanmean(d, axis=(-2, -1))


def point_ts(d, ds, lat, lon):
    """Time series nearest to a point (lat, lon)."""
    i = int(np.argmin(np.abs(ds.lat.values - lat)))
    j = int(np.argmin(np.abs(ds.lon.values - lon)))
    return d[:, i, j]
