"""Holidays next to the weekends.

Problem: a chart of daily closes over the turn of the year still shows the
exchange holidays (Christmas, Boxing Day, New Year) as plateaus, next to the
weekends. Above: Altair's temporal axis, closed days shaded. Below, the same
data: the fix, ``BusdayMap(holidays=...)``; a list of dates, or a calendar
from ``busdayaxis.holidays_from_exchange``.
"""

import pandas as pd
from _compare import busday, off_time, prices, save, temporal

import busdayaxis

holidays = ["2024-12-24", "2024-12-25", "2024-12-26", "2024-12-31", "2025-01-01"]
busday_map = busdayaxis.BusdayMap(holidays=holidays)
dates = pd.date_range("2024-12-09", "2025-01-17", freq="D")
y = prices(dates, busday_map, seed=3)

print(
    save(
        [
            temporal(
                dates,
                y,
                "Problem: Altair temporal axis, weekends and holidays are plateaus",
                off_time(dates, busday_map),
                points=True,
            ),
            busday(
                dates,
                y,
                "Fix: busdayaxis, BusdayMap(holidays=holidays)",
                busday_map,
                "zoom",
                points=True,
            ),
        ],
        "plot_3_holidays",
    )
)
