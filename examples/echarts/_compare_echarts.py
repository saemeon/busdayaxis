"""Helpers shared by the ECharts examples: data and a comparison chart."""

import numpy as np
import pandas as pd
from pyecharts import options as opts
from pyecharts.charts import Grid, Line

import busdayaxis

COLOUR = "#1f77b4"
ROW_HEIGHT = 250


def prices(
    dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap, seed: int
) -> np.ndarray:
    """Return a random walk that moves only in business time (flat elsewhere)."""
    rng = np.random.default_rng(seed)
    active = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
    steps = np.where(active, rng.normal(0, 0.002, len(dates)), 0.0)
    return 100 * np.cumprod(1 + steps)


def in_business_time(
    dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap
) -> np.ndarray:
    """Return True for the dates *busday_map* does not collapse.

    ECharts draws every point inside a break at the break's position.
    """
    return busday_map.from_busday(busday_map.to_busday(dates)) == dates


def strings(dates: pd.DatetimeIndex) -> list[str]:
    """Return the dates as ECharts reads them: local time strings."""
    return dates.strftime("%Y-%m-%d %H:%M:%S").tolist()


def off_time(
    dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap
) -> opts.MarkAreaOpts:
    """Return grey areas over the time *busday_map* leaves out."""
    flat = np.diff(busday_map.to_busday(dates)) == 0
    areas = []
    start = None
    for i, is_flat in enumerate(flat):
        if is_flat and start is None:
            start = dates[i]
        if not is_flat and start is not None:
            areas.append((start, dates[i]))
            start = None
    if start is not None:
        areas.append((start, dates[-1]))
    return opts.MarkAreaOpts(
        is_silent=True,
        itemstyle_opts=opts.ItemStyleOpts(color="grey", opacity=0.15),
        data=[
            opts.MarkAreaItem(x=(str(s), str(e)), label_opts={"show": False})
            for s, e in areas
        ],
    )


def line(
    dates: pd.DatetimeIndex,
    y: np.ndarray,
    title: str,
    xaxis: opts.AxisOpts | dict | None = None,
    markarea: opts.MarkAreaOpts | None = None,
    symbols: bool = False,
) -> Line:
    """Return one row of the comparison: the price line on a time axis."""
    chart = Line()
    chart.add_xaxis(strings(dates))
    chart.add_yaxis(
        "price",
        np.round(y, 3).tolist(),
        is_symbol_show=symbols,
        symbol_size=4,
        color=COLOUR,
        linestyle_opts=opts.LineStyleOpts(width=1.3),
        label_opts=opts.LabelOpts(is_show=False),
        markarea_opts=markarea,
    )
    chart.set_global_opts(
        title_opts=opts.TitleOpts(
            title=title, title_textstyle_opts=opts.TextStyleOpts(font_size=13)
        ),
        xaxis_opts=xaxis or opts.AxisOpts(type_="time"),
        yaxis_opts=opts.AxisOpts(is_scale=True),
        legend_opts=opts.LegendOpts(is_show=False),
        tooltip_opts=opts.TooltipOpts(trigger="axis"),
    )
    return chart


def compare(rows: list[Line]) -> Grid:
    """Return the rows stacked in one chart, each in its own grid."""
    grid = Grid(
        init_opts=opts.InitOpts(width="100%", height=f"{ROW_HEIGHT * len(rows)}px")
    )
    for i, row in enumerate(rows):
        top = i * ROW_HEIGHT
        row.options["title"].opts[0]["top"] = top + 5
        grid.add(
            row,
            grid_opts=opts.GridOpts(
                pos_top=top + 40, height=ROW_HEIGHT - 100, pos_left=50, pos_right=20
            ),
        )
    return grid
