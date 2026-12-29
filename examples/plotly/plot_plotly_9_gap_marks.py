"""Mark where time is left out
===========================

A busday axis joins Friday's close to Monday's open; a reader may not see that
time is left out there. ``busday_map.gaps(start, end)`` gives the date of each
join: each session close and, in data mode, the middle of each data gap. A
dotted line marks each join: on a date axis with ``rangebreaks`` at the date,
on a numeric axis at the position, ``busday_map.to_busday(gaps)``.

.. code-block:: python

    gaps = busday_map.gaps(start, end)
    for x in busday_map.to_busday(gaps):
        fig.add_vline(x=x, line={"dash": "dot", "width": 1, "color": "grey"})

"""

# %%
# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_plotly_9_gap_marks.png"
import numpy as np
import pandas as pd
import plotly.graph_objects as go

import busdayaxis
from busdayaxis import plotly as bplotly

busday_map = busdayaxis.BusdayMap(bushours=(9, 17), holidays=["2025-01-20"])
stamps = pd.date_range("2025-01-15 09:00", "2025-01-22 16:30", freq="30min")
dates = stamps[
    busday_map.to_busday(stamps + pd.Timedelta(minutes=1))
    > busday_map.to_busday(stamps)
]
prices = 100 + np.random.default_rng(8).normal(0, 0.15, len(dates)).cumsum()
start, end = dates[0], dates[-1]
gaps = busday_map.gaps(start, end)
dotted = {"dash": "dot", "width": 1, "color": "grey"}
layout = {"height": 300, "margin": {"t": 50, "b": 30, "r": 20}, "showlegend": False}

fig = go.Figure(go.Scatter(x=dates, y=prices, mode="lines"))
fig.update_xaxes(
    rangebreaks=bplotly.rangebreaks(busday_map, start, end),
    **bplotly.tickvals(busday_map, start, end),
)
# On a tick, plotly shows the tick label on hover: format the date here.
fig.update_traces(hovertemplate="%{x|%a %d %b %H:%M}<br>%{y:.2f}<extra></extra>")
for gap in gaps:
    fig.add_vline(x=pd.Timestamp(gap), line=dotted)
fig.update_layout(title="Date axis: a line at each close (weekend, holiday)", **layout)
fig

# %%
fig = go.Figure(
    go.Scatter(
        x=busday_map.to_busday(dates),
        y=prices,
        mode="lines",
        customdata=dates.strftime("%a %d %b %H:%M"),
        hovertemplate="%{customdata}<br>%{y:.2f}<extra></extra>",
    )
)
fig.update_xaxes(**bplotly.tickvals(busday_map, start, end, numeric=True))
for x in busday_map.to_busday(gaps):
    fig.add_vline(x=x, line=dotted)
fig.update_layout(
    title="Numeric axis: lines at the positions, dates on hover", **layout
)
fig
