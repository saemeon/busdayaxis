"""A busday axis in Altair, from the same `busdayaxis.BusdayMap` as Matplotlib.

Vega-Lite has no time axis that leaves out time. The x values are the
positions ``BusdayMap.to_busday(dates)`` on a quantitative axis, labelled by
busdayaxis's ticks; the dates stay in the data for the tooltips. Writes three
charts to one HTML file (default ``docs/assets/libraries/altair.html``, shown
on the docs page ``docs/libraries/altair.md``; pass another path as the first
argument):

1. The usual workaround: an ordinal axis of date strings. The gaps are gone,
   but every entry gets the same width, every entry is a label, and there is
   no pan or zoom.
2. busdayaxis: bushours 9-12 and 13-17, weekends left out. Drag to pan,
   scroll to zoom: the ticks stay where they are (no new ticks on zoom).
3. busdayaxis in data mode with ``spacing="equal"``: one entry after the
   other, as on the ordinal axis, but with pan and zoom.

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
y = alt.Y("price:Q", scale=alt.Scale(zero=False))

# 1. The workaround: an ordinal axis. Scale bindings need a continuous scale,
# so .interactive() would do nothing here.
ordinal = (
    alt.Chart(
        df.assign(stamp=dates.strftime("%a %d %H:%M")),
        title="Workaround: ordinal axis of date strings (no pan or zoom)",
        width=800,
        height=220,
    )
    .mark_line(point=True)
    .encode(
        x=alt.X("stamp:O", sort=None, title=None, axis=alt.Axis(labelOverlap=True)),
        y=y,
        tooltip=tooltip,
    )
)


def busday_chart(bmap: busdayaxis.BusdayMap, title: str, name: str) -> alt.Chart:
    """Return the price line on a busday axis of *bmap*, with pan and zoom."""
    data = df.assign(pos=bmap.to_busday(df["date"]))
    line = (
        alt.Chart(data, title=title, width=800, height=220)
        .mark_line(point=True)
        .encode(
            x=baltair.x(bmap, "pos", dates[0], dates[-1]),
            y=y,
            tooltip=tooltip,
        )
        # One name per chart, else Altair merges the zoom of all charts.
        .interactive(name=name, bind_y=False)
    )
    return line


# 2. and 3. busdayaxis: a schedule, and data mode with equal spacing.
schedule = busdayaxis.BusdayMap(bushours=[(9, 12), (13, 17)])
equal = busdayaxis.BusdayMap(data=dates, spacing="equal")
charts = alt.vconcat(
    ordinal,
    busday_chart(
        schedule,
        "busdayaxis: bushours=[(9, 12), (13, 17)], weekends left out",
        "zoom_schedule",
    ),
    busday_chart(equal, "busdayaxis: data=dates, spacing='equal'", "zoom_equal"),
).resolve_scale(x="independent")

path = sys.argv[1] if len(sys.argv) > 1 else "docs/assets/libraries/altair.html"
charts.save(path)
print(path)
