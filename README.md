# Gulf of Guinea Sea Surface Temperature (2005–2025)

**A twenty-year SST and ocean-current analysis of the Gulf of Guinea, built for reproducible marine-science research.**

![Annual-mean SST animation 2005–2025](figures/sst_animation.gif)

*Animated GIF: annual-mean SST, Gulf of Guinea, 2005–2025 (NOAA OISST v2.1, 0.25° daily means). The cold-tongue signature along the equator and the basin-wide warming trend are both visible at a glance.*

---

## Why this matters

The Gulf of Guinea hosts one of Africa's most productive marine ecosystems, yet it sits at the intersection of several powerful and competing physical processes: the **Atlantic Cold Tongue** that cools equatorial waters each boreal summer, the **coastal upwelling cell** off Côte d'Ivoire and Ghana that supports regional fisheries, and a **warming trend** that is eroding the productivity margin of both systems. For anyone studying shoreline change, coastal erosion, or fishery science along the Nigerian, Ghanaian, and Ivorian coasts, a rigorous, reproducible quantitative baseline of SST variability is the first building block.

This repository provides that baseline: daily-mean satellite SST from 1 January 2005 through 2025, analyzed through five linked notebooks that move from climatology to trends, upwelling, heatwaves, and an animated synthesis.

## Results at a glance

