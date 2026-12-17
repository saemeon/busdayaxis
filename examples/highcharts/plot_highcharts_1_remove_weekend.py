"""Remove the weekend

The problem: a market that trades around the clock on weekdays leaves a flat
line over every weekend on a datetime axis.

Hourly prices, Monday to Friday. On Highcharts' datetime axis each weekend
is a plateau (shaded). `busdayaxis.highcharts.breaks` gives one break that
repeats every week, from Saturday 00:00 to Monday 00:00. Highcharts' own
ticks then can name both ends of a break at one place (a Saturday and the
Monday); `tick_positions` gives ticks on business days only.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_highcharts_1_remove_weekend.png"

import pandas as pd
from _compare_highcharts import off_time_bands, page, prices, series

import busdayaxis
from busdayaxis import highcharts as bhighcharts

busday_map = busdayaxis.BusdayMap()
dates = pd.date_range("2025-01-02", periods=13 * 24, freq="h")
y = prices(dates, busday_map, seed=1)

plain = {
    "xAxis": {"type": "datetime", "plotBands": off_time_bands(dates, busday_map)},
    "series": [series(dates, y)],
}

# busdayaxis: the same data, the same axis type, plus the breaks and ticks.
chart = {
    "xAxis": {
        "type": "datetime",
        "breaks": bhighcharts.breaks(busday_map),
        **bhighcharts.tick_positions(busday_map, dates[0], dates[-1]),
    },
    "series": [series(dates, y)],
}
page([("Highcharts datetime axis", plain), ("busdayaxis: weekend cut out", chart)])
