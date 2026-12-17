"""Equal width per data point, with pan and zoom.

Problem: people want every data point to take the same width, as on a
category axis, so the gaps vanish. Altair's temporal axis cannot leave out
time (top, gaps shaded), so the usual workaround is an ordinal axis of date
strings (middle). The gaps are gone, but every entry is a label, and pan and
zoom no longer work: scale bindings need a continuous scale. Bottom, the same
data: the fix, ``BusdayMap(data=dates, spacing="equal")`` on a quantitative
axis. Equal width, sparse date labels, and pan and zoom.
"""

import altair as alt
import numpy as np
import pandas as pd
from _compare import COLOUR, HEIGHT, WIDTH, busday, data_gaps, save, temporal

import busdayaxis

rng = np.random.default_rng(5)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="h")
keep = (stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17)
dates = stamps[keep & (stamps.day != 9)]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))

df = pd.DataFrame({"date": dates, "stamp": dates.strftime("%a %d %H:%M"), "price": y})
ordinal = (
    alt.Chart(
        df,
        title="Workaround: ordinal axis of date strings, no pan or zoom",
        width=WIDTH,
        height=HEIGHT,
    )
    .mark_line(color=COLOUR, strokeWidth=1.3, point=True)
    .encode(
        x=alt.X("stamp:O", sort=None, title=None),
        y=alt.Y("price:Q", scale=alt.Scale(zero=False), title=None),
        tooltip=[alt.Tooltip("date:T", format="%a %d %b %H:%M"), "price:Q"],
    )
)

equal = busdayaxis.BusdayMap(data=dates, spacing="equal")
print(
    save(
        [
            temporal(
                dates,
                y,
                "Problem: Altair temporal axis, lines across missing time (shaded)",
                data_gaps(dates),
                points=True,
            ),
            ordinal,
            busday(
                dates,
                y,
                "Fix: busdayaxis, BusdayMap(data=dates, spacing='equal'), pan and zoom",
                equal,
                "zoom",
                points=True,
            ),
        ],
        "plot_5_ordinal_workaround",
    )
)
