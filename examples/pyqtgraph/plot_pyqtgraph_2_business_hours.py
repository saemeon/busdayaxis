"""Business hours, with a crosshair readout

The problem: on an intraday chart, the nights and the weekend take most of
the width, and the trading hours are squeezed between them.

15-minute prices that move only from 09:00 to 17:00, Monday to Friday. On
pyqtgraph's `DateAxisItem` the nights and the weekend are plateaus that take
most of the width. busdayaxis cuts them out; its ticks follow pan and zoom.

The x values are business days, so a mouse position is a float, not a date.
`BusdayAxisItem.datetime_at` turns it back into a datetime: here a crosshair
that shows the time under the mouse. In the docs picture the crosshair sits
at one fixed point.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_pyqtgraph_2_business_hours.png"

import pandas as pd
import pyqtgraph as pg
from _compare_pyqtgraph import (
    busday_plot,
    date_plot,
    prices,
    shade_off_time,
    show,
    stack,
)

import busdayaxis

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
dates = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="15min")
y = prices(dates, busday_map, seed=2)

plain = date_plot("pyqtgraph DateAxisItem", dates, y)
shade_off_time(plain, dates, busday_map)

busday = busday_plot("busdayaxis: BusdayMap(bushours=(9, 17))", busday_map, dates, y)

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


window = stack([plain, busday])
window.scene().sigMouseMoved.connect(on_mouse_moved)
move_crosshair(float(busday_map.to_busday(pd.Timestamp("2025-01-10 11:30"))), y.min())
show(window)
