"""Gaps in the data: a trading halt

Hourly prices from 09:00 to 17:00 on weekdays, but no data on Thursday
9 January (a halt). Highcharts draws a straight line across the missing time
(shaded). Data mode (`BusdayMap(data=dates)`) cuts out the nights, the
weekend and the halt, as far as the data shows them; each gap keeps one
step.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_highcharts_4_data_gaps.png"

import numpy as np
import pandas as pd
from _compare_highcharts import gap_bands, page, series

import busdayaxis
from busdayaxis import highcharts as bhighcharts

rng = np.random.default_rng(4)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="h")
dates = stamps[
    (stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17) & (stamps.day != 9)
]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))
markers = {"marker": {"enabled": True, "radius": 2}}

plain = {
    "xAxis": {"type": "datetime", "plotBands": gap_bands(dates)},
    "series": [series(dates, y, **markers)],
}

from_data = busdayaxis.BusdayMap(data=dates)
chart = {
    "xAxis": {
        "type": "datetime",
        "breaks": bhighcharts.breaks(from_data),
        **bhighcharts.tick_positions(from_data, dates[0], dates[-1]),
    },
    "series": [series(dates, y, **markers)],
}
page(
    [
        ("Highcharts datetime axis", plain),
        ("busdayaxis: BusdayMap(data=dates)", chart),
    ]
)
