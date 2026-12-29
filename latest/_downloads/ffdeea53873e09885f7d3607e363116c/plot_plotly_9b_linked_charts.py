"""Linked charts with different data
=================================

Charts that share an x axis need one map. In data mode, make it from the
dates of all series (``np.union1d``): a gap is then left out only where every
series has one. Two assets, hourly from 09:00 to 17:00; asset A has a halt on
Wednesday afternoon, asset B has no data on Thursday.
"""

# %%
# busdayaxis: one map from the union of the dates
# -----------------------------------------------

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_plotly_9b_linked_charts.png"
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import busdayaxis
from busdayaxis import plotly as bplotly

rng = np.random.default_rng(9)
stamps = pd.date_range("2025-01-06", "2025-01-11", freq="h")
hours = stamps[(stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17)]
dates_a = hours[~((hours.day == 8) & (hours.hour >= 13))]
dates_b = hours[hours.day != 9]
price_a = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates_a)))
price_b = 50 * np.cumprod(1 + rng.normal(0, 0.004, len(dates_b)))

shared = busdayaxis.BusdayMap(data=np.union1d(dates_a, dates_b))
fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08)
fig.add_trace(go.Scatter(x=dates_a, y=price_a, name="A"), row=1, col=1)
fig.add_trace(go.Scatter(x=dates_b, y=price_b, name="B"), row=2, col=1)
fig.update_xaxes(rangebreaks=bplotly.rangebreaks(shared))
fig.update_xaxes(**bplotly.tickvals(shared), row=2, col=1)
# On a tick, plotly shows the tick label on hover: format the date here.
fig.update_traces(hovertemplate="%{x|%a %d %b %H:%M}<br>%{y:.2f}")
fig.update_layout(title="busdayaxis: BusdayMap(data=np.union1d(a, b))", height=420)
fig

# %%
# For comparison: a map from asset A alone
# ----------------------------------------
#
# Asset B loses its Wednesday afternoon, which A's map cuts out.

only_a = busdayaxis.BusdayMap(data=dates_a)
fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08)
fig.add_trace(go.Scatter(x=dates_a, y=price_a, name="A"), row=1, col=1)
fig.add_trace(go.Scatter(x=dates_b, y=price_b, name="B"), row=2, col=1)
fig.update_xaxes(rangebreaks=bplotly.rangebreaks(only_a))
fig.update_xaxes(**bplotly.tickvals(only_a), row=2, col=1)
fig.update_traces(hovertemplate="%{x|%a %d %b %H:%M}<br>%{y:.2f}")
fig.update_layout(title="busdayaxis: BusdayMap(data=a)", height=420)
fig
