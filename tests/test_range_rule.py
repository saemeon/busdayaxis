"""The range rule of every adapter: start and end, the dates, or data mode."""

import numpy as np
import pandas as pd
import pytest

import busdayaxis
from busdayaxis import altair as baltair
from busdayaxis import bokeh as bbokeh
from busdayaxis import bqplot as bbqplot
from busdayaxis import dygraphs as bdygraphs
from busdayaxis import echarts as becharts
from busdayaxis import highcharts as bhighcharts
from busdayaxis import plotly as bplotly

# Hourly points Mon 6 to Fri 10 Jan 2025, 09:00-16:00.
DATES = pd.DatetimeIndex(
    [
        t
        for day in pd.bdate_range("2025-01-06", "2025-01-10")
        for t in pd.date_range(day + pd.Timedelta(hours=9), periods=8, freq="h")
    ]
)
FIRST, LAST = DATES[0], DATES[-1]

# Each function, with what to compare from its result.
CASES = {
    "BusdayMap.ticks": lambda b, *a: b.ticks(*a).labels,
    "plotly.tickvals": lambda b, *a: bplotly.tickvals(b, *a)["ticktext"],
    "plotly.rangebreaks": lambda b, *a: bplotly.rangebreaks(b, *a),
    "altair.axis": lambda b, *a: baltair.axis(b, *a)["labelExpr"],
    "altair.scale": lambda b, *a: baltair.scale(b, *a)["domain"],
    "bokeh.fixed_ticker": lambda b, *a: bbokeh.fixed_ticker(b, *a)["ticker"],
    "bokeh.xticks": lambda b, *a: bbokeh.xticks(b, *a),
    "bqplot.axis": lambda b, *a: bbqplot.axis(b, *a)["tick_labels"],
    "echarts.breaks": lambda b, *a: becharts.breaks(b, *a),
    "highcharts.breaks": lambda b, *a: bhighcharts.breaks(b, *a),
    "highcharts.tick_positions": lambda b, *a: bhighcharts.tick_positions(b, *a)[
        "tickPositions"
    ],
}


def _bmap(**kw):
    return busdayaxis.BusdayMap(bushours=(9, 17), holidays=["2025-01-20"], **kw)


@pytest.mark.parametrize("name", CASES)
def test_dates_as_start_give_the_range_of_the_dates(name):
    call = CASES[name]
    bmap = _bmap()
    assert call(bmap, DATES) == call(bmap, FIRST, LAST)


@pytest.mark.parametrize("name", CASES)
def test_data_mode_gives_the_range_of_the_data(name):
    call = CASES[name]
    bmap = _bmap(data=DATES)
    assert call(bmap) == call(bmap, FIRST, LAST)


@pytest.mark.parametrize("name", [n for n in CASES if n not in ("plotly.rangebreaks",)])
def test_no_range_raises(name):
    with pytest.raises(ValueError, match="Pass the range"):
        CASES[name](_bmap())


def test_start_and_end_in_either_order():
    bmap = _bmap()
    np.testing.assert_array_equal(
        bmap.ticks(LAST, FIRST).positions, bmap.ticks(FIRST, LAST).positions
    )


def test_altair_x_takes_field_by_keyword():
    spec = baltair.x(_bmap(), DATES, field="pos").to_dict()
    assert spec["field"] == "pos"
    with pytest.raises(TypeError):
        baltair.x(_bmap(), "pos", FIRST, LAST)  # field is keyword-only


def test_maxticks_reaches_the_core():
    # The week has 5 business days: daily ticks, unless maxticks forbids 5.
    bmap = _bmap()
    week = ("2025-01-06 09:00", "2025-01-10 17:00")
    assert len(bplotly.tickvals(bmap, *week)["tickvals"]) == len(
        bmap.ticks(*week).positions
    )
    few = bmap.ticks(*week, maxticks=3).positions
    assert len(bplotly.tickvals(bmap, *week, maxticks=3)["tickvals"]) == len(few)
    assert len(
        bhighcharts.tick_positions(bmap, *week, maxticks=3)["tickPositions"]
    ) == len(few)
    assert len(bbokeh.xticks(bmap, *week, maxticks=3)) == len(few)
    assert len(few) < len(bmap.ticks(*week).positions)


def test_plotnine_passes_maxticks():
    from busdayaxis.plotnine import busday_trans

    bmap = _bmap()
    t = busday_trans(bmap, maxticks=3)
    week = np.array(["2025-01-06 09:00", "2025-01-10 17:00"], dtype="datetime64[m]")
    assert len(t.breaks(week)) == len(bmap.ticks(*week, maxticks=3).positions)


def test_numbers_raise_where_the_library_does_not_use_milliseconds():
    with pytest.raises(TypeError, match="not numbers"):
        bplotly.tickvals(_bmap(), 1735894800000, 1736182800000)
    with pytest.raises(TypeError, match="not numbers"):
        _bmap().ticks(np.array([1735894800000, 1736182800000]))


# The axis title of each function, from its result.
TITLES = {
    "plotly.tickvals": lambda *a, **k: (
        bplotly.tickvals(*a, **k).get("title", {}).get("text", "")
    ),
    "altair.axis": lambda *a, **k: baltair.axis(*a, **k)["title"] or "",
    "bokeh.fixed_ticker": lambda *a, **k: bbokeh.fixed_ticker(*a, **k)["axis_label"],
    "bokeh.zoom_ticker": lambda *a, **k: bbokeh.zoom_ticker(*a, **k)["axis_label"],
    "bqplot.axis": lambda *a, **k: bbqplot.axis(*a, **k)["label"],
    "dygraphs.axis": lambda b, lo, hi, **k: bdygraphs.axis(
        b, np.array([lo, hi], dtype="datetime64[m]"), **k
    ).get("label", ""),
    "echarts.axis": lambda *a, **k: becharts.axis(*a, **k).get("name", ""),
    "highcharts.tick_positions": lambda *a, **k: (
        bhighcharts.tick_positions(*a, **k).get("title", {}).get("text", "")
    ),
}


@pytest.mark.parametrize("name", TITLES)
def test_title_then_the_offset(name):
    # Regression: the offset replaced the user's axis title. Three weeks of
    # January 2025: the labels are day numbers, the offset is "2025-Jan".
    get = TITLES[name]
    weeks = ("2025-01-06 09:00", "2025-01-24 17:00")
    assert get(_bmap(), *weeks) == "2025-Jan"
    assert get(_bmap(), *weeks, title="Time") == "Time, 2025-Jan"


@pytest.mark.parametrize("name", TITLES)
def test_title_alone_without_an_offset(name):
    # Ten years: the labels are years, which leave nothing out.
    get = TITLES[name]
    years = ("2015-01-02 09:00", "2024-12-31 17:00")
    assert get(_bmap(), *years) == ""
    assert get(_bmap(), *years, title="Time") == "Time"
