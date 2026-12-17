"""Remove weekends

The problem: on a daily or hourly price chart, every weekend shows as a flat
plateau or a long straight line.

Hourly prices that do not move on Saturday and Sunday. On pyqtgraph's
`DateAxisItem` each weekend is a flat plateau (shaded). With busdayaxis the x
values are ``BusdayMap().to_busday(dates)``, and `BusdayAxisItem` labels
them.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_pyqtgraph_1_remove_weekend.png"

import pandas as pd
from _compare_pyqtgraph import (
    busday_plot,
    date_plot,
    prices,
    shade_off_time,
    show,
    stack,
)

import busdayaxis

busday_map = busdayaxis.BusdayMap()  # Mon-Fri, all day
dates = pd.date_range("2025-01-02", periods=13 * 24, freq="h")
y = prices(dates, busday_map, seed=1)

plain = date_plot("pyqtgraph DateAxisItem", dates, y)
shade_off_time(plain, dates, busday_map)

# busdayaxis: x values in business time, a BusdayAxisItem as the bottom axis.
busday = busday_plot("busdayaxis: BusdayMap()", busday_map, dates, y)
show(stack([plain, busday]))
