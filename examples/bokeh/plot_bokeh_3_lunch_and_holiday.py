"""A holiday next to the weekend, and a lunch break
================================================

A chart cleaned of weekends still shows exchange holidays, and an intraday
chart shows the lunch break. Trading here is from 09:00 to 12:00 and 13:30 to
17:00, and Monday 20 January is a holiday. busdayaxis leaves out the holiday
together with the weekend, and the lunch breaks. Here the ticks are fixed
(``fixed_ticker``, plain values): they do not change when you zoom. For
comparison, the same prices on Bokeh's date axis below, pauses shaded.
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_bokeh_3_lunch_and_holiday.png"

# %%
# busdayaxis: lunch break and holiday left out
# --------------------------------------------

import numpy as np
import pandas as pd
from bokeh.models import BoxAnnotation, ColumnDataSource, HoverTool
from bokeh.plotting import figure

import busdayaxis
from busdayaxis import bokeh as bbokeh

busday_map = busdayaxis.BusdayMap(
    bushours=[(9, 12), (13.5, 17)], holidays=["2025-01-20"]
)
dates = pd.date_range("2025-01-16 09:00", "2025-01-22 17:00", freq="10min")
# A random walk that moves only in business time.
rng = np.random.default_rng(3)
moves = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
y = 100 * np.cumprod(1 + np.where(moves, rng.normal(0, 0.002, len(dates)), 0))

# x is business time; the hover shows the real date.
source = ColumnDataSource({"x": busday_map.to_busday(dates), "date": dates, "price": y})
p = figure(
    title="busdayaxis: lunch break and holiday left out, fixed_ticker",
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
p.xaxis.update(**bbokeh.fixed_ticker(busday_map, dates[0], dates[-1]))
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
