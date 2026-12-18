"""A quarter of intraday data: tick labels
=======================================

Half-hourly prices for three months, with a lunch break: 125 breaks. ECharts
labels both edges of every break, and with this many breaks the labels pile
up into a black band. ``axis`` hides the break marks and puts the busdayaxis
ticks on the axis instead (``customValues`` with a JavaScript formatter). For
comparison, the chart below has the same breaks with ECharts' own labels.
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_echarts_5_many_breaks.png"

# %%
# busdayaxis: breaks and busdayaxis ticks
# ---------------------------------------

import numpy as np
import pandas as pd
from pyecharts import options as opts
from pyecharts.charts import Line
from pyecharts.commons.utils import JsCode

import busdayaxis
from busdayaxis import echarts as becharts

busday_map = busdayaxis.BusdayMap(bushours=[(9, 12), (13, 17)])
dates = pd.date_range("2025-01-02 09:00", "2025-03-31 17:00", freq="30min")
# A random walk that moves only in business time.
rng = np.random.default_rng(5)
moves = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
y = 100 * np.cumprod(1 + np.where(moves, rng.normal(0, 0.002, len(dates)), 0))

# ECharts draws every point inside a break at the break's position: keep only
# the points that busday_map does not collapse.
on = busday_map.from_busday(busday_map.to_busday(dates)) == dates

chart = (
    Line(init_opts=opts.InitOpts(width="100%", height="300px"))
    .add_xaxis(dates[on].strftime("%Y-%m-%d %H:%M:%S").tolist())
    .add_yaxis(
        "price",
        np.round(y[on], 3).tolist(),
        is_symbol_show=False,
        color="#1f77b4",
        linestyle_opts=opts.LineStyleOpts(width=1.3),
        label_opts=opts.LabelOpts(is_show=False),
    )
    .set_global_opts(
        title_opts=opts.TitleOpts(
            title="busdayaxis: axis(...), busdayaxis ticks",
            title_textstyle_opts=opts.TextStyleOpts(font_size=13),
        ),
        xaxis_opts=becharts.axis(busday_map, dates[0], dates[-1], js_code=JsCode),
        yaxis_opts=opts.AxisOpts(is_scale=True),
        legend_opts=opts.LegendOpts(is_show=False),
        tooltip_opts=opts.TooltipOpts(trigger="axis"),
    )
)
chart

# %%
# For comparison: the breaks with ECharts' own labels
# ---------------------------------------------------

breaks = becharts.breaks(busday_map, dates[0], dates[-1])

chart = (
    Line(init_opts=opts.InitOpts(width="100%", height="300px"))
    .add_xaxis(dates[on].strftime("%Y-%m-%d %H:%M:%S").tolist())
    .add_yaxis(
        "price",
        np.round(y[on], 3).tolist(),
        is_symbol_show=False,
        color="#1f77b4",
        linestyle_opts=opts.LineStyleOpts(width=1.3),
        label_opts=opts.LabelOpts(is_show=False),
    )
    .set_global_opts(
        title_opts=opts.TitleOpts(
            title=f"breaks only: {len(breaks)} breaks, ECharts' own labels",
            title_textstyle_opts=opts.TextStyleOpts(font_size=13),
        ),
        xaxis_opts={"type": "time", "breaks": breaks},
        yaxis_opts=opts.AxisOpts(is_scale=True),
        legend_opts=opts.LegendOpts(is_show=False),
        tooltip_opts=opts.TooltipOpts(trigger="axis"),
    )
)
chart
