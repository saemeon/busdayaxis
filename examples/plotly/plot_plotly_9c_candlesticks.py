"""Candlesticks in business hours
==============================

``go.Candlestick`` takes the same rangebreaks as a line: hourly candles
without nights, lunch breaks, the weekend or a holiday. Hourly prices, 09:00
to 12:00 and 13:00 to 17:00; Thursday 9 January is a holiday.
"""

# %%
# busdayaxis: rangebreaks and tickvals
# ------------------------------------

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_plotly_9c_candlesticks.png"
import numpy as np
import pandas as pd
import plotly.graph_objects as go

import busdayaxis
from busdayaxis import plotly as bplotly

bmap = busdayaxis.BusdayMap(bushours=[(9, 12), (13, 17)], holidays=["2025-01-09"])
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="h")
dates = stamps[
    (stamps.weekday < 5)
    & stamps.hour.isin([9, 10, 11, 13, 14, 15, 16])
    & (stamps.day != 9)
]
rng = np.random.default_rng(3)
close = 100 * np.cumprod(1 + rng.normal(0, 0.004, len(dates)))
open_ = np.r_[100, close[:-1]]
high = np.maximum(open_, close) + rng.uniform(0.05, 0.3, len(dates))
low = np.minimum(open_, close) - rng.uniform(0.05, 0.3, len(dates))

# plotly centres a candle on its x: stamp each at the middle of its hour.
x = dates + pd.Timedelta(minutes=30)
fig = go.Figure(go.Candlestick(x=x, open=open_, high=high, low=low, close=close))
fig.update_xaxes(
    rangebreaks=bplotly.rangebreaks(bmap, x),
    rangeslider_visible=False,
    **bplotly.tickvals(bmap, x),
)
fig.update_layout(
    title="busdayaxis: lunch, nights, weekend and holiday cut out", height=350
)
fig

# %%
# For comparison: plotly's date axis
# ----------------------------------

fig = go.Figure(go.Candlestick(x=x, open=open_, high=high, low=low, close=close))
fig.update_xaxes(rangeslider_visible=False)
fig.update_layout(title="plotly date axis", height=350)
fig
