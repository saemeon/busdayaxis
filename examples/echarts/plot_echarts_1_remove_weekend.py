"""Remove weekends
===============

Hourly prices that do not move on Saturday and Sunday. ECharts 6 can cut the
weekends out with axis breaks, but only from a list of intervals that you write
yourself. ``breaks(BusdayMap(), start, end)`` writes that list. For comparison,
ECharts' plain time axis below shows each weekend as a flat plateau (shaded).
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_echarts_1_remove_weekend.png"

# %%
# busdayaxis: weekends cut out
# ----------------------------

import numpy as np
import pandas as pd
from pyecharts import options as opts
from pyecharts.charts import Line

import busdayaxis
from busdayaxis import echarts as becharts

busday_map = busdayaxis.BusdayMap()  # Mon-Fri, all day
dates = pd.date_range("2025-01-02", periods=13 * 24, freq="h")
# A random walk that moves only in business time.
rng = np.random.default_rng(1)
moves = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
y = 100 * np.cumprod(1 + np.where(moves, rng.normal(0, 0.002, len(dates)), 0))

breaks = becharts.breaks(busday_map, dates[0], dates[-1])
# [{'start': '2025-01-04 00:00:00', 'end': '2025-01-06 00:00:00', 'gap': 0}, ...]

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
            title="busdayaxis: breaks(BusdayMap())",
            title_textstyle_opts=opts.TextStyleOpts(font_size=13),
        ),
        xaxis_opts=opts.AxisOpts(
            type_="time", axisbreaks_opts=[opts.AxisBreakOpts(**b) for b in breaks]
        ),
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
