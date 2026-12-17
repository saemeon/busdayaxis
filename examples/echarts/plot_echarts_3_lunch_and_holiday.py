"""A lunch break, a holiday and a half-hour open

Trading from 09:30 to 12:00 and 13:30 to 17:00; Monday 20 January is a
holiday. On ECharts' time axis the lunch breaks, nights, weekend and holiday
are plateaus. ECharts breaks have no weekmask, no repeat and no holiday
calendar; busdayaxis writes one break per pause, and its ticks skip the
holiday.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_echarts_3_lunch_and_holiday.png"

import pandas as pd
from _compare_echarts import compare, in_business_time, line, off_time, prices
from pyecharts.commons.utils import JsCode

import busdayaxis
from busdayaxis import echarts as becharts

busday_map = busdayaxis.BusdayMap(
    bushours=[(9.5, 12), (13.5, 17)], holidays=["2025-01-20"]
)
dates = pd.date_range("2025-01-16 09:30", "2025-01-22 17:00", freq="10min")
y = prices(dates, busday_map, seed=3)
on = in_business_time(dates, busday_map)

chart = compare(
    [
        line(dates, y, "ECharts time axis", markarea=off_time(dates, busday_map)),
        line(
            dates[on],
            y[on],
            "busdayaxis: lunch break, holiday and the 09:30 open cut out",
            xaxis=becharts.axis(busday_map, dates[0], dates[-1], js_code=JsCode),
        ),
    ]
)
chart
