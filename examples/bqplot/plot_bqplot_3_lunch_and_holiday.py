"""A lunch break and a holiday
===========================

The problem: once the weekends are gone, the holidays of the exchange
calendar (and the lunch break) still show as plateaus.

Trading from 09:00 to 12:00 and 13:30 to 17:00; Monday 20 January is a
holiday. busdayaxis cuts out the lunch breaks, nights, weekend and holiday,
and its ticks skip the holiday. For comparison, on bqplot's ``DateScale`` below
they are plateaus (shaded).
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_bqplot_3_lunch_and_holiday.png"

# %%
# busdayaxis: lunch break and holiday cut out
# -------------------------------------------
#
# ``busdayaxis.bqplot.link_zoom`` recomputes the ticks on pan and zoom when a
# kernel runs. In the static page of the docs they stay fixed.

import warnings

import numpy as np
import pandas as pd

with warnings.catch_warnings():
    # bqplot 0.13 sets traitlets metadata the old way; not ours to fix.
    warnings.simplefilter("ignore", DeprecationWarning)
    import bqplot as bq

import busdayaxis
from busdayaxis import bqplot as bbqplot

busday_map = busdayaxis.BusdayMap(
    bushours=[(9, 12), (13.5, 17)], holidays=["2025-01-20"]
)
dates = pd.date_range("2025-01-16 09:00", "2025-01-22 17:00", freq="10min")
# A random walk that moves only in business time.
rng = np.random.default_rng(3)
moves = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
y = 100 * np.cumprod(1 + np.where(moves, rng.normal(0, 0.002, len(dates)), 0))

x_scale, y_scale = bq.LinearScale(), bq.LinearScale()
line = bq.Lines(
    x=busday_map.to_busday(dates),
    y=y,
    scales={"x": x_scale, "y": y_scale},
    colors=["#1f77b4"],
)
x_axis = bq.Axis(scale=x_scale)
bbqplot.link_zoom(x_axis, busday_map, dates[0], dates[-1])
y_axis = bq.Axis(scale=y_scale, side="left", tick_format=".1f")
fig = bq.Figure(
    marks=[line],
    axes=[x_axis, y_axis],
    title="busdayaxis: lunch break and holiday cut out",
    layout={"height": "260px", "width": "100%"},
    fig_margin={"top": 40, "bottom": 50, "left": 60, "right": 20},
    interaction=bq.interacts.PanZoom(scales={"x": [x_scale]}),
)
fig

# %%
# For comparison: bqplot's date axis
# ----------------------------------

x_scale, y_scale = bq.DateScale(), bq.LinearScale()
# The shading has a y scale of its own, from 0 to 1, so it fills the height.
y_box = bq.LinearScale(min=0, max=1)
marks = []
# Shade the time the busday axis leaves out: where the position stands still.
# isclose, not ==: at midnight the position can move back by a rounding error.
flat = np.isclose(np.diff(busday_map.to_busday(dates)), 0)
edges = np.flatnonzero(np.diff(np.r_[0, flat.astype(int), 0]))
for i0, i1 in zip(edges[::2], edges[1::2], strict=True):
    x0, x1 = dates[i0], dates[i1]
    marks.append(
        bq.Lines(
            x=np.array([x0, x0, x1, x1], dtype="datetime64[ms]"),
            y=[0.0, 1.0, 1.0, 0.0],
            scales={"x": x_scale, "y": y_box},
            fill="inside",
            colors=["grey"],
            fill_colors=["grey"],
            fill_opacities=[0.15],
            stroke_width=0,
        )
    )
marks.append(
    bq.Lines(
        x=dates.values.astype("datetime64[ms]"),
        y=y,
        scales={"x": x_scale, "y": y_scale},
        colors=["#1f77b4"],
    )
)
fig = bq.Figure(
    marks=marks,
    axes=[
        bq.Axis(scale=x_scale),
        bq.Axis(scale=y_scale, side="left", tick_format=".1f"),
    ],
    title="bqplot DateScale",
    layout={"height": "260px", "width": "100%"},
    fig_margin={"top": 40, "bottom": 50, "left": 60, "right": 20},
    interaction=bq.interacts.PanZoom(scales={"x": [x_scale]}),
)
fig
