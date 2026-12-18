"""Equal width per data point, with pan and zoom
=============================================

People want every data point to take the same width, as on a category axis,
so the gaps vanish. The busdayaxis chart uses
``BusdayMap(data=dates, spacing="equal")`` on a quantitative axis: equal
width, sparse date labels, and pan and zoom. For comparison, Altair's
temporal axis cannot leave out time (gaps shaded). The usual workaround is an
ordinal axis of date strings: the gaps are gone, but every entry is a label,
and pan and zoom no longer work, because scale bindings need a continuous
scale.
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_altair_5_ordinal_workaround.png"

# %%
# busdayaxis: equal spacing, with pan and zoom
# --------------------------------------------

import altair as alt
import numpy as np
import pandas as pd

import busdayaxis
from busdayaxis import altair as baltair

rng = np.random.default_rng(5)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="h")
keep = (stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17)
dates = stamps[keep & (stamps.day != 9)]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))

equal = busdayaxis.BusdayMap(data=dates, spacing="equal")
df = pd.DataFrame(
    {
        "date": dates,
        "pos": equal.to_busday(dates),
        "stamp": dates.strftime("%a %d %H:%M"),
        "price": y,
    }
)
tooltip = [
    alt.Tooltip("date:T", format="%a %d %b %H:%M"),
    alt.Tooltip("price:Q", format=".2f"),
]
chart = (
    alt.Chart(
        df,
        title="busdayaxis: BusdayMap(data=dates, spacing='equal'), pan and zoom",
        width=720,
        height=170,
    )
    .mark_line(color="#1f77b4", strokeWidth=1.3, point=True)
    .encode(
        x=baltair.x(equal, dates[0], dates[-1], field="pos"),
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

# %%
# For comparison: an ordinal axis of date strings
# -----------------------------------------------

chart = (
    alt.Chart(
        df,
        title="Workaround: ordinal axis of date strings, no pan or zoom",
        width=720,
        height=170,
    )
    .mark_line(color="#1f77b4", strokeWidth=1.3, point=True)
    .encode(
        x=alt.X("stamp:O", sort=None, title=None),
        y=alt.Y("price:Q", scale=alt.Scale(zero=False), title=None),
        tooltip=[alt.Tooltip("date:T", format="%a %d %b %H:%M"), "price:Q"],
    )
)
chart
