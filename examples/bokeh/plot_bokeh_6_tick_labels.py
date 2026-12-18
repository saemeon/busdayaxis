"""Date labels on an axis without gaps
===================================

The usual way to drop the gaps in Bokeh is to plot against the row number and
write the dates into the labels. Bokeh then puts ticks at round row numbers
(0, 20, 40, ...), so the labels land on arbitrary times (Wed 13:45) instead
of day starts and round hours, and zoomed in, ticks between two rows show
bare numbers. busdayaxis, on the same 15-minute prices from 09:00 to 17:00,
puts ticks at day starts and round business hours that follow zoom
(``zoom_ticker``). For comparison, the row-number workaround below.
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_bokeh_6_tick_labels.png"

# %%
# busdayaxis: ticks at day starts and round hours
# -----------------------------------------------

import numpy as np
import pandas as pd
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.plotting import figure

import busdayaxis
from busdayaxis import bokeh as bbokeh

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
stamps = pd.date_range("2025-01-08 09:00", "2025-01-14 16:45", freq="15min")
dates = stamps[(stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17)]
# A random walk that moves only in business time.
rng = np.random.default_rng(6)
moves = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
y = 100 * np.cumprod(1 + np.where(moves, rng.normal(0, 0.002, len(dates)), 0))
hover = HoverTool(
    tooltips=[("date", "@date{%a %d %b %H:%M}"), ("price", "@price{0.00}")],
    formatters={"@date": "datetime"},
    mode="vline",
)

# x is business time; the hover shows the real date.
source = ColumnDataSource({"x": busday_map.to_busday(dates), "date": dates, "price": y})
p = figure(
    title="busdayaxis: BusdayMap(bushours=(9, 17)), zoom_ticker",
    height=230,
    sizing_mode="stretch_width",
    tools="xpan,xwheel_zoom,reset",
)
p.line("x", "price", source=source, color="#1f77b4", line_width=1.3)
p.add_tools(hover)
p.xaxis.update(**bbokeh.zoom_ticker(busday_map, dates[0], dates[-1]))
p

# %%
# For comparison: the row number as x, the dates in the labels
# ------------------------------------------------------------

rows = np.arange(len(dates))
source = ColumnDataSource({"x": rows, "date": dates, "price": y})
p = figure(
    title="Workaround: x = row number, dates in major_label_overrides",
    height=230,
    sizing_mode="stretch_width",
    tools="xpan,xwheel_zoom,reset",
)
p.line("x", "price", source=source, color="#1f77b4", line_width=1.3)
p.add_tools(hover.clone())
p.xaxis.major_label_overrides = {
    int(i): d.strftime("%a %H:%M") for i, d in zip(rows, dates, strict=True)
}
p
