"""Analysis 5: Animated GIF of annual-mean SST, 2005-2025.

Outputs: figures/sst_animation.gif  (also one frame as preview png)
"""
import os
import sys
import io
import numpy as np
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
from PIL import Image

sys.path.insert(0, "/home/ubuntu/gulf-of-guinea-sst/scripts")
import load_sst as ls
from style import add_coast, SST_CMAP

START_YEAR, END_YEAR = 2005, 2025
OUT_DIR = "/home/ubuntu/gulf-of-guinea-sst/figures"

ds = __import__("xarray").open_dataset(ls.ALL_FILE)
d = ds.sst.values
dt = np.array([np.datetime64(str(t)[:10]) for t in ds.time.values])
years = dt.astype("datetime64[Y]").astype(int) + 1970
lat, lon = ds.lat.values, ds.lon.values
ocean = np.isfinite(d).any(axis=0)

# annual means
annual = {}
for y in range(START_YEAR, END_YEAR + 1):
    annual[y] = np.nanmean(d[years == y], axis=0)
for y in annual:
    annual[y][~ocean] = np.nan

vmin = float(np.nanmin(list(annual.values())))
vmax = float(np.nanmax(list(annual.values())))
print(f"SST range across years: {vmin:.2f} to {vmax:.2f} °C")

fig, ax = plt.subplots(figsize=(11, 7), subplot_kw={"projection": ccrs.PlateCarree()})
im = ax.pcolormesh(lon, lat, annual[START_YEAR], cmap=SST_CMAP, vmin=vmin, vmax=vmax,
                   transform=ccrs.PlateCarree(), shading="nearest", zorder=1)
ax.set_extent([-15, 10, 0, 12], crs=ccrs.PlateCarree())
add_coast(ax)
gl = ax.gridlines(draw_labels=True, x_inline=False, y_inline=False,
                  linewidth=0.4, color="#999999", alpha=0.6)
gl.top_labels = False; gl.right_labels = False
gl.xlabel_style = {"size": 10}; gl.ylabel_style = {"size": 10}
fig.colorbar(im, ax=[ax], location="bottom", shrink=0.68, pad=0.10,
             label="Annual-mean SST (°C)", aspect=40)
title = ax.set_title(f"Gulf of Guinea annual-mean SST — {START_YEAR}", fontsize=15)
mean_txt = ax.text(0.985, 0.035, "", transform=ax.transAxes, ha="right",
                   fontsize=10, color="#222222", zorder=5,
                   bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#888888", alpha=0.9))

frames = []
for y in range(START_YEAR, END_YEAR + 1):
    im.set_array(annual[y].ravel())
    m = np.nanmean(annual[y])
    title.set_text(f"Gulf of Guinea annual-mean SST — {y}")
    mean_txt.set_text(f"Basin mean: {m:.2f} °C")
    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba())[:, :, :3]
    frames.append(Image.fromarray(buf, "RGB"))
print(f"rendered {len(frames)} frames")

frames[0].save(f"{OUT_DIR}/sst_animation.gif", save_all=True, append_images=frames[1:],
               duration=1200, loop=0, optimize=False)
# also save frame 2005 and 2025 preview pngs
frames[0].save(f"{OUT_DIR}/frame_2005.png")
frames[-1].save(f"{OUT_DIR}/frame_2025.png")
print(f"first frame: {frames[0].size}")
print(f"saved {OUT_DIR}/sst_animation.gif ({os.path.getsize(f'{OUT_DIR}/sst_animation.gif')/1e6:.1f} MB)")
ds.close()
