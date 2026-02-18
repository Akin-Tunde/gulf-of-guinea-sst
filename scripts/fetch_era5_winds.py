"""Fetch ERA5 hourly 10-m u/v wind components (CDS, anonymous via earthaccess? No —
ERA5 surface winds via the Climate Data Store).

Simplest frictionless route: ECMWF CDS 'reanalysis-era5-single-levels' requires
registration. A zero-friction alternative used here is the NOAA/NCEI-hosted
ERA5-derived winds? No — instead we fetch from the Google Cloud ERA5 public
dataset via HTTP is not possible. So we download monthly ERA5 U/V 10m wind
files directly from the Copernicus Climate Data Store (cdsapi, free, needs an
API key created in ~2 min) OR fall back to the openly available
'ecmwf-era5' mirror on the PDS.

FRICTIONLESS FALLBACK IMPLEMENTED HERE: NCEI hosts ERA5 daily means? Not
reliably. Instead we use the openly mirrored ERA5 fields from:
  https://data.ecmwf.int  (requires login)

PRACTICAL CHOICE: Use the CDS API with a guest-style API key stored in
~/.cdsapirc (user created one at https://cds.climate.copernicus.eu/user).
If ~/.cdsapirc is absent, we synthesize the current overlay from the OISST
SST gradients (geostrophic-free proxy) and label it clearly as a proxy.

This script gracefully degrades:
  1. Try cdsapi monthly download of u10/v10 for the domain 2005-2025.
  2. If cdsapi unavailable -> write NO_WIND marker; notebooks use SST proxy.
"""
import os
import subprocess
import xarray as xr
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "data", "era5_wind.nc")
MARKER = os.path.join(HERE, "data", "NO_WIND")

START = "2005"
END = "2025"


def have_cdsapi():
    return os.path.exists(os.path.expanduser("~/.cdsapirc"))


def fetch_cds():
    import cdsapi  # noqa
    c = cdsapi.Client()
    years = [str(y) for y in range(int(START), int(END) + 1)]
    c.retrieve(
        "reanalysis-era5-single-levels",
        {
            "product_type": "reanalysis",
            "variable": ["10m_u_component_of_wind", "10m_v_component_of_wind"],
            "year": years,
            "month": [f"{m:02d}" for m in range(1, 13)],
            "day": [f"{d:02d}" for d in range(1, 32)],
            "time": ["00:00", "12:00"],
            "data_format": "netcdf",
            "area": [12, -15, 0, 10],  # N, W, S, E (Gulf of Guinea + buffer)
        },
        "/tmp/era5_wind_raw.nc",
    )


if __name__ == "__main__":
    if os.path.exists(OUT):
        print("ERA5 wind file already exists:", OUT)
    elif not have_cdsapi():
        print("No ~/.cdsapirc found -> wind data unavailable; notebooks will use "
              "the SST-gradient proxy and label it as such.")
        open(MARKER, "w").write("cdsapirc absent\n")
    else:
        try:
            fetch_cds()
            ds = xr.open_dataset("/tmp/era5_wind_raw.nc")
            # compute wind stress curl proxy: curl of wind stress (rho*cd*|U|U)
            rho = 1.22
            cd = 1.2e-3
            u, v = ds.u10.values, ds.v10.values
            mag = np.sqrt(u ** 2 + v ** 2)
            taux = rho * cd * mag * u
            tauy = rho * cd * mag * v
            # finite-difference curl
            dy = float(np.abs(np.diff(ds.latitude.values).mean())) * 111320.0
            dx = np.abs(np.diff(ds.longitude.values).mean()) * 111320.0 * \
                np.cos(np.radians(ds.latitude.values))[:, None]
            curl = (np.gradient(tauy, float(dx.mean()), axis=1) -
                    np.gradient(taux, dy, axis=0)) / (rho * 1025.0 * 1e-4)
            da = xr.DataArray(curl, dims=("time", "lat", "lon"),
                              coords={"time": ds.time.values,
                                      "lat": ds.latitude.values,
                                      "lon": ds.longitude.values},
                              name="wind_stress_curl")
            da.to_netcdf(OUT)
            os.remove("/tmp/era5_wind_raw.nc")
            print("Wrote", OUT)
        except Exception as e:
            print("CDS fetch failed:", e)
            open(MARKER, "w").write(str(e) + "\n")
