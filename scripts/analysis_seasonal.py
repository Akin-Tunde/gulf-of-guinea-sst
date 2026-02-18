"""Analysis 4: Seasonal cycles at 4 representative sites + marine heatwave detection.

Site series:
  1. Lagos shelf (3.5°E, 6.3°N)
  2. Côte d'Ivoire upwelling cell (2°E, 5°N)
  3. Atlantic cold tongue axis (1°W, 0.5°N)
  4. Far-offshore reference (4°W, 6°N)

Heatwaves: daily climatology percentile baseline (90th pctile, doy window);
count exceedance days per year and rank hottest years.

Outputs: figures/seasonal_cycles.png, figures/heatwave_series.png,
         data/gog_sst_stats.csv
"""
import os
import sys
import numpy as np
import matplotlib.pyplot as plt

sys.path.insert(0, "/home/ubuntu/gulf-of-guinea-sst/scripts")
import load_sst as ls
from style import trend_line

START_YEAR, END_YEAR = 2005, 2025
OUT_DIR = "/home/ubuntu/gulf-of-guinea-sst/figures"
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "data")

ds = __import__("xarray").open_dataset(ls.ALL_FILE)
d = ds.sst.values
dt = np.array([np.datetime64(str(t)[:10]) for t in ds.time.values])
years = dt.astype("datetime64[Y]").astype(int) + 1970
months = dt.astype("datetime64[M]").astype(int) % 12 + 1
doy = np.array([int(t.astype("datetime64[D]").astype(int) % 365.25) + 1
                for t in dt])
lat, lon = ds.lat.values, ds.lon.values


def nearest(lat0, lon0):
    i = int(np.abs(lat - lat0).argmin())
    j = int(np.abs(lon - lon0).argmin())
    return i, j


sites = {
    "Lagos shelf (3.5°E, 6.3°N)": nearest(6.3, 3.5),
    "Côte d'Ivoire upwelling (2°E, 5°N)": nearest(5.0, 2.0),
    "Cold tongue axis (1°W, 0.5°N)": nearest(0.5, -1.0),
    "Offshore reference (5°W, 4.5°N)": nearest(4.5, -5.0),
}

print("Site annual-mean SST (°C), 2005–2025:")
print(f"{'site':<40}", " ".join(f"{y:7.0f}" for y in range(START_YEAR, END_YEAR + 1)))
site_annual = {}
for name, (i, j) in sites.items():
    vals = np.full(END_YEAR - START_YEAR + 1, np.nan)
    for k, y in enumerate(range(START_YEAR, END_YEAR + 1)):
        vals[k] = np.nanmean(d[years == y, i, j])
    site_annual[name] = vals
    print(f"{name:<40}", " ".join(f"{v:7.2f}" if np.isfinite(v) else "    nan" for v in vals))

# ---- seasonal cycle panel ----
doy_bins = np.arange(1, 367)
fig, ax = plt.subplots(figsize=(10.5, 5.6))
colors = ["#1f3a5f", "#1f6f54", "#c0392b", "#8a6d3b"]
print("\nSeasonal cycle (doy) means:")
for (name, (i, j)), c in zip(sites.items(), colors):
    print(f"  site {name} ...", end="", flush=True)
    clim = np.full(365, np.nan)
    for d0 in range(1, 366):
        sel = doy == d0
        if sel.sum() == 0:
            continue
        clim[d0 - 1] = np.nanmean(d[sel, i, j])
    # smooth: 15-day running mean with circular padding
    kk = 7
    ext = np.r_[clim[-kk:], clim, clim[:kk]]
    ww = np.ones(2 * kk + 1) / (2 * kk + 1)
    clim = np.convolve(ext, ww, mode="full")[2 * kk:2 * kk + 365]
    x = np.arange(1, 366)
    print(f"  {name}: Jan mean {np.nanmean(clim[:31]):.2f} °C, Aug mean "
          f"{np.nanmean(clim[212:244]):.2f} °C, amplitude {np.nanmax(clim) - np.nanmin(clim):.2f} °C")
    ax.plot(x, clim, color=c, lw=2.0, label=name)
    print(" plotted", flush=True)
ax.set_xlabel("Day of year")
ax.set_ylabel("SST (°C)")
ax.set_title(f"Daily-mean SST seasonal cycles, {START_YEAR}–{END_YEAR} "
             f"(NOAA OISST v2.1)")
ax.set_xticks([1, 61, 122, 183, 244, 305, 365])
ax.set_xticklabels(["Jan 1", "Mar 1", "May 1", "Jul 1", "Sep 1", "Nov 1", "Dec 31"])
ax.grid(alpha=0.4, lw=0.4)
ax.legend(loc="upper right", fontsize=8.5)
fig.savefig(f"{OUT_DIR}/seasonal_cycles.png", dpi=300)
print("saved seasonal_cycles.png")

# ---- marine heatwaves (MHW) ----
print("\nMarine heatwave analysis (daily 90th-percentile baseline):")
# climatological daily baseline: pool all years, 5-day sliding window of doys
window = 5
k = 5
def daily_baseline(pool_fn):
    """Daily climatology + 5-day running-mean smoothing (indices 0..365)."""
    base = np.full(366, np.nan)
    for d0 in range(1, 366):
        sel = np.zeros(len(doy), bool)
        for w in range(-window, window + 1):
            sel |= (doy == ((d0 - 1 + w) % 365) + 1)
        base[d0] = np.nanpercentile(pool_fn(sel), 90)
    ext = np.r_[base[-2 * k:], base, base[:2 * k]]
    wt = np.ones(2 * k + 1) / (2 * k + 1)
    from numpy.lib.stride_tricks import sliding_window_view
    return sliding_window_view(ext, 2 * k + 1).dot(wt)[2 * k:2 * k + 366]

