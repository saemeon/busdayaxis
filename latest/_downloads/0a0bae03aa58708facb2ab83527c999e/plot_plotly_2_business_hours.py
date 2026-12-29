"""Business hours
==============

busdayaxis cuts the nights and the weekend out of plotly's date axis and labels
it with its own ticks. 15-minute prices that move only from 09:00 to 17:00,
Monday to Friday.
"""

# %%
# busdayaxis: nights and the weekend cut out
# ------------------------------------------

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_plotly_2_business_hours.png"
import numpy as np
import pandas as pd
import plotly.graph_objects as go

import busdayaxis
from busdayaxis import plotly as bplotly

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
dates = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="15min")
# A random walk that moves only in business time.
rng = np.random.default_rng(2)
moves = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
y = 100 * np.cumprod(1 + np.where(moves, rng.normal(0, 0.002, len(dates)), 0))

# plotly hides points inside a break and opens the line there: connect it.
fig = go.Figure(go.Scatter(x=dates, y=y, mode="lines", connectgaps=True))
fig.update_xaxes(
    rangebreaks=bplotly.rangebreaks(busday_map, dates),
    **bplotly.tickvals(busday_map, dates),
)
# On a tick, plotly shows the tick label on hover: format the date here.
fig.update_traces(hovertemplate="%{x|%a %d %b %H:%M}<br>%{y:.2f}<extra></extra>")
fig.update_layout(title="busdayaxis: BusdayMap(bushours=(9, 17))", height=300)
fig

# %%
# For comparison: plotly's date axis
# ----------------------------------

fig = go.Figure(go.Scatter(x=dates, y=y, mode="lines"))
# Shade the time the busday axis leaves out: where the position stands still.
flat = np.diff(busday_map.to_busday(dates)) == 0
edges = np.flatnonzero(np.diff(np.r_[0, flat.astype(int), 0]))
for i0, i1 in zip(edges[::2], edges[1::2], strict=True):
    fig.add_vrect(
        x0=dates[i0], x1=dates[i1], fillcolor="grey", opacity=0.15, line_width=0
    )
fig.update_layout(title="plotly date axis", height=300)
fig
