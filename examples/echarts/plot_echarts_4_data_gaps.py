"""Gaps in the data: a trading halt
================================

Hourly prices from 09:00 to 17:00 on weekdays, but no data on Thursday
9 January (a halt). Data mode (``BusdayMap(data=dates)``) cuts out the nights,
the weekend and the halt, as far as the data shows them; each gap keeps one
step. For comparison, ECharts' plain time axis below draws a straight line
across the missing time.
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_echarts_4_data_gaps.png"

# %%
# busdayaxis: the gaps in the data cut out
# ----------------------------------------

import numpy as np
import pandas as pd
from pyecharts import options as opts
from pyecharts.charts import Line
from pyecharts.commons.utils import JsCode

import busdayaxis
from busdayaxis import echarts as becharts

rng = np.random.default_rng(4)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="h")
dates = stamps[
    (stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17) & (stamps.day != 9)
]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))

from_data = busdayaxis.BusdayMap(data=dates)

chart = (
    Line(init_opts=opts.InitOpts(width="100%", height="300px"))
    .add_xaxis(dates.strftime("%Y-%m-%d %H:%M:%S").tolist())
    .add_yaxis(
        "price",
        np.round(y, 3).tolist(),
        symbol_size=4,
        color="#1f77b4",
        linestyle_opts=opts.LineStyleOpts(width=1.3),
        label_opts=opts.LabelOpts(is_show=False),
    )
    .set_global_opts(
        title_opts=opts.TitleOpts(
            title="busdayaxis: axis(BusdayMap(data=dates))",
            title_textstyle_opts=opts.TextStyleOpts(font_size=13),
        ),
        xaxis_opts=becharts.axis(from_data, js_code=JsCode),
        yaxis_opts=opts.AxisOpts(is_scale=True),
        legend_opts=opts.LegendOpts(is_show=False),
        tooltip_opts=opts.TooltipOpts(trigger="axis"),
    )
)
chart

# %%
# For comparison: ECharts' time axis
# ----------------------------------

chart = (
    Line(init_opts=opts.InitOpts(width="100%", height="300px"))
    .add_xaxis(dates.strftime("%Y-%m-%d %H:%M:%S").tolist())
    .add_yaxis(
        "price",
        np.round(y, 3).tolist(),
        symbol_size=4,
        color="#1f77b4",
        linestyle_opts=opts.LineStyleOpts(width=1.3),
        label_opts=opts.LabelOpts(is_show=False),
    )
    .set_global_opts(
        title_opts=opts.TitleOpts(
            title="ECharts time axis",
            title_textstyle_opts=opts.TextStyleOpts(font_size=13),
        ),
        xaxis_opts=opts.AxisOpts(type_="time"),
        yaxis_opts=opts.AxisOpts(is_scale=True),
        legend_opts=opts.LegendOpts(is_show=False),
        tooltip_opts=opts.TooltipOpts(trigger="axis"),
    )
)
chart
