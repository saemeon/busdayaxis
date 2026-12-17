"""Helpers shared by the pyqtgraph examples: data, plots, one window of plots."""

import os

import numpy as np
import pandas as pd
import pyqtgraph as pg

import busdayaxis
from busdayaxis.pyqtgraph import BusdayAxisItem

COLOUR = "#1f77b4"
SHADE = (128, 128, 128, 40)

APP = pg.mkQApp()
pg.setConfigOptions(background="w", foreground="k", antialias=True)


def prices(
    dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap, seed: int
) -> np.ndarray:
    """Return a random walk that moves only in business time (flat elsewhere)."""
    rng = np.random.default_rng(seed)
    active = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
    steps = np.where(active, rng.normal(0, 0.002, len(dates)), 0.0)
    return 100 * np.cumprod(1 + steps)


def seconds(dates: pd.DatetimeIndex) -> np.ndarray:
    """Return *dates* as seconds since 1970, the x values of `DateAxisItem`."""
    return ((dates - pd.Timestamp(0)) / pd.Timedelta(seconds=1)).to_numpy()


def date_plot(
    title: str, dates: pd.DatetimeIndex, y: np.ndarray, **style: object
) -> pg.PlotItem:
    """Return y on pyqtgraph's own date axis, with the dates shown as given."""
    # utcOffset=0: show the naive dates as they are, not in local time.
    plot = pg.PlotItem(title=title, axisItems={"bottom": pg.DateAxisItem(utcOffset=0)})
    plot.plot(seconds(dates), y, pen=pg.mkPen(COLOUR, width=1.5), **style)
    return plot


def busday_plot(
    title: str,
    busday_map: busdayaxis.BusdayMap,
    dates: pd.DatetimeIndex,
    y: np.ndarray,
    **style: object,
) -> pg.PlotItem:
    """Return y over business time, labelled by `BusdayAxisItem`."""
    plot = pg.PlotItem(title=title, axisItems={"bottom": BusdayAxisItem(busday_map)})
    plot.plot(busday_map.to_busday(dates), y, pen=pg.mkPen(COLOUR, width=1.5), **style)
    return plot


def shade(plot: pg.PlotItem, starts: list, ends: list) -> None:
    """Shade the spans from *starts* to *ends* (datetimes) on a date axis."""
    for start, end in zip(starts, ends, strict=True):
        span = seconds(pd.DatetimeIndex([start, end]))
        region = pg.LinearRegionItem(span, movable=False, brush=SHADE, pen=(0, 0, 0, 0))
        plot.addItem(region)


def shade_off_time(
    plot: pg.PlotItem, dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap
) -> None:
    """Shade the time *busday_map* leaves out, on pyqtgraph's date axis."""
    flat = np.diff(busday_map.to_busday(dates)) == 0
    # Runs of flat steps: where one starts and where it ends.
    edges = np.diff(np.concatenate(([0], flat.astype(int), [0])))
    starts, ends = np.nonzero(edges == 1)[0], np.nonzero(edges == -1)[0]
    shade(plot, list(dates[starts]), list(dates[ends]))


def shade_gaps(plot: pg.PlotItem, dates: pd.DatetimeIndex) -> None:
    """Shade each step between data points that is longer than the usual step."""
    steps = np.diff(dates.asi8)
    gaps = np.nonzero(steps > np.median(steps))[0]
    shade(plot, list(dates[gaps]), list(dates[gaps + 1]))


def stack(
    plots: list[pg.PlotItem], width: int = 800, height: int = 230
) -> pg.GraphicsLayoutWidget:
    """Return *plots* stacked in one window."""
    layout = pg.GraphicsLayoutWidget()
    layout.setWindowTitle("busdayaxis and pyqtgraph")
    for i, plot in enumerate(plots):
        layout.addItem(plot, row=i, col=0)
    layout.resize(width, height * len(plots))
    return layout


def show(layout: pg.GraphicsLayoutWidget) -> pg.GraphicsLayoutWidget:
    """Show the window *layout* and return it.

    Run from a terminal, this waits until you close the window. The docs
    build draws offscreen (``QT_QPA_PLATFORM=offscreen``), returns at once
    and saves the window as a PNG.
    """
    layout.show()
    if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
        pg.exec()
    return layout
