"""Tick labels on an axis with the weekends and holidays cut out

With rangebreaks, plotly still places its ticks in calendar time. Ticks on a
cut-out day (a weekend or holiday) move to the edge of the break, where they
crowd their neighbours and name dates that are not on the axis.
`tickvals` puts the ticks on business days only, evenly spaced.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_plotly_6_tick_labels.png"

import pandas as pd
from _compare_plotly import compare, line, prices

import busdayaxis
from busdayaxis import plotly as bplotly

holidays = ["2025-01-01", "2025-01-20", "2025-02-17", "2025-04-18"]
busday_map = busdayaxis.BusdayMap(holidays=holidays)
dates = pd.bdate_range("2024-12-23", "2025-04-30")
dates = dates[~dates.isin(pd.to_datetime(holidays))]
y = prices(dates, busday_map, seed=6)
breaks = bplotly.rangebreaks(busday_map, dates[0], dates[-1])

fig = compare(
    ["rangebreaks, plotly's ticks", "rangebreaks with busdayaxis ticks (tickvals)"]
)
fig.add_trace(line(dates, y, mode="lines+markers", marker_size=3), row=1, col=1)
fig.update_xaxes(
    rangebreaks=breaks, dtick=7 * 86_400_000, tickformat="%a %d %b", row=1, col=1
)

fig.add_trace(line(dates, y, mode="lines+markers", marker_size=3), row=2, col=1)
fig.update_xaxes(
    rangebreaks=breaks,
    **bplotly.tickvals(busday_map, dates[0], dates[-1], freq="W", fmt="%a %d %b"),
    row=2,
    col=1,
)
fig
