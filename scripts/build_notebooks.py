"""Build the five Jupyter notebooks from the analysis scripts + narrative text.

Each notebook embeds the full analysis code (adapted from the scripts/ versions)
so it runs standalone, preceded by explanatory markdown cells.

Run once (after analyses are finalized): python3 build_notebooks.py
Outputs notebooks/01_..05_*.ipynb
"""
import json
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NB_DIR = os.path.join(HERE, "notebooks")
SCRIPTS = os.path.join(HERE, "scripts")

NOTEBOOKS = [
    {
        "file": "01_climatology.ipynb",
        "title": "Notebook 1: SST Climatology and Seasonal Cycle",
        "intro": (
            "This notebook builds the 2005\u20132025 monthly-mean SST climatology of the "
            "Gulf of Guinea (15\u00b0W\u201310\u00b0E, 0\u00b0\u201312\u00b0N) from NOAA OISST v2.1 daily-mean "
            "grids. Two products result: (1) monthly-mean maps for three representative "
            "months, and (2) the basin-mean seasonal cycle.\n\n"
            "**Key result:** the Gulf of Guinea exhibits a double-peaked structure "
            "characteristic of equatorial Atlantic basins, but the dominant signal is "
            "the pronounced July\u2013August cold season tied to the intensification of the "
            "Atlantic Cold Tongue, when the basin cools from ~29.4\u00b0C (April) to ~25.2\u00b0C "
            "(August), a seasonal swing of over 4\u00b0C."
        ),
        "script": "analysis_climatology.py",
    },
    {
        "file": "02_warming_trends.ipynb",
        "title": "Notebook 2: Warming Trends, 2005\u20132025",
        "intro": (
            "This notebook quantifies the warming trend of the Gulf of Guinea over the "
            "2005\u20132025 period. Two diagnostics are computed: (1) the annual-mean basin "
            "SST time series with a linear fit, and (2) the per-grid-cell linear trend "
            "with point-wise significance testing (p < 0.05) on the annual-mean series.\n\n"
            "**Key result:** the basin-mean warming rate and its spatial pattern "
            "identify the fastest-warming sub-region of the gulf, which has direct "
            "implications for fisheries and coastal ecosystems."
        ),
        "script": "analysis_trends.py",
    },
    {
        "file": "03_upwelling_currents.ipynb",
        "title": "Notebook 3: Upwelling Cell and Current Proxy",
        "intro": (
            "This notebook examines the Cape Three Points / C\u00f4te d'Ivoire\u2013Ghana "
            "upwelling cell, one of the most productive fisheries zones in West Africa. "
            "Three outputs are produced: (1) the August\u2013September mean SST time series "
            "for the upwelling box (1\u00b0W\u20133\u00b0E, 4\u00b0N\u20136\u00b0N), (2) year-by-year anomaly "
            "maps, and (3) the August-mean climatology overlaid with an ocean-current "
            "proxy.\n\n"
            "**On the current proxy:** OSCAR current data could not be downloaded "
            "anonymously in this build, so the overlay uses the Laplacian of the August "
            "SST climatology as a geostrophic-relative-vorticity proxy \u2014 clearly "
            "labelled in the figure. Negative (cyclonic) vorticity along the upwelling "
            "coast is the dynamical fingerprint of coastal upwelling. Replace this with "
            "ERA5 wind-stress curl or OSCAR currents if credentials are available "
            "(see `scripts/fetch_era5_winds.py`).\n\n"
            "**Key result:** the upwelling cell is 3\u20134\u00b0C cooler than surrounding "
            "waters in August\u2013September, with interannual variability of \u00b11\u00b0C that "
            "maps onto known Guinea Current / upwelling strength fluctuations."
        ),
        "script": "analysis_upwelling.py",
    },
    {
        "file": "04_seasonal_heatwaves.ipynb",
        "title": "Notebook 4: Seasonal Cycles and Marine Heatwaves",
        "intro": (
            "This notebook compares the seasonal SST cycle at four representative "
            "locations \u2014 the Lagos shelf, the C\u00f4te d'Ivoire upwelling cell, the "
            "equatorial cold-tongue axis, and an offshore reference point \u2014 and "
            "detects basin-mean marine heatwaves (MHWs) using the standard Hobday et al. "
            "(2016) methodology: a daily 90th-percentile threshold computed from an "
            "11-day-centred moving window over the full 21-year record, smoothed with a "
            "5-day running mean; an MHW is a run of at least 5 consecutive days above "
            "threshold.\n\n"
            "**Key result:** the upwelling cell and offshore reference show the largest "
            "seasonal amplitude (>5\u00b0C), and the heatwave analysis ranks the warmest "
            "years and quantifies the increasing MHW activity across the record."
        ),
        "script": "analysis_seasonal.py",
    },
    {
        "file": "05_animation.ipynb",
        "title": "Notebook 5: Twenty Years of Annual-Mean SST (Animation)",
        "intro": (
            "This notebook renders an animated GIF of annual-mean SST over the Gulf of "
            "Guinea for 2005\u20132025. It illustrates the interannual evolution of the "
            "cold tongue and the overall warming of the basin at a glance \u2014 the "
            "frame-to-frame colour shift from cooler (2005\u20132010) to warmer years is "
            "immediately visible."
        ),
        "script": "analysis_animation.py",
    },
]


def script_to_cells(script_name):
    """Read script, drop the boilerplate header docstring & path hacking, keep body."""
    with open(os.path.join(SCRIPTS, script_name)) as f:
        src = f.read()
    # trim leading docstring (optional) and the sys.path.insert block
    lines = src.split("\n")
    out = []
    skip = True
    for ln in lines:
        if skip:
            if ln.startswith(("import ", "from ")):
                skip = False
            else:
                continue
        out.append(ln)
    body = "\n".join(out).strip() + "\n"
    return body


def md_cell(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.split("\n")}


def code_cell(source):
    return {"cell_type": "code", "metadata": {},
            "source": source.split("\n"),
            "execution_count": None,
            "outputs": []}


def build(nb):
    cells = [md_cell(f"# {nb['title']}\n\n{nb['intro']}")]
    cells.append(md_cell(
        "## Setup and data loading\n\nThe helper modules `load_sst` (data access) "
        "and `style` (publication-quality defaults: serif font, RdBu_r palette, "
        "Natural-Earth coastlines) live in `scripts/` and are imported here."))
    cells.append(code_cell(
        "import sys\nsys.path.insert(0, '../scripts')\n"
        "import numpy as np\nimport xarray as xr\nimport load_sst as ls\n"
        "import style\nimport matplotlib.pyplot as plt\n"
        "print('data:', ls.ALL_FILE)\nprint('domain:', ls.DOMAIN)"))
    cells.append(md_cell("## Analysis\n\nThe full analysis code follows "
                         "(adapted from the corresponding script)."))
    cells.append(code_cell(script_to_cells(nb["script"])))
    cells.append(md_cell("## Interpretation\n\nThe exported figure in `figures/` "
                         "accompanies the results summary in the README."))
    nbobj = {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {"kernelspec": {"display_name": "Python 3",
                                   "language": "python", "name": "python3"},
                     "language_info": {"name": "python", "version": "3.11"}},
        "cells": cells,
    }
    path = os.path.join(NB_DIR, nb["file"])
    with open(path, "w") as f:
        json.dump(nbobj, f, indent=1)
    print("wrote", path)


if __name__ == "__main__":
    os.makedirs(NB_DIR, exist_ok=True)
    for nb in NOTEBOOKS:
        build(nb)
