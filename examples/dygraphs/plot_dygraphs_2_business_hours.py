"""Business hours

The problem: on an intraday chart, the nights and the weekend take most of
the width, and the trading hours are squeezed between them.

15-minute prices that move only from 09:00 to 17:00, Monday to Friday. On
dygraphs' date axis the nights and the weekend are plateaus that take most of
the width. busdayaxis cuts them out; its ticks follow zoom.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_dygraphs_2_business_hours.png"

import pandas as pd
from _compare_dygraphs import COLOUR, date_chart, page, prices, shade_off_time
from dygraphs import Dygraph

import busdayaxis
from busdayaxis import dygraphs as bdygraphs

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
dates = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="15min")
y = prices(dates, busday_map, seed=2)

plain = date_chart(dates, y)
shade_off_time(plain, dates, busday_map)

# busdayaxis: x values in business time, labelled by the busdayaxis ticker.
chart = Dygraph({"x": busday_map.to_busday(dates).tolist(), "price": y.tolist()})
chart.options(colors=[COLOUR]).range_selector(height=25)
chart.axis("x", **bdygraphs.axis(busday_map, dates))
page(
    [
        ("dygraphs date axis", plain),
        (
            "busdayaxis: BusdayMap(bushours=(9, 17))",
            chart,
        ),
    ]
)
