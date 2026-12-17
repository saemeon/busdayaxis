"""Holidays next to the weekends

Problem: hourly prices around Christmas and New Year 2024/25 still show the
exchange holidays as plateaus, next to the weekends. The NYSE was closed on
25 December, 1 January and 9 January (a national day of mourning). Above:
Altair's temporal axis, closed time shaded. Below, the same data: the fix,
``BusdayMap(holidays=...)`` with the holidays that
``busdayaxis.holidays_from_exchange`` reads from the exchange calendar.

This example needs ``pandas_market_calendars`` (``exchange_calendars`` works
too).
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_altair_3_holidays.png"

import pandas as pd
import pandas_market_calendars as mcal
from _compare_altair import busday, off_time, page, prices, temporal

import busdayaxis

start, end = "2024-12-16", "2025-01-17"
holidays = busdayaxis.holidays_from_exchange(mcal.get_calendar("NYSE"), start, end)
busday_map = busdayaxis.BusdayMap(holidays=holidays)
dates = pd.date_range(start, end, freq="h")
y = prices(dates, busday_map, seed=3)

page(
    [
        temporal(
            dates,
            y,
            "Problem: Altair temporal axis, weekends and holidays are plateaus",
            off_time(dates, busday_map),
        ),
        busday(
            dates,
            y,
            "Fix: busdayaxis, BusdayMap(holidays=NYSE holidays)",
            busday_map,
            "zoom",
        ),
    ]
)
