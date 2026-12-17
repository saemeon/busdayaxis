"""A busday axis in plotly, from the same `busdayaxis.BusdayMap` as Matplotlib.

Writes four figures to one HTML file (default
``docs/assets/libraries/plotly.html``, shown on the docs page
``docs/libraries/plotly.md``; pass another path as the first argument):

1. Date axis with ``rangebreaks``: nights and weekends cut out (plotly's own
   way), plotly's own ticks.
2. The same, labelled with the busdayaxis ticks (``tickvals``).
3. Numeric axis in data mode with ``spacing="equal"``: one entry after the
   other, which ``rangebreaks`` cannot do.
4. The numeric route with ``scattergl`` (``rangebreaks`` do not support it).

Not part of the Matplotlib gallery: it needs plotly.
"""

import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go

import busdayaxis
from busdayaxis import plotly as bplotly

rng = np.random.default_rng(0)

# 30-minute prices in the morning, hourly in the afternoon, a half day on
# Wednesday and an outage on Thursday (as in the Matplotlib data-mode example).
stamps = []
for day in pd.date_range("2025-01-06", "2025-01-13", freq="D"):
    if day.weekday() >= 5 or day.day == 9:
        continue
    stamps.extend(pd.date_range(day + pd.Timedelta(hours=9), periods=6, freq="30min"))
    if day.day != 8:
        stamps.extend(pd.date_range(day + pd.Timedelta(hours=13), periods=4, freq="h"))
dates = pd.DatetimeIndex(stamps)
prices = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))
hover = dates.strftime("%a %d %b %H:%M")


def scatter(x: object, *, gl: bool = False) -> go.Scatter | go.Scattergl:
    """Return the price line at positions or dates *x*."""
    trace = go.Scattergl if gl else go.Scatter
    return trace(
        x=x,
        y=prices,
        mode="lines+markers",
        text=hover,
        hovertemplate="%{text}<br>%{y:.2f}<extra></extra>",
    )


figures = []

# 1. rangebreaks: bushours 9-17 and weekends, as disjoint explicit breaks.
schedule = busdayaxis.BusdayMap(bushours=[(9, 12), (13, 17)])
fig = go.Figure(scatter(dates))
fig.update_xaxes(rangebreaks=bplotly.rangebreaks(schedule, dates[0], dates[-1]))
fig.update_layout(title="rangebreaks: bushours=[(9, 12), (13, 17)], plotly's ticks")
figures.append(fig)

# 2. The same, with the busdayaxis ticks.
fig = go.Figure(scatter(dates))
fig.update_xaxes(
    rangebreaks=bplotly.rangebreaks(schedule, dates[0], dates[-1]),
    **bplotly.tickvals(schedule, dates[0], dates[-1]),
)
fig.update_layout(title="rangebreaks with busdayaxis ticks (tickvals)")
figures.append(fig)

# 3. Numeric axis, data mode, equal spacing.
equal = busdayaxis.BusdayMap(data=dates, spacing="equal")
fig = go.Figure(scatter(equal.to_busday(dates)))
fig.update_xaxes(**bplotly.tickvals(equal, dates[0], dates[-1], numeric=True))
fig.update_layout(title="numeric axis: data=dates, spacing='equal'")
figures.append(fig)

# 4. scattergl on the numeric route, proportional to time.
timed = busdayaxis.BusdayMap(data=dates)
fig = go.Figure(scatter(timed.to_busday(dates), gl=True))
fig.update_xaxes(**bplotly.tickvals(timed, dates[0], dates[-1], numeric=True))
fig.update_layout(title="numeric axis with scattergl: data=dates, spacing='time'")
figures.append(fig)

path = sys.argv[1] if len(sys.argv) > 1 else "docs/assets/libraries/plotly.html"
with open(path, "w", encoding="utf-8") as f:
    f.write("<html><head><meta charset='utf-8'></head><body>")
    for i, fig in enumerate(figures):
        fig.update_layout(height=330, margin={"t": 50, "b": 60})
        f.write(
            fig.to_html(full_html=False, include_plotlyjs="cdn" if i == 0 else False)
        )
    f.write("</body></html>")
print(path)
