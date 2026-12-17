"""Gaps in the data drawn as long lines.

Problem: hourly prices with no data at night, at the weekend and on Thursday
9 January (a trading halt). Altair draws long straight lines across the
missing time (shaded). Below, the same data: the fix, data mode
``BusdayMap(data=dates)``, which cuts out what the data leaves out; each gap
keeps one step.
"""

import numpy as np
import pandas as pd
from _compare import busday, data_gaps, save, temporal

import busdayaxis

rng = np.random.default_rng(4)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="h")
keep = (stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17)
dates = stamps[keep & (stamps.day != 9)]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))

from_data = busdayaxis.BusdayMap(data=dates)
print(
    save(
        [
            temporal(
                dates,
                y,
                "Problem: Altair temporal axis, lines across missing time (shaded)",
                data_gaps(dates),
                points=True,
            ),
            busday(
                dates,
                y,
                "Fix: busdayaxis, BusdayMap(data=dates)",
                from_data,
                "zoom",
                points=True,
            ),
        ],
        "plot_4_data_gaps",
    )
)
