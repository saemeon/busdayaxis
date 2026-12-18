"""Remove weekends
===============

On a daily or hourly price chart, every weekend shows as a flat plateau or a
long straight line. With busdayaxis the x values are
``BusdayMap().to_busday(dates)``, and ``busdayaxis.dygraphs.axis`` labels them:
the weekends are gone. For comparison, the same hourly prices on dygraphs'
date axis below, weekends shaded.
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_dygraphs_1_remove_weekend.png"

# %%
# busdayaxis: weekends left out
# -----------------------------

import numpy as np
import pandas as pd
from dygraphs import Dygraph

import busdayaxis
from busdayaxis import dygraphs as bdygraphs

busday_map = busdayaxis.BusdayMap()  # Mon-Fri, all day
dates = pd.date_range("2025-01-02", periods=13 * 24, freq="h")
# A random walk that moves only in business time.
rng = np.random.default_rng(1)
moves = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
y = 100 * np.cumprod(1 + np.where(moves, rng.normal(0, 0.002, len(dates)), 0))

# x values in business time, labelled by the busdayaxis ticker.
chart = Dygraph(
    {"x": busday_map.to_busday(dates).tolist(), "price": y.tolist()},
    title="busdayaxis: BusdayMap()",
    height=260,
)
chart.options(colors=["#1f77b4"]).range_selector(height=25)
chart.axis("x", **bdygraphs.axis(busday_map, dates))
chart

# %%
# For comparison: dygraphs' date axis
# -----------------------------------

# A naive index and labelsUTC: a UTC index makes the dygraphs package add a
# ticker that calls a function dygraph.js 2.2.1 does not have.
chart = Dygraph(
    pd.DataFrame({"price": y}, index=dates), title="dygraphs date axis", height=230
)
chart.options(colors=["#1f77b4"], labels_utc=True)
# Shade the time the busday axis leaves out: where the position stands still.
flat = np.diff(busday_map.to_busday(dates)) == 0
edges = np.flatnonzero(np.diff(np.r_[0, flat.astype(int), 0]))
for i0, i1 in zip(edges[::2], edges[1::2], strict=True):
    chart.shading(dates[i0], dates[i1], color="rgba(128,128,128,0.15)")
chart
