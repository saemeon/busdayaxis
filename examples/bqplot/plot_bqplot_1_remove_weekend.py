"""Remove weekends

The problem: on a daily or hourly price chart, every weekend shows as a flat
plateau or a long straight line.

Hourly prices that do not move on Saturday and Sunday. On bqplot's
`DateScale` each weekend is a flat plateau (shaded). With busdayaxis the x
values are ``BusdayMap().to_busday(dates)`` on a `LinearScale`, and
`busdayaxis.bqplot` labels them.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_bqplot_1_remove_weekend.png"

import pandas as pd
from _compare_bqplot import busday_figure, compare, date_figure, prices

import busdayaxis

busday_map = busdayaxis.BusdayMap()  # Mon-Fri, all day
dates = pd.date_range("2025-01-02", periods=13 * 24, freq="h")
y = prices(dates, busday_map, seed=1)

compare(
    date_figure(dates, y, busday_map, "bqplot DateScale"),
    busday_figure(dates, y, busday_map, "busdayaxis: BusdayMap()"),
)
