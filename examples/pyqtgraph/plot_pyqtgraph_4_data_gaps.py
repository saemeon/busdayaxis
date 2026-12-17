"""Gaps in the data: a trading halt

The problem: where the data itself has gaps (a halt, a missing day, nights
without quotes), the chart draws long straight lines across the missing
time.

Hourly prices from 09:00 to 17:00 on weekdays, but no data on Thursday
9 January (a halt). pyqtgraph draws a straight line across the missing time
(shaded). Data mode (`BusdayMap(data=dates)`) cuts out the nights, the
weekend and the halt, as far as the data shows them; each gap keeps one step.
With ``spacing="equal"`` every data point gets the same width.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_pyqtgraph_4_data_gaps.png"

import numpy as np
import pandas as pd
from _compare_pyqtgraph import COLOUR, busday_plot, date_plot, shade_gaps, show, stack

import busdayaxis

rng = np.random.default_rng(4)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="h")
dates = stamps[
    (stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17) & (stamps.day != 9)
]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))
points = {"symbol": "o", "symbolSize": 4, "symbolBrush": COLOUR, "symbolPen": None}

plain = date_plot("pyqtgraph DateAxisItem", dates, y, **points)
shade_gaps(plain, dates)

plots = [plain]
for title, busday_map in [
    ("busdayaxis: BusdayMap(data=dates)", busdayaxis.BusdayMap(data=dates)),
    (
        "busdayaxis: BusdayMap(data=dates, spacing='equal')",
        busdayaxis.BusdayMap(data=dates, spacing="equal"),
    ),
]:
    plots.append(busday_plot(title, busday_map, dates, y, **points))
show(stack(plots))
