"""Helpers shared by the bqplot examples: data and comparison figures."""

import warnings

import ipywidgets as widgets
import numpy as np
import pandas as pd

with warnings.catch_warnings():
    # bqplot 0.13 sets traitlets metadata the old way; not ours to fix.
    warnings.simplefilter("ignore", DeprecationWarning)
    import bqplot as bq

import busdayaxis
from busdayaxis import bqplot as bbqplot

COLOUR = "#1f77b4"
SHADE = "#808080"
LAYOUT = {"height": "260px", "width": "100%"}
MARGIN = {"top": 40, "bottom": 50, "left": 60, "right": 20}


def prices(
    dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap, seed: int
) -> np.ndarray:
    """Return a random walk that moves only in business time (flat elsewhere)."""
    rng = np.random.default_rng(seed)
    active = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
    steps = np.where(active, rng.normal(0, 0.002, len(dates)), 0.0)
    return 100 * np.cumprod(1 + steps)


def off_time(
    dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap
) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Return the runs of *dates* that *busday_map* collapses (no business time)."""
    flat = np.append(np.diff(busday_map.to_busday(dates)) == 0, False)
    runs: list[tuple[pd.Timestamp, pd.Timestamp]] = []
    start = None
    for i, is_flat in enumerate(flat):
        if is_flat and start is None:
            start = dates[i]
        if not is_flat and start is not None:
            if runs and start - runs[-1][1] <= dates[i] - dates[i - 1]:
                # Join a run that starts one step after the last one ends.
                start = runs.pop()[0]
            runs.append((start, dates[i]))
            start = None
    return runs


def _pan_zoom(x_scale: bq.Scale) -> bq.interacts.PanZoom:
    """Return a pan and zoom along x only."""
    return bq.interacts.PanZoom(scales={"x": [x_scale]})


def date_figure(
    dates: pd.DatetimeIndex,
    y: np.ndarray,
    busday_map: busdayaxis.BusdayMap,
    title: str,
) -> bq.Figure:
    """Return *y* on bqplot's own `DateScale`, with the off-time shaded."""
    x_scale, y_scale = bq.DateScale(), bq.LinearScale()
    marks: list[bq.Mark] = []
    y_box = bq.LinearScale(min=0, max=1)
    for start, end in off_time(dates, busday_map):
        # A closed box from 0 to 1 on a y scale of its own.
        marks.append(
            bq.Lines(
                x=np.array([start, start, end, end], dtype="datetime64[ms]"),
                y=[0.0, 1.0, 1.0, 0.0],
                scales={"x": x_scale, "y": y_box},
                fill="inside",
                colors=[SHADE],
                fill_colors=[SHADE],
                fill_opacities=[0.15],
                stroke_width=0,
            )
        )
    marks.append(
        bq.Lines(
            x=dates.values.astype("datetime64[ms]"),
            y=y,
            scales={"x": x_scale, "y": y_scale},
            colors=[COLOUR],
        )
    )
    x_axis = bq.Axis(scale=x_scale)
    y_axis = bq.Axis(scale=y_scale, side="left", tick_format=".1f")
    figure = bq.Figure(
        marks=marks,
        axes=[x_axis, y_axis],
        title=title,
        layout=LAYOUT,
        fig_margin=MARGIN,
        interaction=_pan_zoom(x_scale),
    )
    return figure


def busday_figure(
    dates: pd.DatetimeIndex,
    y: np.ndarray,
    busday_map: busdayaxis.BusdayMap,
    title: str,
) -> bq.Figure:
    """Return *y* at ``busday_map.to_busday(dates)`` with busdayaxis ticks.

    `busdayaxis.bqplot.link_zoom` recomputes the ticks on pan and zoom when
    a kernel runs; in the static page of the docs they stay fixed.
    """
    x_scale, y_scale = bq.LinearScale(), bq.LinearScale()
    line = bq.Lines(
        x=busday_map.to_busday(dates),
        y=y,
        scales={"x": x_scale, "y": y_scale},
        colors=[COLOUR],
    )
    x_axis = bq.Axis(scale=x_scale)
    bbqplot.link_zoom(x_axis, busday_map, dates[0], dates[-1])
    y_axis = bq.Axis(scale=y_scale, side="left", tick_format=".1f")
    figure = bq.Figure(
        marks=[line],
        axes=[x_axis, y_axis],
        title=title,
        layout=LAYOUT,
        fig_margin=MARGIN,
        interaction=_pan_zoom(x_scale),
    )
    return figure


def compare(top: bq.Figure, bottom: bq.Figure) -> widgets.VBox:
    """Return the two figures one above the other."""
    return widgets.VBox([top, bottom], layout={"width": "100%", "overflow": "hidden"})
