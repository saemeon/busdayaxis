"""hvPlot.

The business-hours data of the second example, in hvPlot. On the date axis
the nights and the weekend are plateaus (shaded with ``hv.VSpan``). For
busdayaxis, plot a column of business time as x: the middle plot takes
fixed ticks from the ``xticks`` option, the bottom plot sets ticks that
follow zoom in a hook. ``hover_cols=["date"]`` shows the real date.
"""

import holoviews as hv
import hvplot.pandas  # noqa: F401  (registers DataFrame.hvplot)
import pandas as pd
from _compare import COLOUR, off_time, prices, save

import busdayaxis
from busdayaxis import bokeh as bbokeh

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
dates = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="15min")
frame = pd.DataFrame(
    {
        "x": busday_map.to_busday(dates),
        "date": dates,
        "price": prices(dates, busday_map, 2),
    }
)
start, end = dates[0], dates[-1]
style = {"height": 230, "responsive": True, "color": COLOUR, "line_width": 1.3}

plain = frame.hvplot.line(x="date", y="price", title="hvPlot date axis", **style)
shades = [
    hv.VSpan(a, b).opts(color="grey", alpha=0.15)
    for a, b in off_time(dates, busday_map)
]
plain = hv.Overlay([plain, *shades])

fixed = frame.hvplot.line(
    x="x", y="price", hover_cols=["date"], title="busdayaxis: xticks option", **style
).opts(
    xticks=bbokeh.xticks(busday_map, start, end),
    xlabel=busday_map.ticks(start, end).offset,
)


def busday_axis(plot: object, element: object) -> None:
    """Set ticks that follow zoom on the Bokeh axis HoloViews made."""
    plot.state.xaxis.update(**bbokeh.zoom_ticker(busday_map, start, end))  # type: ignore[attr-defined]


zoom = frame.hvplot.line(
    x="x",
    y="price",
    hover_cols=["date"],
    title="busdayaxis: zoom_ticker in a hook",
    **style,
).opts(hooks=[busday_axis])

figures = [hv.render(plot, backend="bokeh") for plot in (plain, fixed, zoom)]
print(save(figures, "plot_5_hvplot"))
