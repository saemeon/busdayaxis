"""A busday axis in Altair, from the same `busdayaxis.BusdayMap` as Matplotlib.

Vega-Lite has no time axis that leaves out time. The x values are the
positions ``BusdayMap.to_busday(dates)`` on a quantitative axis, labelled by
busdayaxis's ticks; the dates stay in the data for the tooltips. Writes two
charts to one HTML file (default ``busday_altair.html``; pass a path as the
first argument):

1. bushours 9-12 and 13-17, weekends left out. Drag to pan, scroll to zoom:
   the ticks stay where they are (no new ticks appear on zoom).
2. Data mode with ``spacing="equal"``: one entry after the other.

Not part of the Matplotlib gallery: it needs altair.
"""

import sys

import altair as alt
import numpy as np
import pandas as pd

import busdayaxis
from busdayaxis import altair as baltair

rng = np.random.default_rng(0)

# 30-minute prices in the morning, hourly in the afternoon, a half day on
# Wednesday and an outage on Thursday (as in the plotly example).
stamps = []
for day in pd.date_range("2025-01-06", "2025-01-13", freq="D"):
    if day.weekday() >= 5 or day.day == 9:
        continue
    stamps.extend(pd.date_range(day + pd.Timedelta(hours=9), periods=6, freq="30min"))
    if day.day != 8:
        stamps.extend(pd.date_range(day + pd.Timedelta(hours=13), periods=4, freq="h"))
dates = pd.DatetimeIndex(stamps)
df = pd.DataFrame(
    {
        "date": dates,
        "price": 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates))),
    }
)
tooltip = [
    alt.Tooltip("date:T", format="%a %d %b %H:%M"),
    alt.Tooltip("price:Q", format=".2f"),
]


def chart(bmap: busdayaxis.BusdayMap, title: str, name: str) -> alt.Chart:
    """Return the price line on a busday axis of *bmap*."""
    data = df.assign(pos=bmap.to_busday(df["date"]))
    line = (
        alt.Chart(data, title=title, width=800, height=220)
        .mark_line(point=True)
        .encode(
            x=baltair.x(bmap, "pos", dates[0], dates[-1]),
            y=alt.Y("price:Q", scale=alt.Scale(zero=False)),
            tooltip=tooltip,
        )
        .interactive(name=name, bind_y=False)
    )
    return line


schedule = busdayaxis.BusdayMap(bushours=[(9, 12), (13, 17)])
equal = busdayaxis.BusdayMap(data=dates, spacing="equal")
charts = alt.vconcat(
    chart(schedule, "bushours=[(9, 12), (13, 17)], weekends left out", "zoom_schedule"),
    chart(equal, "data=dates, spacing='equal'", "zoom_equal"),
).resolve_scale(x="independent")

path = sys.argv[1] if len(sys.argv) > 1 else "busday_altair.html"
charts.save(path)
print(path)
