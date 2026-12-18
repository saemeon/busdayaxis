"""Gaps in the data: a trading halt
================================

Where the data itself has gaps (a halt, a missing day, nights without
quotes), the chart draws long straight lines across the missing time. The
data: hourly prices from 09:00 to 17:00 on weekdays, but no data on Thursday
9 January (a halt). Data mode (``BusdayMap(data=dates)``) cuts out the nights,
the weekend and the halt, as far as the data shows them; each gap keeps one
step. With ``spacing="equal"`` every data point gets the same width. For
comparison, dygraphs' date axis at the end, gaps shaded.
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_dygraphs_4_data_gaps.png"

# %%
# busdayaxis: data mode
# ---------------------

import numpy as np
import pandas as pd
from dygraphs import Dygraph

import busdayaxis
from busdayaxis import dygraphs as bdygraphs

rng = np.random.default_rng(4)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="h")
dates = stamps[
    (stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17) & (stamps.day != 9)
]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))
points = {"colors": ["#1f77b4"], "draw_points": True, "point_size": 2}

# x values in business time, labelled by the busdayaxis ticker.
busday_map = busdayaxis.BusdayMap(data=dates)
chart = Dygraph(
    {"x": busday_map.to_busday(dates).tolist(), "price": y.tolist()},
    title="busdayaxis: BusdayMap(data=dates)",
    height=260,
)
chart.options(**points).range_selector(height=25)
chart.axis("x", **bdygraphs.axis(busday_map, dates))
chart

# %%
# busdayaxis: the same width for each data point
# ----------------------------------------------

busday_map = busdayaxis.BusdayMap(data=dates, spacing="equal")
chart = Dygraph(
    {"x": busday_map.to_busday(dates).tolist(), "price": y.tolist()},
    title="busdayaxis: BusdayMap(data=dates, spacing='equal')",
    height=260,
)
chart.options(**points).range_selector(height=25)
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
chart.options(**points, labels_utc=True)
# Shade each step between data points that is longer than the usual step.
steps = np.diff(dates.asi8)
for i in np.flatnonzero(steps > np.median(steps)):
    chart.shading(dates[i], dates[i + 1], color="rgba(128,128,128,0.15)")
chart
