"""Weekends as flat plateaus

Problem: on an hourly price chart, every weekend is a flat plateau that takes
two days of width, although nothing happens. Above: Altair's temporal axis,
weekends shaded. Below, the same data: the fix, a quantitative axis of
``BusdayMap().to_busday(dates)``, labelled by ``busdayaxis.altair.x``. Drag to
pan, scroll to zoom.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_altair_1_remove_weekend.png"

import pandas as pd
from _compare_altair import busday, off_time, page, prices, temporal

import busdayaxis

busday_map = busdayaxis.BusdayMap()  # Mon-Fri, all day
dates = pd.date_range("2025-01-02", periods=13 * 24, freq="h")
y = prices(dates, busday_map, seed=1)

page(
    [
        temporal(
            dates,
            y,
            "Problem: Altair temporal axis, weekends are plateaus (shaded)",
            off_time(dates, busday_map),
        ),
        busday(dates, y, "Fix: busdayaxis, BusdayMap()", busday_map, "zoom"),
    ]
)
