"""Tick labels on an axis with the weekends and holidays cut out
=============================================================

``tickvals`` puts the ticks on business days only, evenly spaced. With
rangebreaks alone, plotly places its ticks in calendar time: a tick on a
cut-out day (a weekend or holiday) moves to the edge of the break, crowds its
neighbours and names a date that is not on the axis.
"""

# %%
# busdayaxis: rangebreaks and tickvals
# ------------------------------------

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_plotly_6_tick_labels.png"
import numpy as np
import pandas as pd
import plotly.graph_objects as go

import busdayaxis
from busdayaxis import plotly as bplotly

holidays = ["2025-01-01", "2025-01-20", "2025-02-17", "2025-04-18"]
busday_map = busdayaxis.BusdayMap(holidays=holidays)
dates = pd.bdate_range("2024-12-23", "2025-04-30")
dates = dates[~dates.isin(pd.to_datetime(holidays))]
rng = np.random.default_rng(6)
y = 100 * np.cumprod(1 + rng.normal(0, 0.01, len(dates)))
breaks = bplotly.rangebreaks(busday_map, dates)

fig = go.Figure(go.Scatter(x=dates, y=y, mode="lines+markers", marker_size=3))
fig.update_xaxes(
    rangebreaks=breaks,
    **bplotly.tickvals(busday_map, dates, freq="W", fmt="%a %d %b"),
)
# On a tick, plotly shows the tick label on hover: format the date here.
fig.update_traces(hovertemplate="%{x|%a %d %b %Y}<br>%{y:.2f}<extra></extra>")
fig.update_layout(title="rangebreaks with busdayaxis ticks (tickvals)", height=300)
fig

# %%
# For comparison: rangebreaks with plotly's ticks
# -----------------------------------------------

fig = go.Figure(go.Scatter(x=dates, y=y, mode="lines+markers", marker_size=3))
fig.update_xaxes(rangebreaks=breaks, dtick=7 * 86_400_000, tickformat="%a %d %b")
fig.update_layout(title="rangebreaks, plotly's ticks", height=300)
fig
