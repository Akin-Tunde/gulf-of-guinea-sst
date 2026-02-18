# Gulf of Guinea SST Project — Final Delivery Summary

**Repository:** `gulf-of-guinea-sst` · **Data:** NOAA OISST v2.1 daily 0.25°, 2005–2025 · **Domain:** 15°W–10°E, 0°–12°N

The complete research package is finalized: a 21-year daily SST dataset assembled from the NOAA archive, five analysis notebooks with their script backends, eight publication-quality figures at 300 dpi, an annual-mean animation, and an academic README. All figures were re-generated and visually verified on the full dataset, and every bracketed placeholder in the README has been populated with the actual results.

## Headline results

| Question | Finding |
| --- | --- |
| Basin warming rate | **+0.31 °C/decade** (2005–2025, R² = 0.49) |
| Fastest-warming cell | 4.6°N, 3.9°W (Côte d'Ivoire shelf): **+0.42 °C/decade**, p < 0.001 |
| Seasonal cycle | Basin mean peaks **April ~29.4 °C**, falls to **August ~25.2 °C** (cold-tongue onset), swing ~4 °C |
| Upwelling signal | Côte d'Ivoire–Ghana cell (1°W–3°E, 4°N–6°N) is 3–4 °C cooler than surroundings in Aug–Sep; Aug–Sep trend **+0.21 °C/decade** (R² = 0.08, noisy) |
| Warmest/coolest upwelling years | Warmest Aug–Sep: 2023 (26.06 °C), 2021 (26.02 °C), 2019 (25.73 °C); coolest: 2005 (24.55 °C), 2013 (24.62 °C), 2012 (24.76 °C) |
| Marine heatwaves | Activity concentrated at the end of the record: 2024 ≈ 69 MHW days (5 events), 2020 = 11 days, 2023 = 7 days, none in 2005–2019 |
| Warmest basin-mean years | 2024 (28.41 °C), 2023 (28.38 °C), 2021 (28.23 °C), 2019 (28.19 °C), 2020 (28.13 °C) |

## What is in the package

The zip contains the full project tree: `data/gog_sst_all.nc` (147 MB, the assembled 21-year daily SST file), `data/gog_sst_stats.csv` with annual basin means, MHW counts, and upwelling Aug–Sep means, five Jupyter notebooks (nbformat 4 validated) driven by the `scripts/` analysis backends, all 300-dpi figures, the animation GIF, `requirements.txt`, `LICENSE` (MIT), and a `.gitignore` appropriate for GitHub (raw data marked as regenerated-by-pipeline).

## Usage notes for the PhD workflow

The notebooks are deterministic on the shipped data: re-running any notebook reproduces identical figures and CSVs, which is the reproducibility guarantee stated in the README. OSCAR currents could not be retrieved anonymously, so the current proxy in Notebook 3 is the Laplacian of the August SST climatology (geostrophic-relative-vorticity proxy), clearly labelled in both the figure and README; an ERA5 wind-stress alternative is available if a CDS API key is set up. For publication, cite Reynolds et al. (2007) for OISST and Hobday et al. (2016) for the heatwave methodology, both referenced in the README.
