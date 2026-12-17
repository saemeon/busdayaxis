"""Highcharts Stock's ordinal axis and uneven data

The problem: Highcharts Stock hides nights, weekends and holidays with an
ordinal x axis, which gives every data point the same width, whatever the
time between points. Uneven data then distorts time.

Prices every 5 minutes in the morning session and every 30 minutes in the
afternoon. On the ordinal axis the morning takes six times the width of the
afternoon, though both last three hours. busdayaxis keeps time proportional
and cuts out only the closed time.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_highcharts_3_ordinal.png"

import pandas as pd
from _compare_highcharts import page, prices, series

import busdayaxis
from busdayaxis import highcharts as bhighcharts

busday_map = busdayaxis.BusdayMap(bushours=[(9, 12), (14, 17)])
days = ["2025-01-08", "2025-01-09", "2025-01-10"]
morning = [pd.date_range(f"{d} 09:00", f"{d} 12:00", freq="5min") for d in days]
afternoon = [pd.date_range(f"{d} 14:00", f"{d} 17:00", freq="30min") for d in days]
dates = morning[0].append(morning[1:] + afternoon).sort_values()
y = prices(dates, busday_map, seed=6)
start, end = dates[0], dates[-1]
markers = {"marker": {"enabled": True, "radius": 2}}

ordinal = {"stock": True, "series": [series(dates, y, **markers)]}

chart = {
    "xAxis": {
        "type": "datetime",
        "breaks": bhighcharts.breaks(busday_map),
        **bhighcharts.tick_positions(busday_map, start, end),
    },
    "series": [series(dates, y, **markers)],
}
page(
    [
        ("Highcharts Stock: ordinal axis (default)", ordinal),
        ("busdayaxis: breaks, time stays proportional", chart),
    ]
)
