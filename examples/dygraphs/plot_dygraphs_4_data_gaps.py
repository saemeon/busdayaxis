"""Gaps in the data: a trading halt

The problem: where the data itself has gaps (a halt, a missing day, nights
without quotes), the chart draws long straight lines across the missing
time.

Hourly prices from 09:00 to 17:00 on weekdays, but no data on Thursday
9 January (a halt). dygraphs draws a straight line across the missing time.
Data mode (`BusdayMap(data=dates)`) cuts out the nights, the weekend and the
halt, as far as the data shows them; each gap keeps one step. With
``spacing="equal"`` every data point gets the same width.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_dygraphs_4_data_gaps.png"

import numpy as np
import pandas as pd
from _compare_dygraphs import COLOUR, date_chart, page, shade_gaps
from dygraphs import Dygraph

import busdayaxis
from busdayaxis import dygraphs as bdygraphs

rng = np.random.default_rng(4)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="h")
dates = stamps[
    (stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17) & (stamps.day != 9)
]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))
points = {"colors": [COLOUR], "draw_points": True, "point_size": 2}


def busday_chart(busday_map: busdayaxis.BusdayMap) -> Dygraph:
    """Return y over business time, labelled by the busdayaxis ticker."""
    chart = Dygraph({"x": busday_map.to_busday(dates).tolist(), "price": y.tolist()})
    chart.options(**points).range_selector(height=25)
    return chart.axis("x", **bdygraphs.axis(busday_map, dates))


plain = date_chart(dates, y, draw_points=True, point_size=2)
shade_gaps(plain, dates)

charts = [
    ("dygraphs date axis", plain),
    (
        "busdayaxis: BusdayMap(data=dates)",
        busday_chart(busdayaxis.BusdayMap(data=dates)),
    ),
    (
        "busdayaxis: BusdayMap(data=dates, spacing='equal')",
        busday_chart(busdayaxis.BusdayMap(data=dates, spacing="equal")),
    ),
]
page(charts)
