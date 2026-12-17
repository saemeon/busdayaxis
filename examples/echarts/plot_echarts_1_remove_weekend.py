"""Remove weekends

Hourly prices that do not move on Saturday and Sunday. On ECharts' time axis
each weekend is a flat plateau (shaded). ECharts 6 can cut it out with axis
breaks, but only from a list of intervals that you write yourself.
`breaks(BusdayMap(), start, end)` writes that list.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_echarts_1_remove_weekend.png"

import pandas as pd
from _compare_echarts import compare, in_business_time, line, off_time, prices
from pyecharts import options as opts

import busdayaxis
from busdayaxis import echarts as becharts

busday_map = busdayaxis.BusdayMap()  # Mon-Fri, all day
dates = pd.date_range("2025-01-02", periods=13 * 24, freq="h")
y = prices(dates, busday_map, seed=1)
on = in_business_time(dates, busday_map)

breaks = becharts.breaks(busday_map, dates[0], dates[-1])
# [{'start': '2025-01-04 00:00:00', 'end': '2025-01-06 00:00:00', 'gap': 0}, ...]

chart = compare(
    [
        line(dates, y, "ECharts time axis", markarea=off_time(dates, busday_map)),
        line(
            dates[on],
            y[on],
            "busdayaxis: breaks(BusdayMap())",
            xaxis=opts.AxisOpts(
                type_="time",
                axisbreaks_opts=[opts.AxisBreakOpts(**b) for b in breaks],
            ),
        ),
    ]
)
chart
