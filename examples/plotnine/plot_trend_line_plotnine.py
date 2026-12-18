"""Trend line in business time
===========================

The problem: a price that rises during trading hours and stands still at
night and over the weekend. ``geom_smooth(method="lm")`` on a date axis fits
a straight line in calendar time. The nights and the weekend weigh as much as
the trading hours, so the line runs above the data in some sessions and
below it in others (second chart).

The fix: ``scale_x_busday``. plotnine transforms x before the statistics, so
the line is fitted in business time and follows the data (first chart). Its slope
is per business hour.

.. code-block:: python

    ggplot(df, aes("time", "price")) + geom_point() + geom_smooth(method="lm")
    + scale_x_busday(busdayaxis.BusdayMap(bushours=(9, 17)))

"""

# %%
import numpy as np
import pandas as pd
from plotnine import (
    aes,
    geom_point,
    geom_smooth,
    ggplot,
    labs,
    scale_x_datetime,
    theme,
    theme_bw,
)

import busdayaxis
from busdayaxis.plotnine import scale_x_busday

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
stamps = pd.date_range("2025-01-08 09:00", "2025-01-15 16:30", freq="30min")
time = stamps[(stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17)]
rng = np.random.default_rng(7)
# 0.05 per business hour, plus noise. One business day is 8 hours, which
# is 1/3 of an axis unit: hours = position * 24.
hours = (busday_map.to_busday(time) - busday_map.to_busday(time[:1])) * 24
df = pd.DataFrame(
    {"time": time, "price": 100 + 0.05 * hours + rng.normal(0, 0.3, len(time))}
)


def chart(title: str) -> ggplot:
    """Return the points and their straight-line fit."""
    return (
        ggplot(df, aes("time", "price"))
        + geom_point(size=0.8, color="#1f77b4")
        + geom_smooth(method="lm", color="#d62728", se=False)
        + labs(title=title, x="")
        + theme_bw()
    )


calendar = chart("plotnine: lm fitted in calendar time") + scale_x_datetime(
    date_labels="%a %d"
)
business = chart("busdayaxis: lm fitted in business time") + scale_x_busday(
    busday_map, name="January 2025"
)
(business + theme(figure_size=(8, 3))).show()
(calendar + theme(figure_size=(8, 3))).show()
