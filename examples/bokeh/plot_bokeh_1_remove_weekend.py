"""Remove weekends
===============

On a price chart, every weekend shows as a flat plateau (or a long straight
line) that takes two sevenths of the width. busdayaxis plots the business
time ``BusdayMap().to_busday(dates)`` on a linear axis: the weekends are
gone, and the ticks follow zoom (``zoom_ticker``). For comparison, the same
hourly prices on Bokeh's date axis below, weekends shaded.
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_bokeh_1_remove_weekend.png"

# %%
# busdayaxis: weekends left out
# -----------------------------

import numpy as np
import pandas as pd
from bokeh.models import BoxAnnotation, ColumnDataSource, HoverTool
from bokeh.plotting import figure

import busdayaxis
from busdayaxis import bokeh as bbokeh

busday_map = busdayaxis.BusdayMap()  # Mon-Fri, all day
dates = pd.date_range("2025-01-02", periods=13 * 24, freq="h")
# A random walk that moves only in business time.
rng = np.random.default_rng(1)
moves = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
y = 100 * np.cumprod(1 + np.where(moves, rng.normal(0, 0.002, len(dates)), 0))

# x is business time; the hover shows the real date.
source = ColumnDataSource({"x": busday_map.to_busday(dates), "date": dates, "price": y})
p = figure(
    title="busdayaxis: BusdayMap(), zoom_ticker",
    height=230,
    sizing_mode="stretch_width",
    tools="xpan,xwheel_zoom,reset",
)
p.line("x", "price", source=source, color="#1f77b4", line_width=1.3)
p.add_tools(
    HoverTool(
        tooltips=[("date", "@date{%a %d %b %H:%M}"), ("price", "@price{0.00}")],
        formatters={"@date": "datetime"},
        mode="vline",
    )
)
p.xaxis.update(**bbokeh.zoom_ticker(busday_map, dates[0], dates[-1]))
p

# %%
# For comparison: Bokeh's date axis
# ---------------------------------

p = figure(
    title="Bokeh date axis",
    x_axis_type="datetime",
    height=230,
    sizing_mode="stretch_width",
    tools="xpan,xwheel_zoom,reset",
)
p.line(dates, y, color="#1f77b4", line_width=1.3)
# Shade the time the busday axis leaves out: where the position stands still.
flat = np.diff(busday_map.to_busday(dates)) == 0
edges = np.flatnonzero(np.diff(np.r_[0, flat.astype(int), 0]))
for i0, i1 in zip(edges[::2], edges[1::2], strict=True):
    p.add_layout(
        BoxAnnotation(
            left=dates[i0], right=dates[i1], fill_color="grey", fill_alpha=0.15
        )
    )
p
