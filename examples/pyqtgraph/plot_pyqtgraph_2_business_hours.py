"""Business hours, with a crosshair readout
========================================

15-minute prices that move only from 09:00 to 17:00, Monday to Friday.
busdayaxis cuts the nights and the weekend out; its ticks follow pan and
zoom. For comparison, on pyqtgraph's ``DateAxisItem`` below the nights and the
weekend are plateaus (shaded) that take most of the width.

The x values are business days, so a mouse position is a float, not a date.
``BusdayAxisItem.datetime_at`` turns it back into a datetime: here a crosshair
that shows the time under the mouse. In the docs picture the crosshair sits
at one fixed point.
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_pyqtgraph_2_business_hours.png"

# %%
# busdayaxis: nights and the weekend cut out
# ------------------------------------------

import os

import numpy as np
import pandas as pd
import pyqtgraph as pg

import busdayaxis
from busdayaxis.pyqtgraph import BusdayAxisItem

app = pg.mkQApp()
pg.setConfigOptions(background="w", foreground="k", antialias=True)

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
dates = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="15min")
# A random walk that moves only in business time.
rng = np.random.default_rng(2)
moves = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
y = 100 * np.cumprod(1 + np.where(moves, rng.normal(0, 0.002, len(dates)), 0))

busday_window = pg.GraphicsLayoutWidget(show=True, size=(800, 230))
busday = busday_window.addPlot(
    title="busdayaxis: BusdayMap(bushours=(9, 17))",
    axisItems={"bottom": BusdayAxisItem(busday_map)},
)
busday.plot(busday_map.to_busday(dates), y, pen=pg.mkPen("#1f77b4", width=1.5))

# A crosshair: a vertical line and the datetime under the mouse.
axis = busday.getAxis("bottom")
line = pg.InfiniteLine(
    angle=90, movable=False, pen=pg.mkPen("k", style=pg.QtCore.Qt.PenStyle.DashLine)
)
readout = pg.TextItem(color="k", anchor=(0, 1))
busday.addItem(line, ignoreBounds=True)
busday.addItem(readout, ignoreBounds=True)


def move_crosshair(x: float, y: float) -> None:
    """Put the crosshair at (x, y) and show the datetime at x."""
    line.setPos(x)
    readout.setPos(x, y)
    readout.setText(f"{axis.datetime_at(x):%a %d %b %H:%M}")


def on_mouse_moved(pos: object) -> None:
    """Follow the mouse (in the window, not in the docs picture)."""
    if busday.vb.sceneBoundingRect().contains(pos):
        point = busday.vb.mapSceneToView(pos)
        move_crosshair(point.x(), point.y())


busday_window.scene().sigMouseMoved.connect(on_mouse_moved)
move_crosshair(float(busday_map.to_busday(pd.Timestamp("2025-01-10 11:30"))), y.min())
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
