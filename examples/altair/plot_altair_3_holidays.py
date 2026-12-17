"""Holidays next to the weekends

Problem: a chart of daily closes over the turn of the year still shows the
exchange holidays (Christmas, Boxing Day, New Year) as plateaus, next to the
weekends. Above: Altair's temporal axis, closed days shaded. Below, the same
data: the fix, ``BusdayMap(holidays=...)``; a list of dates, or a calendar
from ``busdayaxis.holidays_from_exchange``.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_altair_3_holidays.png"

import pandas as pd
from _compare_altair import busday, off_time, page, prices, temporal

import busdayaxis

holidays = ["2024-12-24", "2024-12-25", "2024-12-26", "2024-12-31", "2025-01-01"]
busday_map = busdayaxis.BusdayMap(holidays=holidays)
dates = pd.date_range("2024-12-09", "2025-01-17", freq="D")
y = prices(dates, busday_map, seed=3)

page(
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
    ]
)
