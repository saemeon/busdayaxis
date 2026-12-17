"""Remove weekends

The problem: on a daily or hourly price chart, every weekend shows as a flat
plateau or a long straight line.

Hourly prices that do not move on Saturday and Sunday. On dygraphs' date axis
each weekend is a flat plateau (shaded). With busdayaxis the x values are
``BusdayMap().to_busday(dates)``, and `busdayaxis.dygraphs.axis` labels them.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_dygraphs_1_remove_weekend.png"

import pandas as pd
from _compare_dygraphs import COLOUR, date_chart, page, prices, shade_off_time
from dygraphs import Dygraph

import busdayaxis
from busdayaxis import dygraphs as bdygraphs

busday_map = busdayaxis.BusdayMap()  # Mon-Fri, all day
dates = pd.date_range("2025-01-02", periods=13 * 24, freq="h")
y = prices(dates, busday_map, seed=1)

plain = date_chart(dates, y)
shade_off_time(plain, dates, busday_map)

# busdayaxis: x values in business time, labelled by the busdayaxis ticker.
chart = Dygraph({"x": busday_map.to_busday(dates).tolist(), "price": y.tolist()})
chart.options(colors=[COLOUR]).range_selector(height=25)
chart.axis("x", **bdygraphs.axis(busday_map, dates))
page(
    [
        ("dygraphs date axis", plain),
        ("busdayaxis: BusdayMap()", chart),
    ]
)
