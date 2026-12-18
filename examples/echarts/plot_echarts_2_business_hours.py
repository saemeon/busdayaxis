"""Business hours
==============

15-minute prices that move only from 09:00 to 17:00, Monday to Friday.
``axis(BusdayMap(bushours=(9, 17)), start, end)`` cuts out the nights and the
weekend with ECharts 6 axis breaks and labels the axis with the busdayaxis
ticks. For comparison, on ECharts' plain time axis below the nights and the
weekend are plateaus (shaded) that take most of the width.
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_echarts_2_business_hours.png"

# %%
# busdayaxis: nights and weekend cut out
# --------------------------------------

import numpy as np
import pandas as pd
from pyecharts import options as opts
from pyecharts.charts import Line
from pyecharts.commons.utils import JsCode

import busdayaxis
from busdayaxis import echarts as becharts

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
dates = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="15min")
# A random walk that moves only in business time.
rng = np.random.default_rng(2)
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
            title="busdayaxis: axis(BusdayMap(bushours=(9, 17)))",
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
# For comparison: ECharts' time axis
# ----------------------------------

# Shade the time the busday axis leaves out: where the position stands still.
flat = np.diff(busday_map.to_busday(dates)) == 0
edges = np.flatnonzero(np.diff(np.r_[0, flat.astype(int), 0]))
off_time = opts.MarkAreaOpts(
    is_silent=True,
    itemstyle_opts=opts.ItemStyleOpts(color="grey", opacity=0.15),
    data=[
        opts.MarkAreaItem(
            x=(str(dates[i0]), str(dates[i1])), label_opts={"show": False}
        )
        for i0, i1 in zip(edges[::2], edges[1::2], strict=True)
    ],
)

chart = (
    Line(init_opts=opts.InitOpts(width="100%", height="300px"))
    .add_xaxis(dates.strftime("%Y-%m-%d %H:%M:%S").tolist())
    .add_yaxis(
        "price",
        np.round(y, 3).tolist(),
        is_symbol_show=False,
        color="#1f77b4",
        linestyle_opts=opts.LineStyleOpts(width=1.3),
        label_opts=opts.LabelOpts(is_show=False),
        markarea_opts=off_time,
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
