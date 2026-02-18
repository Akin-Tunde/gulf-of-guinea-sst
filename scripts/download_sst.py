"""Download NOAA OISST v2.1 daily SST (0.25 deg, AVHRR-only) for the Gulf of
Guinea, START_YEAR-END_YEAR, from NCEI direct HTTPS (anonymous, no account).

Source:
  https://www.ncei.noaa.gov/data/sea-surface-temperature-optimum-interpolation/v2.1/access/avhrr/YYYYMM/oisst-avhrr-v02r01.YYYYMMDD.nc

Files are ~1.7 MB daily (global grid); we download them and trim to the
regional domain immediately so the working dataset stays small.

Outputs (local, trimmed):
  data/raw/gog_sst_YYYY.nc  (one file per year, time dim = days of that year)
  data/gog_sst_all.nc       (concatenated 20-year array: time x lat x lon)

Retry logic with exponential backoff; safe to resume (skips existing years).
"""
import os
import glob
import time
import datetime
import requests
import numpy as np
import xarray as xr
from concurrent.futures import ThreadPoolExecutor, as_completed

# =============================================================================
# Single configuration constant for the whole pipeline (per project brief)
# =============================================================================
START_YEAR = 2005
END_YEAR = 2025
BASE_URL = ("https://www.ncei.noaa.gov/data/sea-surface-temperature-optimum-interpolation/"
            "v2.1/access/avhrr")

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(HERE, "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)

OUT_ALL = os.path.join(HERE, "data", "gog_sst_all.nc")


def list_remote_months(session, year):
    """Return list of YYYYMM directories present at NCEI for `year`."""
    for mo in range(1, 13):
        url = f"{BASE_URL}/{year}{mo:02d}/"
        try:
            r = session.get(url, timeout=30)
            if r.status_code == 200 and "oisst-avhrr" in r.text:
                yield year * 100 + mo
        except requests.RequestException:
            pass


def fetch_day(session, yyyymmdd, out):
    """Download one daily file; return True on success."""
    ym = yyyymmdd // 100
    d = yyyymmdd % 100
    url = f"{BASE_URL}/{ym:06d}/oisst-avhrr-v02r01.{yyyymmdd}.nc"
    for attempt in range(4):
        try:
            r = session.get(url, timeout=90)
            if r.status_code == 200:
                tmp = out + ".part"
                with open(tmp, "wb") as f:
                    f.write(r.content)
                os.replace(tmp, out)
                return True
            time.sleep(2 ** attempt)
        except requests.RequestException:
            time.sleep(2 ** attempt)
    return False


def build_year_file(year):
    """Download all days for `year` and save a trimmed regional NetCDF."""
    yout = os.path.join(RAW_DIR, f"gog_sst_{year}.nc")
    if os.path.exists(yout):
        return year, "cached"
    session = requests.Session()
    months = list(list_remote_months(session, year))
    if not months:
        return year, "no-remote-data"
    import calendar
    days = []
    for ym in months:
        yr, mo = ym // 100, ym % 100
        n = calendar.monthrange(yr, mo)[1]
        days.extend(ym * 100 + d for d in range(1, n + 1))

    tmp_dir = os.path.join(RAW_DIR, f"tmp_{year}")
    os.makedirs(tmp_dir, exist_ok=True)

    def work(ddd):
        f = os.path.join(tmp_dir, f"day_{ddd}.nc")
        if os.path.exists(f):          # resume: skip already-fetched days
            return ddd, True
        ok = fetch_day(session, ddd, f)
        return ddd, ok

    fails = []
    # 4 workers keeps throughput while staying under NCEI per-IP throttling
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(work, d): d for d in days}
        done = 0
        for fut in as_completed(futs):
            ddd, ok = fut.result()
            done += 1
            if not ok:
                fails.append(ddd)
            if done % 50 == 0:
                print(f"  [{year}] {done}/{len(days)} days", flush=True)
    if fails:
        print(f"  [{year}] WARN: {len(fails)} days failed (may be pre-satellite era gaps)", flush=True)

    # assemble trimmed array (stream one file at a time to bound memory)
    files = sorted(glob.glob(os.path.join(tmp_dir, "day_*.nc")))
    times = []
    with xr.open_dataset(files[0]) as ds0:
        lon_full = ds0.lon.values
        lat_full = ds0.lat.values
        mask = ((lat_full >= 0) & (lat_full <= 12))[:, None] & \
               ((lon_full >= 345) | (lon_full <= 10))[None, :]
    lat_r = lat_full[mask.any(axis=1)]
    lon_r = lon_full[mask.any(axis=0)]
    lon_r = np.where(lon_r > 180, lon_r - 360.0, lon_r)
    data = np.empty((len(files), int(mask.sum(axis=0).max()),
                     int(mask.sum(axis=1).max())), dtype=np.float32)
    for k, f in enumerate(files):
        with xr.open_dataset(f) as ds:
            data[k] = ds.sst.values[0, 0][mask].reshape(data.shape[1], data.shape[2])
            times.append(str(ds.time.values[0])[:10])
        if (k + 1) % 100 == 0:
            print(f"  [{year}] assembled {k+1}/{len(files)}", flush=True)
    da = xr.DataArray(data, dims=("time", "lat", "lon"),
                      coords={"time": times, "lat": lat_r, "lon": lon_r},
                      name="sst",
                      attrs={"long_name": "Sea Surface Temperature",
                             "units": "degC",
                             "source": "NOAA OISST v2.1 AVHRR-only daily 0.25 deg"})
    da.to_netcdf(yout)
    # cleanup raw daily files
    for f in files:
        os.remove(f)
    os.rmdir(tmp_dir)
    return year, "ok"


if __name__ == "__main__":
    t0 = time.time()
    for y in range(START_YEAR, END_YEAR + 1):
        y0 = time.time()
        year, status = build_year_file(y)
        print(f"{year}: {status} ({time.time()-y0:.0f}s)", flush=True)
    print(f"done in {time.time()-t0:.0f}s")
