"""A lunch break and a holiday
===========================

Once the weekends are gone, the holidays of the exchange calendar (and the
lunch break) still show as plateaus. Trading here is from 09:00 to 12:00 and
13:30 to 17:00; Monday 20 January is a holiday. busdayaxis cuts all of them
out, and its ticks skip the holiday. For comparison, dygraphs' date axis
below, pauses shaded.
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_dygraphs_3_lunch_and_holiday.png"

# %%
# busdayaxis: lunch break and holiday cut out
# -------------------------------------------

import numpy as np
import pandas as pd
from dygraphs import Dygraph

import busdayaxis
from busdayaxis import dygraphs as bdygraphs

busday_map = busdayaxis.BusdayMap(
    bushours=[(9, 12), (13.5, 17)], holidays=["2025-01-20"]
)
dates = pd.date_range("2025-01-16 09:00", "2025-01-22 17:00", freq="10min")
# A random walk that moves only in business time.
rng = np.random.default_rng(3)
moves = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
y = 100 * np.cumprod(1 + np.where(moves, rng.normal(0, 0.002, len(dates)), 0))

# x values in business time, labelled by the busdayaxis ticker.
chart = Dygraph(
    {"x": busday_map.to_busday(dates).tolist(), "price": y.tolist()},
    title="busdayaxis: lunch break and holiday cut out",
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
