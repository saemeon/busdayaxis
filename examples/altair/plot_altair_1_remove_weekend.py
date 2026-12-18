"""Weekends as flat plateaus
=========================

Hourly prices that do not move on Saturday and Sunday. The busdayaxis chart
plots ``BusdayMap().to_busday(dates)`` on a quantitative axis, labelled by
``busdayaxis.altair.x``: the weekends are cut out. Drag to pan, scroll to
zoom. For comparison, Altair's temporal axis below shows each weekend as a
flat plateau (shaded) that takes two days of width.
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_altair_1_remove_weekend.png"

# %%
# busdayaxis: weekends cut out
# ----------------------------

import altair as alt
import numpy as np
import pandas as pd

import busdayaxis
from busdayaxis import altair as baltair

busday_map = busdayaxis.BusdayMap()  # Mon-Fri, all day
dates = pd.date_range("2025-01-02", periods=13 * 24, freq="h")
# A random walk that moves only in business time.
rng = np.random.default_rng(1)
moves = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
y = 100 * np.cumprod(1 + np.where(moves, rng.normal(0, 0.002, len(dates)), 0))

df = pd.DataFrame({"date": dates, "pos": busday_map.to_busday(dates), "price": y})
tooltip = [
    alt.Tooltip("date:T", format="%a %d %b %H:%M"),
    alt.Tooltip("price:Q", format=".2f"),
]
chart = (
    alt.Chart(df, title="busdayaxis: BusdayMap()", width=720, height=170)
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
