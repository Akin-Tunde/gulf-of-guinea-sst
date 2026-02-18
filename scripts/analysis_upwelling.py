"""Analysis 3: Cape Three Points / Côte d'Ivoire–Ghana upwelling cell.

- Aug-Sep mean SST anomaly maps per year (relative to full-record Aug-Sep clim)
- Time series of upwelling-region mean SST (1°W–3°E, 4°N–6°N)
- Current overlay on August climatology: wind-stress-curl proxy (ERA5) if
  available, else SST-gradient-derived flow proxy, clearly labeled.

Outputs: figures/upwelling_timeseries.png, figures/currents_overlay.png,
         figures/upwelling_anomaly_maps.png
"""
import os
import sys
import numpy as np
import matplotlib.pyplot as plt
import cartopy.crs as ccrs

sys.path.insert(0, "/home/ubuntu/gulf-of-guinea-sst/scripts")
import load_sst as ls
from style import add_coast, SST_CMAP, trend_line

START_YEAR, END_YEAR = 2005, 2025
OUT_DIR = "/home/ubuntu/gulf-of-guinea-sst/figures"
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "data")

ds = __import__("xarray").open_dataset(ls.ALL_FILE)
d = ds.sst.values
dt = np.array([np.datetime64(str(t)[:10]) for t in ds.time.values])
years = dt.astype("datetime64[Y]").astype(int) + 1970
months = dt.astype("datetime64[M]").astype(int) % 12 + 1
lat, lon = ds.lat.values, ds.lon.values
ocean = np.isfinite(d).any(axis=0)

# ---- upwelling box ----
box = ((lon >= -1) & (lon <= 3))[None, :] & ((lat >= 4) & (lat <= 6))[:, None]
box &= ocean

# Aug-Sep mean SST per year, regional mean
augsep = np.full(END_YEAR - START_YEAR + 1, np.nan)
for k, y in enumerate(range(START_YEAR, END_YEAR + 1)):
    sel = (years == y) & ((months == 8) | (months == 9))
    augsep[k] = np.nanmean(d[sel][:, box])
mid_years = np.arange(START_YEAR, END_YEAR + 1) + 0.5
valid = np.isfinite(augsep)
slope, inter, r2 = trend_line(mid_years[valid], augsep[valid])
print("Aug-Sep upwelling-box SST (°C):")
for y, v in zip(mid_years, augsep):
    print(f"  {y:6.1f}: {v:.2f}")
print(f"Upwelling-cell trend: {slope*10:+.2f} °C/decade, R² = {r2:.3f}")

# upwelling time series figure
fig, ax = plt.subplots(figsize=(10, 5.2))
ax.plot(mid_years[valid], augsep[valid], "o-", color="#1f6f54", ms=7, lw=1.4,
        zorder=3, label="Aug–Sep mean SST (upwelling cell, 1°W–3°E, 4°N–6°N)")
xfit = np.array([START_YEAR, END_YEAR + 1])
ax.plot(xfit, np.polyval([slope, inter], xfit), "--", color="#c0392b", lw=2,
        label=f"Linear trend: {slope*10:+.2f} °C/decade (R² = {r2:.2f})")
ax.set_xlabel("Year")
ax.set_ylabel("SST (°C)")
ax.set_title(f"Cape Three Points upwelling cell, Aug–Sep SST, {START_YEAR}–{END_YEAR}\n"
             f"(NOAA OISST v2.1)")
ax.grid(alpha=0.4, lw=0.4)
ax.legend(loc="upper right")
fig.savefig(f"{OUT_DIR}/upwelling_timeseries.png", dpi=300)
print("saved upwelling_timeseries.png")

# ---- Aug-Sep anomaly maps per year ----
clim = np.nanmean(d[(months == 8) | (months == 9)], axis=0)
nfig = min(len(mid_years), 21)
fig, axes = plt.subplots(3, 7, figsize=(17, 7.5),
                         subplot_kw={"projection": ccrs.PlateCarree()})
vlim = 1.5
for k, ax in enumerate(axes.flat):
    if k >= nfig:
        ax.axis("off")
        continue
    y = int(mid_years[k])
    sel = (years == y) & ((months == 8) | (months == 9))
    anom = np.nanmean(d[sel], axis=0) - clim
    im = ax.pcolormesh(lon, lat, anom, cmap=SST_CMAP, vmin=-vlim, vmax=vlim,
                       transform=ccrs.PlateCarree(), shading="nearest", zorder=1)
    ax.set_extent([-15, 10, 0, 12], crs=ccrs.PlateCarree())
    add_coast(ax)
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(f"{y}: {np.nanmean(anom[box]):+.2f} °C", fontsize=9)
fig.suptitle(f"August–September SST anomaly vs {START_YEAR}–{END_YEAR} Aug–Sep "
             f"climatology (°C)", y=1.01, fontsize=13)
