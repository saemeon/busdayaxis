"""Business hours

The problem: on an intraday chart, the nights and the weekend take most of
the width, and the trading hours are squeezed in between. Top: 15-minute
prices, trading 09:00 to 17:00, on Bokeh's date axis, off-hours shaded.
Bottom: busdayaxis leaves the off-hours out; zoom in to see hourly ticks.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_bokeh_2_business_hours.png"

import pandas as pd
from _compare_bokeh import (
    add_line,
    busday_figure,
    date_figure,
    page,
    prices,
    shade_off_time,
)

import busdayaxis
from busdayaxis import bokeh as bbokeh

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
dates = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="15min")
y = prices(dates, busday_map, seed=2)

top = date_figure("Bokeh date axis")
add_line(top, dates, dates, y)
shade_off_time(top, dates, busday_map)

bottom = busday_figure("busdayaxis: BusdayMap(bushours=(9, 17)), zoom_ticker")
add_line(bottom, busday_map.to_busday(dates), dates, y)
bottom.xaxis.update(**bbokeh.zoom_ticker(busday_map, dates[0], dates[-1]))

page([top, bottom])
