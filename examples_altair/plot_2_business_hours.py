"""Business hours.

15-minute prices that move only from 09:00 to 17:00. On Altair's temporal
axis the nights and the weekend are plateaus that take most of the width.
busdayaxis cuts them out, with its own ticks and labels.
"""

import pandas as pd
from _compare import busday, prices, save, temporal

import busdayaxis

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
dates = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="15min")
y = prices(dates, busday_map, seed=2)

print(
    save(
        [
            temporal(dates, y, "Altair temporal axis", busday_map),
            busday(
                dates, y, "busdayaxis: BusdayMap(bushours=(9, 17))", busday_map, "zoom"
            ),
        ],
        "plot_2_business_hours",
    )
)
