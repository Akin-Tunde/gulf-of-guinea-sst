"""Publication-quality matplotlib style for the gulf-of-guinea-sst project.

Quality bar: 300 dpi exports, labeled axes with units, professional font
sizing, coastlines on maps, no jet colormap.
"""
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

mpl.use("Agg")

# Balanced, jet-free diverging palette
SST_CMAP = "RdBu_r"

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif", "serif"],
    "font.size": 11,
    "axes.titlesize": 12,
    "axes.labelsize": 11,
    "legend.fontsize": 10,
    "figure.dpi": 100,          # display dpi (export at 300 via savefig dpi)
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.facecolor": "white",
    "axes.grid": False,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

# Gulf of Guinea domain
DOMAIN = dict(lon_min=-15, lon_max=10, lat_min=0, lat_max=12)


def add_coast(ax):
    """Add Natural Earth coastline and land mask to a cartopy map axis."""
    import cartopy.crs as ccrs
    import cartopy.feature as cfeature
    ax.add_feature(cfeature.LAND, facecolor="#d9d9d9", zorder=0.5)
    ax.add_feature(cfeature.COASTLINE.with_scale("50m"), linewidth=0.6,
                   edgecolor="#333333", zorder=1.5)
    ax.add_feature(cfeature.BORDERS.with_scale("110m"), linewidth=0.4,
                   edgecolor="#777777", linestyle=":", zorder=1.5)


def set_gog_extent(ax):
    ax.set_extent([DOMAIN["lon_min"], DOMAIN["lon_max"],
                   DOMAIN["lat_min"], DOMAIN["lat_max"]], crs=ccrs.PlateCarree())


def label_map(ax, title, cmap=SST_CMAP, vmin=None, vmax=None, cbar_label="SST (°C)",
              dx=2.5):
    import cartopy.crs as ccrs
    ax.set_title(title, pad=8)
    gl = ax.gridlines(draw_labels=True, x_inline=False, y_inline=False,
                      linewidth=0.4, color="#999999", alpha=0.7)
    gl.top_labels = False
    gl.right_labels = False
    gl.xlabel_style = {"size": 9}
    gl.ylabel_style = {"size": 9}
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    return gl


def trend_line(x, y):
    """Return (slope, intercept, r_squared) for a linear fit."""
    p = np.polyfit(x, y, 1)
    yfit = np.polyval(p, x)
    ss_res = np.sum((y - yfit) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else np.nan
    return p[0], p[1], r2
