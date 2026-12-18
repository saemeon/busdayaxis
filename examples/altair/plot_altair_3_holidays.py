"""Holidays next to the weekends
=============================

Hourly prices around Christmas and New Year 2024/25. The NYSE was closed on
25 December, 1 January and 9 January (a national day of mourning). The
busdayaxis chart uses ``BusdayMap(weekmask=..., holidays=...)`` with the
exchange's trading week and the holidays that
``busdayaxis.holidays_from_exchange`` reads from its calendar: the weekends
and the holidays are cut out. For comparison, Altair's temporal axis
below shows the holidays as plateaus next to the weekends (closed time
shaded).

This example needs ``pandas_market_calendars`` (``exchange_calendars`` works
too).
"""

# %%
# busdayaxis: weekends and holidays cut out
# -----------------------------------------

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_altair_3_holidays.png"
import altair as alt
import numpy as np
import pandas as pd
import pandas_market_calendars as mcal

import busdayaxis
from busdayaxis import altair as baltair

start, end = "2024-12-16", "2025-01-17"
cal = mcal.get_calendar("NYSE")
holidays = busdayaxis.holidays_from_exchange(cal, start, end)
busday_map = busdayaxis.BusdayMap(weekmask=cal.weekmask, holidays=holidays)
dates = pd.date_range(start, end, freq="h")
# A random walk that moves only in business time.
rng = np.random.default_rng(3)
moves = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
y = 100 * np.cumprod(1 + np.where(moves, rng.normal(0, 0.002, len(dates)), 0))

df = pd.DataFrame({"date": dates, "pos": busday_map.to_busday(dates), "price": y})
tooltip = [
    alt.Tooltip("date:T", format="%a %d %b %H:%M"),
    alt.Tooltip("price:Q", format=".2f"),
]
chart = (
    alt.Chart(
        df,
        title="busdayaxis: BusdayMap(holidays=NYSE holidays)",
        width=720,
        height=170,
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
