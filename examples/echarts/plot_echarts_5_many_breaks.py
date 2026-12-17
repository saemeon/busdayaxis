"""A quarter of intraday data: tick labels

Half-hourly prices for three months, with a lunch break: 125 breaks. ECharts
labels both edges of every break, and with this many breaks the labels pile
up into a black band. `axis` hides the break marks and puts the busdayaxis
ticks on the axis instead (``customValues`` with a JavaScript formatter).
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_echarts_5_many_breaks.png"

import pandas as pd
from _compare_echarts import compare, in_business_time, line, prices
from pyecharts.commons.utils import JsCode

import busdayaxis
from busdayaxis import echarts as becharts

busday_map = busdayaxis.BusdayMap(bushours=[(9, 12), (13, 17)])
dates = pd.date_range("2025-01-02 09:00", "2025-03-31 17:00", freq="30min")
y = prices(dates, busday_map, seed=5)
on = in_business_time(dates, busday_map)
breaks = becharts.breaks(busday_map, dates[0], dates[-1])

chart = compare(
    [
        line(
            dates[on],
            y[on],
            f"breaks only: {len(breaks)} breaks, ECharts' own labels",
            xaxis={"type": "time", "breaks": breaks},
        ),
        line(
            dates[on],
            y[on],
            "busdayaxis: axis(...), busdayaxis ticks",
            xaxis=becharts.axis(busday_map, dates[0], dates[-1], js_code=JsCode),
        ),
    ]
)
chart
