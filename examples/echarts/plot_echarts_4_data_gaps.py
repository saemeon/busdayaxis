"""Gaps in the data: a trading halt

Hourly prices from 09:00 to 17:00 on weekdays, but no data on Thursday
9 January (a halt). ECharts draws a straight line across the missing time.
Data mode (`BusdayMap(data=dates)`) cuts out the nights, the weekend and the
halt, as far as the data shows them; each gap keeps one step.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_echarts_4_data_gaps.png"

import numpy as np
import pandas as pd
from _compare_echarts import compare, line
from pyecharts.commons.utils import JsCode

import busdayaxis
from busdayaxis import echarts as becharts

rng = np.random.default_rng(4)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="h")
dates = stamps[
    (stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17) & (stamps.day != 9)
]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))

from_data = busdayaxis.BusdayMap(data=dates)

chart = compare(
    [
        line(dates, y, "ECharts time axis", symbols=True),
        line(
            dates,
            y,
            "busdayaxis: axis(BusdayMap(data=dates))",
            xaxis=becharts.axis(from_data, js_code=JsCode),
            symbols=True,
        ),
    ]
)
chart
