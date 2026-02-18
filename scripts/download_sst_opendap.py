"""Download Gulf of Guinea SST via PSL THREDDS NCSS (fast monthly subsets).

Source: https://psl.noaa.gov/thredds/ncss/grid/Datasets/noaa.oisst.v2.highres/sst.day.mean.YYYY.nc
Monthly subsets (~0.55 MB) are fetched over HTTP; lat 0-12.125, lon 345-370
(PSL wraps -15..10 to 345..370). Outputs match the original downloader format:
  data/raw/gog_sst_YYYY.nc  (float32, time x lat x lon)

Resume-safe: skips years whose output file already exists.
"""
import os
import time
import io
import requests
import numpy as np
import xarray as xr

START_YEAR = 2005
END_YEAR = 2025
NCSS = ("https://psl.noaa.gov/thredds/ncss/grid/Datasets/"
        "noaa.oisst.v2.highres/sst.day.mean.{year}.nc")

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(HERE, "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)


def build_year(year):
    yout = os.path.join(RAW_DIR, f"gog_sst_{year}.nc")
    if os.path.exists(yout):
        print(f"{year}: cached", flush=True)
        return
    import calendar
    pieces = []
    session = requests.Session()
    for mo in range(1, 13):
        last = calendar.monthrange(year, mo)[1]
        qs = {
            "var": "sst",
            "time_start": f"{year}-{mo:02d}-01T00:00:00Z",
            "time_end": f"{year}-{mo:02d}-{last:02d}T00:00:00Z",
            # canonical OISST cell-centers: 0.125..11.875 lat,
            # 345.125..369.875 lon (=-14.875..9.875)
            "north": "11.875", "south": "0.125",
            "west": "345.125", "east": "369.875",
            "accept": "netCDF",
        }
        for attempt in range(3):
            r = session.get(NCSS.format(year=year), params=qs, timeout=300)
            if r.status_code == 200 and len(r.content) > 1000:
                break
            time.sleep(5 * (attempt + 1))
        else:
            print(f"  [{year}] WARN month {mo} failed ({r.status_code})", flush=True)
            continue
        ds = xr.open_dataset(io.BytesIO(r.content))
        pieces.append(ds)
        print(f"  [{year}] month {mo:02d} ok ({len(r.content)/1e3:.0f} kB)", flush=True)
    if not pieces:
        print(f"{year}: FAILED (no months retrieved)", flush=True)
        return
    ds = xr.concat(pieces, dim="time")
    # lon: 345..370 -> -15..10
    lon = ds.lon.values
    lon = np.where(lon > 180, lon - 360.0, lon)
    da = ds.sst.astype(np.float32)
    da = da.assign_coords(lon=lon)
    da = da.rename("sst")
    # standardize grid to lat 0.125-11.875 (48) x lon -15.0..9.875 (100)
    da = da.sel(lat=slice(0.125, 11.875), lon=slice(-15.0, 9.875))
    da.attrs.update({"long_name": "Sea Surface Temperature", "units": "degC",
                     "source": "NOAA OISST v2 high-resolution daily means "
                               "(via PSL THREDDS NCSS)"})
    da.to_netcdf(yout)
    ds.close()
    print(f"{year}: ok", flush=True)


if __name__ == "__main__":
    t0 = time.time()
    for y in range(START_YEAR, END_YEAR + 1):
        y0 = time.time()
        build_year(y)
        print(f"{y}: {time.time()-y0:.0f}s", flush=True)
    print(f"done in {time.time()-t0:.0f}s")
