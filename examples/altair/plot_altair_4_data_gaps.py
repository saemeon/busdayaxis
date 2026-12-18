"""Gaps in the data drawn as long lines
====================================

Hourly prices with no data at night, at the weekend and on Thursday
9 January (a trading halt). The busdayaxis chart uses data mode,
``BusdayMap(data=dates)``, which cuts out what the data leaves out; each gap
keeps one step. For comparison, Altair's temporal axis below draws long
straight lines across the missing time (shaded).
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_altair_4_data_gaps.png"

# %%
# busdayaxis: data mode
# ---------------------

import altair as alt
import numpy as np
import pandas as pd

import busdayaxis
from busdayaxis import altair as baltair

rng = np.random.default_rng(4)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="h")
keep = (stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17)
dates = stamps[keep & (stamps.day != 9)]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))

from_data = busdayaxis.BusdayMap(data=dates)
df = pd.DataFrame({"date": dates, "pos": from_data.to_busday(dates), "price": y})
tooltip = [
    alt.Tooltip("date:T", format="%a %d %b %H:%M"),
    alt.Tooltip("price:Q", format=".2f"),
]
chart = (
    alt.Chart(df, title="busdayaxis: BusdayMap(data=dates)", width=720, height=170)
    .mark_line(color="#1f77b4", strokeWidth=1.3, point=True)
    .encode(
        x=baltair.x(from_data, dates[0], dates[-1], field="pos"),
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
    .mark_line(color="#1f77b4", strokeWidth=1.3, point=True)
    .encode(
        x=alt.X("date:T", title=None),
        y=alt.Y("price:Q", scale=alt.Scale(zero=False), title=None),
        tooltip=tooltip,
    )
)
# Shade the missing time: steps longer than 1.5 typical steps.
steps = np.diff(dates.asi8)
long = np.flatnonzero(steps > 1.5 * np.median(steps))
shade = pd.DataFrame({"start": dates[long], "end": dates[long + 1]})
rects = (
    alt.Chart(shade)
    .mark_rect(color="grey", opacity=0.15)
    .encode(x="start:T", x2="end:T")
)
chart = alt.layer(rects, line, title="Altair temporal axis", width=720, height=170)
chart
