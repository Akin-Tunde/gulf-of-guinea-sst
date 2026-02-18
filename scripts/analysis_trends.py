"""Analysis 2: Warming trends — annual-mean basin series + per-grid-cell trend map.

Outputs: figures/warming_series.png, figures/trend_map.png
"""
import sys
import numpy as np
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
from scipy import stats

sys.path.insert(0, "/home/ubuntu/gulf-of-guinea-sst/scripts")
import load_sst as ls
from style import add_coast, SST_CMAP, trend_line

START_YEAR, END_YEAR = 2005, 2025
OUT_DIR = "/home/ubuntu/gulf-of-guinea-sst/figures"

ds = __import__("xarray").open_dataset(ls.ALL_FILE)
d = ds.sst.values                      # (time, lat, lon)
dt = np.array([np.datetime64(str(t)[:10]) for t in ds.time.values])
years = dt.astype("datetime64[Y]").astype(int) + 1970
lat, lon = ds.lat.values, ds.lon.values

# ocean mask
ocean = np.isfinite(d).any(axis=0)

# annual mean SST per year (basin-wide)
annual = np.full(END_YEAR - START_YEAR + 1, np.nan)
for i, y in enumerate(range(START_YEAR, END_YEAR + 1)):
    annual[i] = np.nanmean(d[years == y])
mid_years = np.arange(START_YEAR, END_YEAR + 1) + 0.5
valid = np.isfinite(annual)
print(f"Years with data: {int(valid.sum())}/{len(annual)} (range {START_YEAR}-{END_YEAR})")

slope, inter, r2 = trend_line(mid_years[valid], annual[valid])

print("Annual-mean basin SST (°C):")
for y, v in zip(mid_years, annual):
    print(f"  {y:6.1f}: {v:.2f}")
print(f"Basin-mean linear trend: {slope*10:.3f} °C/decade, R² = {r2:.3f}")

# warming series figure
fig, ax = plt.subplots(figsize=(10, 5.2))
ax.plot(mid_years[valid], annual[valid], "o", color="#1f3a5f", ms=7, zorder=3,
        label="Annual mean SST")
xfit = np.array([START_YEAR, END_YEAR + 1])
ax.plot(xfit, np.polyval([slope, inter], xfit), "--", color="#c0392b", lw=2,
        label=f"Linear fit: {slope*10:+.2f} °C/decade (R² = {r2:.2f})")
ax.set_xlabel("Year")
ax.set_ylabel("Basin-mean SST (°C)")
ax.set_title(f"Gulf of Guinea basin-mean annual SST, {START_YEAR}–{END_YEAR} "
             f"(NOAA OISST v2.1)\nTrend: {slope*10:+.2f} °C/decade, R² = {r2:.2f}")
ax.grid(alpha=0.4, lw=0.4)
ax.legend(loc="upper left")
fig.savefig(f"{OUT_DIR}/warming_series.png", dpi=300)
print("saved warming_series.png")

# per-grid-cell trend with significance on annual-mean time series.
# Build (n_years, lat, lon) annual array first (vectorized).
annual_3d = np.full((len(mid_years), d.shape[1], d.shape[2]), np.nan, np.float32)
for k, y in enumerate(range(START_YEAR, END_YEAR + 1)):
    annual_3d[k] = np.nanmean(d[years == y], axis=0)
trend = np.full((d.shape[1], d.shape[2]), np.nan, dtype=np.float32)
pval = np.full((d.shape[1], d.shape[2]), np.nan, dtype=np.float32)
for i in range(d.shape[1]):
    for j in range(d.shape[2]):
        if not ocean[i, j]:
            continue
        vv = annual_3d[:, i, j]
        good = np.isfinite(vv)
        if good.sum() < 12:        # need >= 12 annual values
            continue
        yy = mid_years[good]
        zz = vv[good]
        r, pv = stats.pearsonr(yy, zz)
        trend[i, j] = float(np.polyfit(yy, zz, 1)[0]) * 10   # °C/decade
        pval[i, j] = pv
    if i % 10 == 0:
        print(f"  grid rows {i}/{d.shape[1]}", flush=True)

sig = (pval < 0.05) & np.isfinite(trend)
has_trend = np.isfinite(trend).any()
if has_trend:
    fast_idx = int(np.nanargmax(trend))
    i_f, j_f = np.unravel_index(fast_idx, trend.shape)
    print(f"Fastest warming cell: {lat[i_f]:.2f}°N, {lon[j_f]:.2f}°E, "
          f"{trend[i_f, j_f]:+.2f} °C/decade (p = {pval[i_f, j_f]:.3f})")
else:
    i_f = j_f = 0
    print("(not enough years of data for per-grid trend; annotation skipped)")

# 3x3 box around fastest-warming cell for annotation
print("3x3 box around fastest cell:")
print(np.array2string(trend[max(0,i_f-1):i_f+2, max(0,j_f-1):j_f+2],
                      precision=2, suppress_small=True))

# trend map figure
fig, ax = plt.subplots(figsize=(9.5, 6.5), subplot_kw={"projection": ccrs.PlateCarree()})
# hide non-significant cells (draw over them with land-like color)
trend_plot = trend.copy()
trend_plot[~sig] = np.nan
im = ax.pcolormesh(lon, lat, trend, cmap="RdYlBu_r", vmin=-0.6, vmax=0.6,
                   transform=ccrs.PlateCarree(), shading="nearest", zorder=1)
ax.set_extent([-15, 10, 0, 12], crs=ccrs.PlateCarree())
add_coast(ax)
gl = ax.gridlines(draw_labels=True, x_inline=False, y_inline=False,
                  linewidth=0.4, color="#999999", alpha=0.6)
gl.top_labels = False; gl.right_labels = False
gl.xlabel_style = {"size": 9}; gl.ylabel_style = {"size": 9}
# significance hatching
hax = fig.add_axes(ax.get_position(), projection=ccrs.PlateCarree(), zorder=2)
hax.set_extent([-15, 10, 0, 12], crs=ccrs.PlateCarree())
xx, yy = np.meshgrid(lon, lat)
hax.contourf(xx, yy, np.where(sig & np.isfinite(trend), 1, np.nan),
             levels=[0.5, 1.5], colors="none", hatches=["///"],
             transform=ccrs.PlateCarree())
hax.axis("off")
fig.colorbar(im, ax=[ax], location="bottom", shrink=0.68, pad=0.12,
             label="SST trend (°C/decade)", aspect=40)
if has_trend:
    ax.plot(lon[j_f], lat[i_f], "ks", ms=9, mec="black", mfc="none", mew=1.5, zorder=4)
    ax.annotate(f"Fastest warming\n({lat[i_f]:.1f}°N, {lon[j_f]:.1f}°E)\n{trend[i_f, j_f]:+.2f} °C/dec",
                xy=(lon[j_f], lat[i_f]), xytext=(lon[j_f] + 1.0, lat[i_f] + 2.6),
                fontsize=9.5, arrowprops=dict(arrowstyle="->", color="black", lw=1.0),
                bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="black", alpha=0.9), zorder=5)
ax.set_title(f"SST linear trend {START_YEAR}–{END_YEAR} "
             f"(NOAA OISST v2.1, 0.25°)\nHatching: significant at p < 0.05")
fig.savefig(f"{OUT_DIR}/trend_map.png", dpi=300)
print("saved trend_map.png")
ds.close()

# save intermediate stats for notebook use
if has_trend:
    np.savez(f"{OUT_DIR}/trend_stats.npz", trend=trend, pval=pval, annual=annual,
             mid_years=mid_years, lat=lat, lon=lon)
    print("saved trend_stats.npz")
