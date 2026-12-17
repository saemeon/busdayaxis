"""Nights take most of the width.

Problem: on an intraday chart, the nights and the weekend take most of the
width; the trading hours are squeezed between flat plateaus. Above: Altair's
temporal axis, off-hours shaded. Below, the same data: the fix, a busday axis
of ``BusdayMap(bushours=(9, 17))``, with ticks and labels in business time.
"""

import pandas as pd
from _compare import busday, off_time, prices, save, temporal

import busdayaxis

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
dates = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="15min")
y = prices(dates, busday_map, seed=2)

print(
    save(
        [
            temporal(
                dates,
                y,
                "Problem: Altair temporal axis, nights and weekend are plateaus",
                off_time(dates, busday_map),
            ),
            busday(
                dates,
                y,
                "Fix: busdayaxis, BusdayMap(bushours=(9, 17))",
                busday_map,
                "zoom",
            ),
        ],
        "plot_2_business_hours",
    )
)
