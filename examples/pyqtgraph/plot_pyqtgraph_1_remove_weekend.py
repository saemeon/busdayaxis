"""Remove weekends
===============

Hourly prices that do not move on Saturday and Sunday. With busdayaxis the x
values are ``BusdayMap().to_busday(dates)``, and ``BusdayAxisItem`` labels
them: the weekends are cut out. For comparison, on pyqtgraph's ``DateAxisItem``
below each weekend is a flat plateau (shaded).
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_pyqtgraph_1_remove_weekend.png"

# %%
# busdayaxis: weekends cut out
# ----------------------------

import os

import numpy as np
import pandas as pd
import pyqtgraph as pg

import busdayaxis
from busdayaxis.pyqtgraph import BusdayAxisItem

app = pg.mkQApp()
pg.setConfigOptions(background="w", foreground="k", antialias=True)

busday_map = busdayaxis.BusdayMap()  # Mon-Fri, all day
dates = pd.date_range("2025-01-02", periods=13 * 24, freq="h")
# A random walk that moves only in business time.
rng = np.random.default_rng(1)
moves = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
y = 100 * np.cumprod(1 + np.where(moves, rng.normal(0, 0.002, len(dates)), 0))

# x values in business time, a BusdayAxisItem as the bottom axis.
busday_window = pg.GraphicsLayoutWidget(show=True, size=(800, 230))
busday = busday_window.addPlot(
    title="busdayaxis: BusdayMap()",
    axisItems={"bottom": BusdayAxisItem(busday_map)},
)
busday.plot(busday_map.to_busday(dates), y, pen=pg.mkPen("#1f77b4", width=1.5))
busday_window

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
plain.plot(seconds, y, pen=pg.mkPen("#1f77b4", width=1.5))
# Shade the time the busday axis leaves out: where the position stands still.
flat = np.diff(busday_map.to_busday(dates)) == 0
edges = np.flatnonzero(np.diff(np.r_[0, flat.astype(int), 0]))
for i0, i1 in zip(edges[::2], edges[1::2], strict=True):
    region = pg.LinearRegionItem(
        (seconds[i0], seconds[i1]),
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
