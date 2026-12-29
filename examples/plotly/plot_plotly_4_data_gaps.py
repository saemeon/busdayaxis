"""Gaps in the data: a trading halt
================================

Data mode (``BusdayMap(data=dates)``) cuts out the nights, the weekend and the
halt, as far as the data shows them; each gap keeps one step. With
``spacing="equal"`` every data point gets the same width, on a numeric axis.
Hourly prices, 09:00 to 17:00 on weekdays; no data on Thursday 9 January (a
halt).
"""

# %%
# busdayaxis: data mode
# ---------------------

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_plotly_4_data_gaps.png"
import numpy as np
import pandas as pd
import plotly.graph_objects as go

import busdayaxis
from busdayaxis import plotly as bplotly

rng = np.random.default_rng(4)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="h")
dates = stamps[
    (stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17) & (stamps.day != 9)
]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))

from_data = busdayaxis.BusdayMap(data=dates)
fig = go.Figure(go.Scatter(x=dates, y=y, mode="lines+markers"))
fig.update_xaxes(
    rangebreaks=bplotly.rangebreaks(from_data), **bplotly.tickvals(from_data)
)
# On a tick, plotly shows the tick label on hover: format the date here.
fig.update_traces(hovertemplate="%{x|%a %d %b %H:%M}<br>%{y:.2f}<extra></extra>")
fig.update_layout(title="busdayaxis: BusdayMap(data=dates)", height=300)
fig

# %%
# busdayaxis: equal spacing, on a numeric axis
# --------------------------------------------
#
# The positions are numbers, so the hover text shows the dates kept in
# ``text``.

equal = busdayaxis.BusdayMap(data=dates, spacing="equal")
fig = go.Figure(
    go.Scatter(
        x=equal.to_busday(dates),
        y=y,
        mode="lines+markers",
        text=dates.strftime("%a %d %b %H:%M"),
        hovertemplate="%{text}<br>%{y:.2f}<extra></extra>",
    )
)
fig.update_xaxes(**bplotly.tickvals(equal, numeric=True))
fig.update_layout(
    title="busdayaxis: BusdayMap(data=dates, spacing='equal')", height=300
)
fig

# %%
# For comparison: plotly's date axis
# ----------------------------------

fig = go.Figure(go.Scatter(x=dates, y=y, mode="lines+markers"))
fig.update_layout(title="plotly date axis", height=300)
fig
