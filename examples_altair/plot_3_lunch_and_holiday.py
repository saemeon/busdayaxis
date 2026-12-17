"""Lunch break and holiday.

Trading 09:00-12:00 and 13:30-17:00, with Monday 20 January a holiday. Every
pause is a plateau on Altair's temporal axis; busdayaxis cuts them all out.
"""

import pandas as pd
from _compare import busday, prices, save, temporal

import busdayaxis

busday_map = busdayaxis.BusdayMap(
    bushours=[(9, 12), (13.5, 17)], holidays=["2025-01-20"]
)
dates = pd.date_range("2025-01-16 09:00", "2025-01-22 17:00", freq="10min")
y = prices(dates, busday_map, seed=3)

print(
    save(
        [
            temporal(dates, y, "Altair temporal axis", busday_map),
            busday(
                dates,
                y,
                "busdayaxis: lunch break and holiday cut out",
                busday_map,
                "zoom",
            ),
        ],
        "plot_3_lunch_and_holiday",
    )
)
