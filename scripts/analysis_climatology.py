"""Analysis 1: Climatology — monthly maps + basin-mean seasonal cycle.

Outputs: figures/climatology_maps.png
"""
import sys
import numpy as np
import matplotlib.pyplot as plt
import cartopy.crs as ccrs

sys.path.insert(0, "/home/ubuntu/gulf-of-guinea-sst/scripts")
import load_sst as ls
from style import add_coast, SST_CMAP

START_YEAR, END_YEAR = 2005, 2025

ds = __import__("xarray").open_dataset(ls.ALL_FILE)
d = ds.sst.values
years = np.array([str(t)[:4] for t in ds.time.values]).astype(int)
months = np.array([str(t)[5:7] for t in ds.time.values]).astype(int)

lat, lon = ds.lat.values, ds.lon.values

# monthly climatology (1991-2020 baseline irrelevant here; full-record climatology)
clim = np.full((12, d.shape[1], d.shape[2]), np.nan, dtype=np.float32)
for m in range(1, 13):
    idx = months == m
    clim[m - 1] = np.nanmean(d[idx], axis=0)

# basin-mean seasonal cycle (Jan=1 ... Dec=12)
basin = np.full(12, np.nan)
for m in range(1, 13):
    basin[m - 1] = np.nanmean(d[months == m])
print("Basin-mean monthly climatology (Jan..Dec):")
for m in range(1, 13):
    print(f"  {m:2d}: {basin[m-1]:5.2f} °C")

# mask: any cell valid in at least one month is ocean; invalid everywhere = land
ocean = np.isfinite(clim).any(axis=0)
for m in range(12):
    clim[m][~ocean] = np.nan

# --- Figure: 3 representative months ---
fig = plt.figure(figsize=(16, 7.6))
gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 0.32], hspace=0.35)
axes = [fig.add_subplot(gs[0, i], projection=ccrs.PlateCarree()) for i in range(3)]
axp = fig.add_subplot(gs[1, :])
vmin, vmax = np.nanmin(clim), np.nanmax(clim)
for ax, m in zip(axes, [1, 5, 8]):
    im = ax.pcolormesh(lon, lat, clim[m - 1], cmap=SST_CMAP, vmin=vmin, vmax=vmax,
                       transform=ccrs.PlateCarree(), shading="nearest", zorder=1)
    ax.set_extent([-15, 10, 0, 12], crs=ccrs.PlateCarree())
    add_coast(ax)
    gl = ax.gridlines(draw_labels=True, x_inline=False, y_inline=False,
                      linewidth=0.4, color="#999999", alpha=0.6)
    gl.top_labels = False
    gl.right_labels = False
    gl.xlabel_style = {"size": 9}; gl.ylabel_style = {"size": 9}
    ax.set_title(f"{['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][m-1]} "
                 f"({START_YEAR}-{END_YEAR} climatology)")
fig.suptitle(f"Gulf of Guinea monthly-mean SST climatology, {START_YEAR}–{END_YEAR} "
             "(NOAA OISST v2.1, 0.25°)", y=1.02, fontsize=13)
fig.colorbar(im, ax=axes, location="bottom", shrink=0.68, pad=0.12,
             label="SST (°C)", aspect=40)
# basin-mean seasonal cycle panel
axp.plot(range(1, 13), basin, "o-", color="#1f3a5f", lw=2.2, ms=7)
axp.set_xticks(range(1, 13))
axp.set_xticklabels(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep",
                     "Oct", "Nov", "Dec"])
axp.set_ylabel("Basin-mean SST (°C)")
axp.set_title(f"Basin-mean SST seasonal cycle, {START_YEAR}–{END_YEAR} "
              "(Gulf of Guinea, 15°W–10°E, 0°–12°N)")
axp.grid(axis="y", lw=0.4, alpha=0.5)
fig.savefig("/home/ubuntu/gulf-of-guinea-sst/figures/climatology_maps.png", dpi=300)
print("saved figures/climatology_maps.png")
ds.close()
