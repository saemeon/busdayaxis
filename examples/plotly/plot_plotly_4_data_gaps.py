"""Gaps in the data: a trading halt

Hourly prices from 09:00 to 17:00 on weekdays, but no data on Thursday
9 January (a halt). plotly draws a straight line across the missing time.
Data mode (`BusdayMap(data=dates)`) cuts out the nights, the weekend and the
halt, as far as the data shows them; each gap keeps one step. With
``spacing="equal"`` every data point gets the same width, on a numeric axis.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_plotly_4_data_gaps.png"

import numpy as np
import pandas as pd
from _compare_plotly import compare, line

import busdayaxis
from busdayaxis import plotly as bplotly

rng = np.random.default_rng(4)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="h")
dates = stamps[
    (stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17) & (stamps.day != 9)
]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))
start, end = dates[0], dates[-1]
hover = {
    "text": dates.strftime("%a %d %b %H:%M"),
    "hovertemplate": "%{text}<br>%{y:.2f}<extra></extra>",
}

fig = compare(
    [
        "plotly date axis",
        "busdayaxis: BusdayMap(data=dates)",
        "busdayaxis: BusdayMap(data=dates, spacing='equal'), numeric axis",
    ]
)
fig.add_trace(line(dates, y, mode="lines+markers"), row=1, col=1)

from_data = busdayaxis.BusdayMap(data=dates)
fig.add_trace(line(dates, y, mode="lines+markers"), row=2, col=1)
fig.update_xaxes(
    rangebreaks=bplotly.rangebreaks(from_data),
    **bplotly.tickvals(from_data, start, end),
    row=2,
    col=1,
)

equal = busdayaxis.BusdayMap(data=dates, spacing="equal")
fig.add_trace(
    line(equal.to_busday(dates), y, mode="lines+markers", **hover), row=3, col=1
)
fig.update_xaxes(**bplotly.tickvals(equal, start, end, numeric=True), row=3, col=1)
fig
