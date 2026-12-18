"""Gaps in the data, and equal width per data point
================================================

Gaps in the data itself (nights, a weekend, a trading halt) are drawn as long
straight lines; and people want every data point to get the same width, as
on a category axis, but keep pan, zoom and date labels. The data: prices
every 30 minutes in the morning and every hour in the afternoon, with no data
on Thursday 9 January. Data mode (``BusdayMap(data=dates)``) leaves out the
gaps the data shows; each keeps one step. With ``spacing="equal"`` every data
point gets the same width, so the busier mornings get more room; pan and zoom
work, and the ticks follow. For comparison, Bokeh's date axis at the end,
gaps shaded.
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_bokeh_4_data_gaps.png"

# %%
# busdayaxis: data mode
# ---------------------

import numpy as np
import pandas as pd
from bokeh.models import BoxAnnotation, ColumnDataSource, HoverTool
from bokeh.plotting import figure

import busdayaxis
from busdayaxis import bokeh as bbokeh

rng = np.random.default_rng(4)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="30min")
morning = (stamps.hour >= 9) & (stamps.hour < 13)
afternoon = (stamps.hour >= 13) & (stamps.hour < 17) & (stamps.minute == 0)
dates = stamps[(stamps.weekday < 5) & (stamps.day != 9) & (morning | afternoon)]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))


def busday_figure(busday_map: busdayaxis.BusdayMap, title: str) -> figure:
    """Return a figure of the prices in business time, with ticks that follow zoom."""
    # x is business time; the hover shows the real date.
    source = ColumnDataSource(
        {"x": busday_map.to_busday(dates), "date": dates, "price": y}
    )
    p = figure(
        title=title,
        height=230,
        sizing_mode="stretch_width",
        tools="xpan,xwheel_zoom,reset",
    )
    p.line("x", "price", source=source, color="#1f77b4", line_width=1.3)
    p.scatter("x", "price", source=source, color="#1f77b4", size=4)
    p.add_tools(
        HoverTool(
            tooltips=[("date", "@date{%a %d %b %H:%M}"), ("price", "@price{0.00}")],
            formatters={"@date": "datetime"},
            mode="vline",
        )
    )
    p.xaxis.update(**bbokeh.zoom_ticker(busday_map, dates[0], dates[-1]))
    return p


busday_figure(busdayaxis.BusdayMap(data=dates), "busdayaxis: BusdayMap(data=dates)")

# %%
# busdayaxis: the same width for each data point
# ----------------------------------------------

busday_figure(
    busdayaxis.BusdayMap(data=dates, spacing="equal"),
    "busdayaxis: BusdayMap(data=dates, spacing='equal')",
)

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
p.scatter(dates, y, color="#1f77b4", size=4)
# Shade the gaps: steps longer than 1.5 typical steps (the upper quartile of
# the steps), as data mode finds them.
steps = np.diff(dates.asi8)
typical = np.quantile(steps, 0.75, method="lower")
for i in np.flatnonzero(steps > 1.5 * typical):
    p.add_layout(
        BoxAnnotation(
            left=dates[i], right=dates[i + 1], fill_color="grey", fill_alpha=0.15
        )
    )
p
