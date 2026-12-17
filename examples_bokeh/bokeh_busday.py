"""A busday axis in Bokeh and hvPlot, from the same `busdayaxis.BusdayMap`.

Writes four figures to one HTML file (default
``docs/assets/libraries/bokeh.html``, shown on the docs page
``docs/libraries/bokeh.md``; pass another path as the first argument).
BokehJS comes from the CDN.

1. Bokeh, fixed ticks (``fixed_ticker``): nights, the lunch break and the
   weekend left out.
2. Bokeh, ticks that follow pan and zoom (``zoom_ticker``), in data mode
   with ``spacing="equal"``.
3. hvPlot, fixed ticks through the ``xticks`` option.
4. hvPlot, ticks that follow zoom through a hook.

The hover tool shows the real date from a ``date`` column. Bokeh has no
date axis with gaps (bokeh issue 11593): the x values are business time,
``BusdayMap.to_busday(dates)``, on a linear axis.

Not part of the Matplotlib gallery: it needs Bokeh and hvPlot.
"""

import sys

import holoviews as hv
import hvplot.pandas  # noqa: F401  (registers df.hvplot)
import numpy as np
import pandas as pd
from bokeh.layouts import column
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.plotting import figure, save
from bokeh.resources import CDN

import busdayaxis
from busdayaxis import bokeh as bbokeh

rng = np.random.default_rng(0)

# 30-minute prices in the morning, hourly in the afternoon, a half day on
# Wednesday and an outage on Thursday (as in the plotly example).
stamps = []
for day in pd.date_range("2025-01-06", "2025-01-17", freq="D"):
    if day.weekday() >= 5 or day.day == 9:
        continue
    stamps.extend(pd.date_range(day + pd.Timedelta(hours=9), periods=6, freq="30min"))
    if day.day != 8:
        stamps.extend(pd.date_range(day + pd.Timedelta(hours=13), periods=4, freq="h"))
dates = pd.DatetimeIndex(stamps)
prices = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))
start, end = dates[0], dates[-1]


def price_figure(bmap: busdayaxis.BusdayMap, title: str) -> figure:
    """Return a Bokeh figure of the prices at their business-time positions."""
    source = ColumnDataSource(
        {"x": bmap.to_busday(dates), "date": dates, "price": prices}
    )
    p = figure(
        title=title,
        height=280,
        sizing_mode="stretch_width",
        tools="xpan,xwheel_zoom,reset",
    )
    p.line("x", "price", source=source)
    p.scatter("x", "price", source=source, size=4)
    p.add_tools(
        HoverTool(
            tooltips=[("date", "@date{%a %d %b %H:%M}"), ("price", "@price{0.00}")],
            formatters={"@date": "datetime"},
        )
    )
    return p


# 1. Fixed ticks: bushours with a lunch break, weekends.
schedule = busdayaxis.BusdayMap(bushours=[(9, 12), (13, 17)])
p1 = price_figure(schedule, "Bokeh, fixed_ticker: bushours=[(9, 12), (13, 17)]")
p1.xaxis.update(**bbokeh.fixed_ticker(schedule, start, end))

# 2. Ticks that follow zoom; data mode, every entry the same width.
equal = busdayaxis.BusdayMap(data=dates, spacing="equal")
p2 = price_figure(equal, "Bokeh, zoom_ticker: data=dates, spacing='equal'")
p2.xaxis.update(**bbokeh.zoom_ticker(equal, start, end))

# 3. hvPlot: the x column is business time; hover shows the date column.
frame = pd.DataFrame({"x": schedule.to_busday(dates), "date": dates, "price": prices})
offset = schedule.ticks(start, end).offset
h3 = frame.hvplot.line(
    x="x", y="price", hover_cols=["date"], height=280, responsive=True
).opts(
    xticks=bbokeh.xticks(schedule, start, end),
    xlabel=offset,
    title="hvPlot, xticks option",
)


# 4. hvPlot with ticks that follow zoom: a hook sets the Bokeh axis.
def busday_axis(plot: object, element: object) -> None:
    """Set the zoom ticker on the Bokeh figure HoloViews made."""
    plot.state.xaxis.update(**bbokeh.zoom_ticker(schedule, start, end))  # type: ignore[attr-defined]


h4 = frame.hvplot.line(
    x="x", y="price", hover_cols=["date"], height=280, responsive=True
).opts(hooks=[busday_axis], title="hvPlot, zoom_ticker in a hook")

path = sys.argv[1] if len(sys.argv) > 1 else "docs/assets/libraries/bokeh.html"
layout = column(
    p1,
    p2,
    hv.render(h3, backend="bokeh"),
    hv.render(h4, backend="bokeh"),
    sizing_mode="stretch_width",
)
save(layout, filename=path, resources=CDN, title="busdayaxis with Bokeh")
print(path)
