"""hvPlot: skip the missing data
=============================

hvPlot draws gaps in the data (nights, a weekend, a trading halt) as long
lines, and has no option to skip them (people ask for a
``skip_missing_data=True``). With busdayaxis, plot a column of business time
from ``BusdayMap(data=dates, spacing="equal")`` as x: every data point gets
the same width. The first plot takes fixed ticks from the ``xticks`` option;
the second sets ticks that follow zoom in a hook. ``hover_cols=["date"]``
shows the real date. For comparison, hvPlot's date axis at the end, gaps
shaded with ``hv.VSpan``.
"""

# %%
# busdayaxis: fixed ticks from the xticks option
# ----------------------------------------------

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_bokeh_5_hvplot.png"
import holoviews as hv
import hvplot.pandas  # noqa: F401  (registers DataFrame.hvplot)
import numpy as np
import pandas as pd

import busdayaxis
from busdayaxis import bokeh as bbokeh

# Prices every 30 minutes in the morning and every hour in the afternoon, with
# no data on Thursday 9 January (a halt).
rng = np.random.default_rng(4)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="30min")
morning = (stamps.hour >= 9) & (stamps.hour < 13)
afternoon = (stamps.hour >= 13) & (stamps.hour < 17) & (stamps.minute == 0)
dates = stamps[(stamps.weekday < 5) & (stamps.day != 9) & (morning | afternoon)]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))

busday_map = busdayaxis.BusdayMap(data=dates, spacing="equal")
frame = pd.DataFrame({"x": busday_map.to_busday(dates), "date": dates, "price": y})
start, end = dates[0], dates[-1]
style = {"height": 230, "responsive": True, "color": "#1f77b4", "line_width": 1.3}

fixed = frame.hvplot.line(
    x="x", y="price", hover_cols=["date"], title="busdayaxis: xticks option", **style
).opts(
    xticks=bbokeh.xticks(busday_map, start, end),
    xlabel=busday_map.ticks(start, end).offset,
)
hv.render(fixed, backend="bokeh")

# %%
# busdayaxis: ticks that follow zoom, set in a hook
# -------------------------------------------------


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
hv.render(zoom, backend="bokeh")

# %%
# For comparison: hvPlot's date axis
# ----------------------------------

plain = frame.hvplot.line(x="date", y="price", title="hvPlot date axis", **style)
# Shade the gaps: steps longer than 1.5 typical steps (the upper quartile of
# the steps), as data mode finds them.
steps = np.diff(dates.asi8)
typical = np.quantile(steps, 0.75, method="lower")
shades = [
    hv.VSpan(dates[i], dates[i + 1]).opts(color="grey", alpha=0.15)
    for i in np.flatnonzero(steps > 1.5 * typical)
]
hv.render(hv.Overlay([plain, *shades]), backend="bokeh")
