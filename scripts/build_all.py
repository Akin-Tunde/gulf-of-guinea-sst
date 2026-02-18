"""Concatenate yearly trimmed NetCDFs into a single data/gog_sst_all.nc."""
import os
import glob
import numpy as np
import pandas as pd
import xarray as xr

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(HERE, "data", "raw")
OUT = os.path.join(HERE, "data", "gog_sst_all.nc")

LAT_C = np.linspace(0.125, 11.875, 48)
LON_C = np.linspace(-14.875, 9.875, 100)


def normalize(f):
    tmp = xr.open_dataset(f, decode_times=False)
    t = tmp.time.values
    if np.issubdtype(t.dtype, np.number):
        # NetCDF-Java re-encoding drops the units attribute; the values are
        # days since 1800-01-01 (default 'days since 1800-01-01 00:00:00')
        base = pd.Timestamp("1800-01-01")
        t = np.array([base + pd.Timedelta(days=float(v)) for v in t])
        tmp = tmp.drop_vars("time").assign_coords(time=t)
    else:
        ts = pd.to_datetime(
            [str(bytes(v).decode())[:10] if isinstance(v, bytes) else str(v)[:10]
             for v in t])
        tmp = tmp.drop_vars("time").assign_coords(time=np.array(ts))
    # standardize every file to the common grid (48 lat x 100 lon)
    tmp = tmp.sortby("lon").sortby("lat")
    tmp = tmp.sel(lat=slice(0.0, 12.25)).sel(lon=slice(-15.125, 10.125))
    # clip to the canonical domain (some files include the 12.125/-15.0/10.0 edges)
    tmp = tmp.sel(lat=(tmp.lat >= 0.125) & (tmp.lat <= 11.875),
                  lon=(tmp.lon >= -14.875) & (tmp.lon <= 9.875))
    # the selected grid is exactly the canonical one (0.125..11.875, -14.875..9.875);
    # verify and assign canonical float64 coords without touching the data
    assert tmp.sizes["lat"] == 48 and tmp.sizes["lon"] == 100, (
        f"{f}: unexpected grid {dict(tmp.sizes)}")
    assert np.allclose(tmp.lat.values, LAT_C) and np.allclose(tmp.lon.values, LON_C), (
        f"{f}: grid mismatch")
    tmp = tmp.assign_coords(lat=LAT_C, lon=LON_C)
    return tmp


if __name__ == "__main__":
    files = sorted(glob.glob(os.path.join(RAW, "gog_sst_*.nc")))
    print(f"Found {len(files)} yearly files")
    das = [normalize(f) for f in files]
    try:
        ds = xr.concat(das, dim="time", join="exact")
    except xr.structure.alignment.AlignmentError:
        print("concat failed; comparing each file to the canonical grid...")
        for f, d in zip(files, das):
            name = os.path.basename(f)
            lat_ok = np.array_equal(d.lat.values, LAT_C)
            lon_ok = np.array_equal(d.lon.values, LON_C)
            nan_frac = float(np.isnan(d.sst.values).mean())
            print(f"  {name}: lat {'OK' if lat_ok else 'MISMATCH'} | "
                  f"lon {'OK' if lon_ok else 'MISMATCH'} | "
                  f"sizes {dict(d.sizes)} | NaN {nan_frac:.1%}")
        raise
    print("time range:", str(ds.time.values[0])[:10], "->",
          str(ds.time.values[-1])[:10], "n =", len(ds.time))
    ds.to_netcdf(OUT)
    ds.close()
    # quick sanity
    d = xr.open_dataset(OUT)
    print("loaded:", dict(d.sizes), "mean SST =",
          round(float(np.nanmean(d.sst.values)), 2), "°C")
    d.close()
    print("wrote", OUT, f"({os.path.getsize(OUT)//10**6} MB)")
