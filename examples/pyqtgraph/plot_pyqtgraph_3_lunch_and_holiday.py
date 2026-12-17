"""A lunch break and a holiday

The problem: once the weekends are gone, the holidays of the exchange
calendar (and the lunch break) still show as plateaus.

Trading from 09:00 to 12:00 and 13:30 to 17:00; Monday 20 January is a
holiday. On pyqtgraph's `DateAxisItem` the lunch breaks, nights, weekend and
holiday are plateaus. busdayaxis cuts all of them out, and its ticks skip the
holiday.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_pyqtgraph_3_lunch_and_holiday.png"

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

busday_map = busdayaxis.BusdayMap(
    bushours=[(9, 12), (13.5, 17)], holidays=["2025-01-20"]
)
dates = pd.date_range("2025-01-16 09:00", "2025-01-22 17:00", freq="10min")
y = prices(dates, busday_map, seed=3)

plain = date_plot("pyqtgraph DateAxisItem", dates, y)
shade_off_time(plain, dates, busday_map)

busday = busday_plot(
    "busdayaxis: lunch break and holiday cut out", busday_map, dates, y
)
show(stack([plain, busday]))
