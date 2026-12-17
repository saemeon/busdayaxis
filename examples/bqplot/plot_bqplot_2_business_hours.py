"""Business hours

The problem: on an intraday chart, the nights and the weekend take most of
the width, and the trading hours are squeezed between them.

15-minute prices that move only from 09:00 to 17:00, Monday to Friday. On
bqplot's `DateScale` the nights and the weekend are plateaus that take most of
the width. busdayaxis cuts them out.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_bqplot_2_business_hours.png"

import pandas as pd
from _compare_bqplot import busday_figure, compare, date_figure, prices

import busdayaxis

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
dates = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="15min")
y = prices(dates, busday_map, seed=2)

compare(
    date_figure(dates, y, busday_map, "bqplot DateScale"),
    busday_figure(dates, y, busday_map, "busdayaxis: BusdayMap(bushours=(9, 17))"),
)
