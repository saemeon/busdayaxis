"""hvPlot: skip the missing data

The problem: hvPlot draws gaps in the data (nights, a weekend, a trading
halt) as long lines, and has no option to skip them (people ask for a
``skip_missing_data=True``). Top: the data of the data-gaps example in
hvPlot, gaps shaded with ``hv.VSpan``. For busdayaxis, plot a column of
business time from ``BusdayMap(data=dates, spacing="equal")`` as x: every
data point gets the same width. The middle plot takes fixed ticks from the
``xticks`` option; the bottom plot sets ticks that follow zoom in a hook.
``hover_cols=["date"]`` shows the real date.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_bokeh_5_hvplot.png"

import holoviews as hv
import hvplot.pandas  # noqa: F401  (registers DataFrame.hvplot)
import pandas as pd
from _compare_bokeh import COLOUR, data_gaps, halt_data, page

import busdayaxis
from busdayaxis import bokeh as bbokeh

dates, y = halt_data(seed=4)
busday_map = busdayaxis.BusdayMap(data=dates, spacing="equal")
frame = pd.DataFrame({"x": busday_map.to_busday(dates), "date": dates, "price": y})
start, end = dates[0], dates[-1]
style = {"height": 230, "responsive": True, "color": COLOUR, "line_width": 1.3}

plain = frame.hvplot.line(x="date", y="price", title="hvPlot date axis", **style)
shades = [hv.VSpan(a, b).opts(color="grey", alpha=0.15) for a, b in data_gaps(dates)]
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
page(figures)
