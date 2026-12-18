"""Nights take most of the width
=============================

Intraday prices with trading hours from 09:00 to 17:00. The busdayaxis chart
uses ``BusdayMap(bushours=(9, 17))``: the nights and the weekend are cut out,
and ticks and labels are in business time. For comparison, Altair's temporal
axis below gives most of the width to the nights and the weekend (shaded);
the trading hours are squeezed between flat plateaus.
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_altair_2_business_hours.png"

# %%
# busdayaxis: nights and weekend cut out
# --------------------------------------

import altair as alt
import numpy as np
import pandas as pd

import busdayaxis
from busdayaxis import altair as baltair

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
dates = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="15min")
# A random walk that moves only in business time.
rng = np.random.default_rng(2)
moves = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
y = 100 * np.cumprod(1 + np.where(moves, rng.normal(0, 0.002, len(dates)), 0))

df = pd.DataFrame({"date": dates, "pos": busday_map.to_busday(dates), "price": y})
tooltip = [
    alt.Tooltip("date:T", format="%a %d %b %H:%M"),
    alt.Tooltip("price:Q", format=".2f"),
]
chart = (
    alt.Chart(
        df, title="busdayaxis: BusdayMap(bushours=(9, 17))", width=720, height=170
    )
    .mark_line(color="#1f77b4", strokeWidth=1.3)
    .encode(
        x=baltair.x(busday_map, dates[0], dates[-1], field="pos"),
        y=alt.Y("price:Q", scale=alt.Scale(zero=False), title=None),
        tooltip=tooltip,
    )
    .interactive(bind_y=False)
)
chart

# %%
# For comparison: Altair's temporal axis
# --------------------------------------

line = (
    alt.Chart(df)
    .mark_line(color="#1f77b4", strokeWidth=1.3)
    .encode(
        x=alt.X("date:T", title=None),
        y=alt.Y("price:Q", scale=alt.Scale(zero=False), title=None),
        tooltip=tooltip,
    )
)
# Shade the time the busday axis leaves out: where the position stands still.
flat = np.diff(busday_map.to_busday(dates)) == 0
edges = np.flatnonzero(np.diff(np.r_[0, flat.astype(int), 0]))
shade = pd.DataFrame({"start": dates[edges[::2]], "end": dates[edges[1::2]]})
rects = (
    alt.Chart(shade)
    .mark_rect(color="grey", opacity=0.15)
    .encode(x="start:T", x2="end:T")
)
chart = alt.layer(rects, line, title="Altair temporal axis", width=720, height=170)
chart