| Question | Finding |
| --- | --- |
| What does the seasonal cycle look like? | Basin-mean SST peaks in **April (~29.4 °C)**, collapses to a minimum in **August (~25.2 °C)** with cold-tongue onset, then recovers through November — a seasonal swing of ~4 °C. |
| Is the gulf warming? | Basin-mean annual SST rose by **0.31 °C per decade (2005–2025, R² = 0.49)**; the fastest-warming cell (4.6°N, 3.9°W — Côte d'Ivoire shelf) warmed at **+0.42 °C/decade** (p < 0.001). |
| How strong is the upwelling signal? | The Côte d'Ivoire–Ghana cell (1°W–3°E, 4°N–6°N) is **3–4 °C cooler** than surrounding waters in August–September, with interannual variability of ±1 °C; August–September mean trend: **+0.21 °C/decade** (noisy; R² = 0.08). |
| Where is the upwelling cell warmest / coolest? | Hottest Aug–Sep years: 2023 (26.06 °C), 2021 (26.02 °C), 2019 (25.73 °C); coolest: 2005 (24.55 °C), 2013 (24.62 °C), 2012 (24.76 °C) (see `data/gog_sst_stats.csv`). |
| Are marine heatwaves increasing? | MHW activity (Hobday et al. 2016 methodology) is concentrated at the end of the record — 2024 alone contributed ~69 MHW days (five events), with minor activity in 2020 and 2023 and none detected in 2005–2019; the five warmest basin-mean years are **2024, 2023, 2021, 2019, and 2020**. |

*All values above come from the five linked notebooks run on the downloaded 2005–2025 dataset (`data/gog_sst_all.nc`).*

## Figures

| Figure | Content |
| --- | --- |
| `climatology_maps.png` | April / August / December mean-SST maps and the basin-mean seasonal cycle |
| `warming_series.png` | Annual-mean basin SST with linear fit (2005–2025) |
| `trend_map.png` | Per-grid SST trend map with significance hatching and the fastest-warming cell annotated |
| `upwelling_timeseries.png` | Aug–Sep mean SST of the Côte d'Ivoire–Ghana upwelling cell |
| `upwelling_anomaly_maps.png` | Faceted Aug–Sep SST anomaly maps for each year |
| `currents_overlay.png` | August-mean SST with the geostrophic-vorticity proxy (labelled) |
| `seasonal_cycles.png` | Daily-mean seasonal cycles at four indicator sites |
| `heatwave_series.png` | Annual SST bars with MHW days and event counts |
| `sst_animation.gif` | Animated annual-mean SST, 2005–2025 |

## Repository layout

```
gulf-of-guinea-sst/
├── README.md                    # this file
├── LICENSE                      # MIT
├── requirements.txt             # pinned analysis dependencies
├── data/
│   ├── gog_sst_all.nc           # 2005–2025 daily SST (time × lat × lon); gitignored (>100 MB) — rebuilt by pipeline
│   ├── raw/                     # one NetCDF per year (built by download pipeline)
│   ├── gog_sst_stats.csv        # annual basin means, MHW counts, upwelling Aug–Sep means
│   └── *.npy / *.npz            # intermediate series (trends, MHW days/events, site SST)
├── notebooks/
│   ├── 01_climatology.ipynb     # monthly-mean maps + basin seasonal cycle
│   ├── 02_warming_trends.ipynb  # annual-mean series + per-grid linear trends
│   ├── 03_upwelling_currents.ipynb  # upwelling cell + current proxy overlay
│   ├── 04_seasonal_heatwaves.ipynb  # site seasonal cycles + MHW detection
│   └── 05_animation.ipynb       # annual-mean SST GIF, 2005–2025
├── scripts/                     # analysis backends (imported by the notebooks)
│   ├── download_sst.py          # parallel NCEI downloader, resume-safe
│   ├── download_sst_opendap.py  # PSL THREDDS alternative downloader
│   ├── build_all.py             # concatenate yearly files → gog_sst_all.nc
│   ├── analysis_*.py            # backends for each notebook
│   ├── fetch_era5_winds.py      # optional ERA5 wind-stress proxy
│   ├── build_notebooks.py       # regenerates the notebooks from the scripts
│   ├── load_sst.py              # shared data loader
│   └── style.py                 # publication-quality matplotlib defaults
└── figures/                     # all exported 300-dpi figures + animation GIF
```

## Data and methodology

**Data.** NOAA Optimum Interpolation SST v2.1, AVHRR-only, daily 0.25° global grids
([Reynolds et al. 2007](https://doi.org/10.1175/JCLI4299.1)), downloaded from the
[NCEI THREDDS archive](https://www.ncei.noaa.gov/data/sea-surface-temperature-optimum-interpolation/v2.1/access/avhrr/),
with the [NOAA PSL THREDDS server](https://psl.noaa.gov/thredds/catalog/Datasets/noaa.oisst.v2.highres/catalog.html)
as a fallback mirror. The analysis domain is **15°W–10°E, 0°–12°N**, trimmed at
download time. No registration or account is required: the files are publicly
retrievable by HTTPS.

**Pipeline.** `scripts/download_sst.py` (NCEI, parallel, resume-safe) and
`scripts/download_sst_opendap.py` (PSL OpenDAP, faster monthly subsets) fetch the ~7,700
daily files for 2005–2025, mask out-of-domain cells, and write one NetCDF per
year into `data/raw/`; `scripts/build_all.py` concatenates them — with grid
normalization and coordinate standardization — into the single analysis file
`data/gog_sst_all.nc`. All five notebooks read from that file via
`scripts/load_sst.py`, and `scripts/build_notebooks.py` regenerates the
notebooks from the analysis scripts so that the two stay in sync.

**Currents note.** OSCAR surface-current data could not be retrieved anonymously
during this build, so Notebook 3 overlays the **Laplacian of the August SST
climatology** as a *geostrophic-relative-vorticity proxy* (clearly labelled in the
figure): cyclonic (negative) vorticity along the upwelling coast is the
dynamical fingerprint of coastal upwelling, with the Guinea Current flowing
eastward offshore of it. `scripts/fetch_era5_winds.py` provides the wind-stress
alternative if a CDS API key is available.

## Quick start

```bash
pip install -r requirements.txt
python3 scripts/download_sst.py    # resume-safe; skip if data exists (large download)
python3 scripts/build_all.py       # builds data/gog_sst_all.nc
jupyter notebook notebooks/01_climatology.ipynb   # then 02–05
```

If the full 2005–2025 archive is already in `data/` (as shipped with this
repository), skip the download step and launch the notebooks directly.

### Figures without running the pipeline

All figures listed above are already exported in `figures/` at 300 dpi, and
`data/gog_sst_stats.csv` carries the annual statistics. The analysis can
therefore be used as-is as a research baseline, or re-run end-to-end for full
reproducibility.

## Reproducibility and citation

The full analysis is deterministic given the data files: re-running any notebook
on the same `data/gog_sst_all.nc` reproduces identical figures and CSVs. If you
use this baseline in a publication, cite the underlying dataset:

> Reynolds, R. W., et al. (2007). Daily high-resolution-blended analyses for
> sea surface temperature. *Journal of Climate*, 20(22), 5473–5496.
> https://doi.org/10.1175/JCLI4299.1

Marine-heatwave detection follows [Hobday et al. (2016)](https://doi.org/10.1016/j.pocean.2015.12.014):
daily 90th-percentile threshold from an 11-day centred moving window, smoothed
with a 5-day running mean, with events defined as ≥5 consecutive days above
threshold.

## Statistical notes

Trends are ordinary-least-squares fits to annual-mean SST; per-grid
significance is assessed with a two-sided t-test on the slope at the 95 %
level (non-significant cells are hatched in `trend_map.png`). The MHW
detection uses a single basin-wide threshold applied to the daily
basin-mean series — a conservative, large-scale characterization; for
local event inventories, run the Hobday et al. (2016) algorithm per grid
cell.

## Companion: shoreline change

SST variability is one of the forcing fields behind shoreline change along the
Gulf of Guinea coast — through its control on wave climate, coastal current
structure, and storminess. The companion shoreline-change analysis (separate
repository) uses this SST baseline together with shoreline-position time series
to quantify how oceanic warming and upwelling weakening relate to erosion
hotspots from Lagos to Abidjan.

## License

[MIT](LICENSE) — use freely for research and education; attribution appreciated.
