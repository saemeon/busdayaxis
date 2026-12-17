"""Gaps in the data: a trading halt.

Hourly prices from 09:00 to 17:00 on weekdays, but no data on Thursday
9 January (a halt). Altair draws a straight line across the missing time.
Data mode (``BusdayMap(data=dates)``) cuts out the nights, the weekend and the
halt, as far as the data shows them; each gap keeps one step. With
``spacing="equal"`` every data point gets the same width.
"""

import numpy as np
import pandas as pd
from _compare import busday, save, temporal

import busdayaxis

rng = np.random.default_rng(4)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="h")
keep = (stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17)
dates = stamps[keep & (stamps.day != 9)]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))

from_data = busdayaxis.BusdayMap(data=dates)
equal = busdayaxis.BusdayMap(data=dates, spacing="equal")
print(
    save(
        [
            temporal(dates, y, "Altair temporal axis", points=True),
            busday(
                dates,
                y,
                "busdayaxis: BusdayMap(data=dates)",
                from_data,
                "zoom_data",
                points=True,
            ),
            busday(
                dates,
                y,
                "busdayaxis: BusdayMap(data=dates, spacing='equal')",
                equal,
                "zoom_equal",
                points=True,
            ),
        ],
        "plot_4_data_gaps",
    )
)