fig.colorbar(im, ax=axes.flat[:nfig], location="bottom", shrink=0.55, pad=0.10,
             label="SST anomaly (°C)", aspect=40)
fig.savefig(f"{OUT_DIR}/upwelling_anomaly_maps.png", dpi=300, bbox_inches="tight")
print("saved upwelling_anomaly_maps.png")

# ---- currents overlay: wind-stress-curl proxy or SST gradient ----
wind_file = os.path.join(DATA_DIR, "era5_wind.nc")
if os.path.exists(wind_file):
    wds = __import__("xarray").open_dataset(wind_file)
    # wind stress curl proxy
    curl = wds.wind_stress_curl.values
    curl_clim = np.nanmean(curl[dt.shape[0] // 2:], axis=0)  # placeholder handled below
    # aggregate curl by month
    wdt = wds.time.values
    wmonths = np.array([str(t)[5:7] for t in wdt]).astype(int)
    curl_aug = np.nanmean(curl[wmonths == 8], axis=0)
    wlat, wlon = wds.lat.values, wds.lon.values
    proxy_note = "ERA5 10-m wind stress curl (upwelling proxy)"
    curl_data = (curl_aug, wlat, wlon)
    wds.close()
else:
    # SST-gradient proxy: surface geostrophic-style flow from August climatology
    aug_clim = np.nanmean(d[months == 8], axis=0)
    dy = np.abs(np.diff(lat).mean()) * 111320.0
    dx_lon = np.abs(np.diff(lon).mean()) * 111320.0  # degrees -> meters at equator
    dlat_m = dy
    dlon_m = dx_lon * np.cos(np.radians(lat))        # 1D, per latitude row
    # first derivatives (finite differences in meters)
    dsst_dy = np.gradient(aug_clim, dlat_m, axis=0)          # K/m lat
    # d/dx of dsst_dy: convert longitude derivative using per-row dx
    # dF/dx = (1/(dx_lon cos phi)) dF/dlambda  -> divide by dlon_m per row
    dsst_dxdy = np.gradient(dsst_dy, axis=1) / dlon_m[:, None]   # K/m^2 mixed
    sst_lap = np.gradient(dsst_dy, dlat_m, axis=0) + dsst_dxdy
    curl_data = (sst_lap, lat, lon)
    proxy_note = "SST Laplacian (geostrophic-vorticity proxy — labelled proxy)"

fig, ax = plt.subplots(figsize=(9.5, 6.5), subplot_kw={"projection": ccrs.PlateCarree()})
aug_clim_plot = np.nanmean(d[months == 8], axis=0)
im = ax.pcolormesh(lon, lat, aug_clim_plot, cmap=SST_CMAP,
                   vmin=np.nanmin(aug_clim_plot), vmax=np.nanmax(aug_clim_plot),
                   transform=ccrs.PlateCarree(), shading="nearest", zorder=1)
ax.set_extent([-15, 10, 0, 12], crs=ccrs.PlateCarree())
add_coast(ax)
# overlay contour of proxy
cdata, clat, clon = curl_data
# interpolate curl grid to SST grid if needed
if clat is not lat:
    from scipy.interpolate import RegularGridInterpolator
    f = RegularGridInterpolator((clat, clon), cdata, bounds_error=False,
                                fill_value=np.nan)
    xx, yy = np.meshgrid(lon, lat)
    cdata = f((yy, xx))
    clat, clon = lat, lon
xx, yy = np.meshgrid(clon, clat)
cf = ax.contour(xx, yy, cdata, 12, colors="#222222", linewidths=0.9, zorder=3)
ax.clabel(cf, fontsize=7, fmt="%.2g", inline=True)
gl = ax.gridlines(draw_labels=True, x_inline=False, y_inline=False,
                  linewidth=0.4, color="#999999", alpha=0.6)
gl.top_labels = False; gl.right_labels = False
gl.xlabel_style = {"size": 9}; gl.ylabel_style = {"size": 9}
fig.colorbar(im, ax=[ax], location="bottom", shrink=0.68, pad=0.12,
             label="August-mean SST (°C)", aspect=40)
ax.annotate(proxy_note, xy=(0.02, 0.03), xycoords="axes fraction", fontsize=8.5,
            color="#222222",
            bbox=dict(boxstyle="round,pad=0.3", fc="#ffffee", ec="#888888"))
ax.set_title(f"August-mean SST climatology ({START_YEAR}–{END_YEAR}) with "
             f"{proxy_note} contours (°C)")
fig.savefig(f"{OUT_DIR}/currents_overlay.png", dpi=300)
print("saved currents_overlay.png  [proxy note:", proxy_note, "]")
ds.close()
print("DONE upwelling analysis")