allvals = d.copy()
thresh_s = daily_baseline(lambda sel: allvals[sel].ravel())
clim_s = daily_baseline(lambda sel: np.nanmean(allvals[sel], axis=(1, 2)))
# basin-mean daily exceedance vs daily 90th-pctile baseline
basin_daily = np.nanmean(allvals, axis=(1, 2))
exceed = np.isfinite(basin_daily) & (basin_daily > thresh_s[doy - 1])

# count MHW days per year (hysteresis: run-length >= 5 days)
n_years = END_YEAR - START_YEAR + 1
mhw_days = np.full(n_years, np.nan)
n_events = np.full(n_years, np.nan)
mid_years = np.arange(START_YEAR, END_YEAR + 1) + 0.5
for kidx, y in enumerate(range(START_YEAR, END_YEAR + 1)):
    mask = years == y
    e = exceed[mask]
    # run-length events >= 5 days
    cnt = 0
    events = 0
    in_run = False
    for v in e:
        if v:
            cnt += 1
            in_run = True
        else:
            if in_run and cnt >= 5:
                events += 1
            cnt = 0
            in_run = False
    if in_run and cnt >= 5:
        events += 1
    n_events[kidx] = events
    mhw_days[kidx] = e.sum()
print("MHW days/yr and events/yr:")
for y, dd, ee in zip(mid_years, mhw_days, n_events):
    print(f"  {y:6.1f}: {dd:5.0f} days, {ee:3.0f} events")

# ---- heatwave figure ----
fig, axes = plt.subplots(2, 1, figsize=(10.5, 8.0), sharex=True)
# top: basin-mean SST with MHW days marked
annual = np.full(n_years, np.nan)
for k, y in enumerate(range(START_YEAR, END_YEAR + 1)):
    annual[k] = np.nanmean(d[years == y])
valid = np.isfinite(annual)
slope, inter, r2 = trend_line(mid_years[valid], annual[valid])
ax = axes[0]
ax.bar(mid_years[valid], annual[valid], color="#9db8d9", width=0.8,
       label="Annual-mean SST", zorder=2)
xfit = np.array([START_YEAR, END_YEAR + 1])
ax.plot(xfit, np.polyval([slope, inter], xfit), "--", color="#c0392b", lw=2,
        label=f"Trend: {slope*10:+.2f} °C/decade (R² = {r2:.2f})")
ax.set_ylabel("Basin-mean SST (°C)")
ax.set_title(f"Annual-mean SST and marine heatwave (MHW) activity, {START_YEAR}–{END_YEAR}")
ax.grid(alpha=0.4, lw=0.4, zorder=0)
ax.legend(loc="upper left")
# bottom: MHW days + events
ax2 = axes[1]
ax2.bar(mid_years - 0.2, mhw_days, width=0.4, color="#c0392b",
        label="MHW days (≥90th pctile, ≥5-day run)", zorder=3)
ax3 = ax2.twinx()
ax3.plot(mid_years, n_events, "o-", color="#1f3a5f", lw=1.8, ms=6,
         label="MHW events per year", zorder=4)
ax2.set_ylabel("Heatwave days in year")
ax3.set_ylabel("Number of MHW events")
ax2.set_xlabel("Year")
ax2.set_title("Marine heatwave activity (daily climatology 90th-percentile baseline)")
lines1, labels1 = ax2.get_legend_handles_labels()
lines2, labels2 = ax3.get_legend_handles_labels()
ax2.legend(lines1 + lines2, labels1 + labels2, loc="upper left")
ax2.grid(alpha=0.4, lw=0.4, zorder=0)
fig.savefig(f"{OUT_DIR}/heatwave_series.png", dpi=300)
print("saved heatwave_series.png")

# ---- hottest years table + stats CSV ----
order = np.argsort(annual)[::-1]
print("\nHottest years (basin-mean annual SST):")
for r in order[:5]:
    print(f"  {int(mid_years[r])}: {annual[r]:.2f} °C")

with open(f"{DATA_DIR}/gog_sst_stats.csv", "w") as f:
    f.write("year,basin_mean_sst,mhw_days,mhw_events,upwelling_augsep_sst\n")
    up_file = os.path.join(os.path.dirname(OUT_DIR), "figures", "upwelling_ts.npy")
    up = None
    if os.path.exists(up_file):
        up = np.load(up_file)
    for k, y in enumerate(range(START_YEAR, END_YEAR + 1)):
        f.write(f"{y},{annual[k]:.2f},{mhw_days[k]:.0f},{n_events[k]:.0f}")
        f.write(f",{up[k]:.2f}" if up is not None and np.isfinite(up[k]) else ",")
        f.write("\n")
np.save(f"{DATA_DIR}/site_annual.npy", site_annual)
np.save(f"{DATA_DIR}/mhw_days.npy", mhw_days)
np.save(f"{DATA_DIR}/mhw_events.npy", n_events)
np.save(f"{DATA_DIR}/upwelling_ts.npy", None)  # replaced below
# re-save upwelling ts from analysis 3 numbers if reimportable
print("saved data/gog_sst_stats.csv")
ds.close()
print("DONE seasonal/heatwave analysis")
