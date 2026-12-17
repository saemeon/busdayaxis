"""Business hours

15-minute prices that move only from 09:00 to 17:00, Monday to Friday. On
ECharts' time axis the nights and the weekend are plateaus that take most of
the width. `axis(BusdayMap(bushours=(9, 17)), start, end)` cuts them out with
ECharts 6 axis breaks and labels the axis with the busdayaxis ticks.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_echarts_2_business_hours.png"

import pandas as pd
from _compare_echarts import compare, in_business_time, line, off_time, prices
from pyecharts.commons.utils import JsCode

import busdayaxis
from busdayaxis import echarts as becharts

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
dates = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="15min")
y = prices(dates, busday_map, seed=2)
on = in_business_time(dates, busday_map)

chart = compare(
    [
        line(dates, y, "ECharts time axis", markarea=off_time(dates, busday_map)),
        line(
            dates[on],
            y[on],
            "busdayaxis: axis(BusdayMap(bushours=(9, 17)))",
            xaxis=becharts.axis(busday_map, dates[0], dates[-1], js_code=JsCode),
        ),
    ]
)
chart
