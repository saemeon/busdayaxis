"""The ordinal workaround, compared with busdayaxis.

The usual way to leave out time in Altair is an ordinal axis of date strings
(altair issue 1904). The gaps are gone, but every entry is a label, and pan
and zoom do not work: scale bindings need a continuous scale. busdayaxis
gives the same shape on a quantitative axis (hourly data, business hours
09:00-17:00: equal steps), with sparse labels, and pan and zoom.
"""

import altair as alt
import pandas as pd
from _compare import COLOUR, HEIGHT, WIDTH, busday, prices, save

import busdayaxis

stamps = pd.date_range("2025-01-06 09:00", "2025-01-17 16:00", freq="h")
dates = stamps[(stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17)]
busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
y = prices(dates, busday_map, seed=5)

df = pd.DataFrame({"date": dates, "stamp": dates.strftime("%a %d %H:%M"), "price": y})
ordinal = (
    alt.Chart(
        df,
        title="Workaround: ordinal axis of date strings (no pan or zoom)",
        width=WIDTH,
        height=HEIGHT,
    )
    .mark_line(color=COLOUR, strokeWidth=1.3)
    .encode(
        x=alt.X("stamp:O", sort=None, title=None),
        y=alt.Y("price:Q", scale=alt.Scale(zero=False), title=None),
        tooltip=[alt.Tooltip("date:T", format="%a %d %b %H:%M"), "price:Q"],
    )
)

print(
    save(
        [
            ordinal,
            busday(
                dates, y, "busdayaxis: BusdayMap(bushours=(9, 17))", busday_map, "zoom"
            ),
        ],
        "plot_5_ordinal_workaround",
    )
)
