"""Gaps in the data: a trading halt
================================

Hourly prices from 09:00 to 17:00 on weekdays, but no data on Thursday
9 January (a halt). Data mode (``BusdayMap(data=dates)``) cuts out the nights,
the weekend and the halt, as far as the data shows them; each gap keeps one
step. With ``spacing="equal"`` every data point gets the same width. For
comparison, pyqtgraph's ``DateAxisItem`` below draws a straight line across the
missing time (shaded).
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_pyqtgraph_4_data_gaps.png"

# %%
# busdayaxis: data mode
# ---------------------

import os

import numpy as np
import pandas as pd
import pyqtgraph as pg

import busdayaxis
from busdayaxis.pyqtgraph import BusdayAxisItem

app = pg.mkQApp()
pg.setConfigOptions(background="w", foreground="k", antialias=True)

rng = np.random.default_rng(4)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="h")
dates = stamps[
    (stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17) & (stamps.day != 9)
]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))
pen = pg.mkPen("#1f77b4", width=1.5)
points = {"symbol": "o", "symbolSize": 4, "symbolBrush": "#1f77b4", "symbolPen": None}

from_data = busdayaxis.BusdayMap(data=dates)
data_window = pg.GraphicsLayoutWidget(show=True, size=(800, 230))
data_plot = data_window.addPlot(
    title="busdayaxis: BusdayMap(data=dates)",
    axisItems={"bottom": BusdayAxisItem(from_data)},
)
data_plot.plot(from_data.to_busday(dates), y, pen=pen, **points)
data_window

# %%
# busdayaxis: equal spacing
# -------------------------

equal = busdayaxis.BusdayMap(data=dates, spacing="equal")
equal_window = pg.GraphicsLayoutWidget(show=True, size=(800, 230))
equal_plot = equal_window.addPlot(
    title="busdayaxis: BusdayMap(data=dates, spacing='equal')",
    axisItems={"bottom": BusdayAxisItem(equal)},
)
equal_plot.plot(equal.to_busday(dates), y, pen=pen, **points)
equal_window

# %%
# For comparison: pyqtgraph's DateAxisItem
# ----------------------------------------

# DateAxisItem takes seconds since 1970; utcOffset=0 shows the naive dates
# as they are, not in local time.
seconds = ((dates - pd.Timestamp(0)) / pd.Timedelta(seconds=1)).to_numpy()
plain_window = pg.GraphicsLayoutWidget(show=True, size=(800, 230))
plain = plain_window.addPlot(
    title="pyqtgraph DateAxisItem",
    axisItems={"bottom": pg.DateAxisItem(utcOffset=0)},
)
plain.plot(seconds, y, pen=pen, **points)
# Shade each step between data points that is longer than the usual step.
steps = np.diff(seconds)
for i in np.flatnonzero(steps > np.median(steps)):
    region = pg.LinearRegionItem(
        (seconds[i], seconds[i + 1]),
        movable=False,
        brush=(128, 128, 128, 40),
        pen=(0, 0, 0, 0),
    )
    plain.addItem(region)

# Run as a script, wait until the windows are closed. The docs build draws
# offscreen (QT_QPA_PLATFORM=offscreen) and goes on at once.
if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
    pg.exec()
plain_window
