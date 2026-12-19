"""Bokeh adapter: `busdayaxis.bokeh`, and its use from HoloViews and hvPlot."""

import json
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

import busdayaxis
from busdayaxis import bokeh as bbokeh

# Mon 6 Jan 2025 09:00 .. Tue 7 Jan 17:00, bushours 9-17: one business day
# is 8 of 24 hours, so one business hour is 1/24 of a position.
BMAP = busdayaxis.BusdayMap(bushours=(9, 17))
START, END = "2025-01-06 09:00", "2025-01-07 17:00"
# Day ticks at the session open, then every 2 business hours. A tick at
# half a step (1 h) or closer to a day tick is dropped: Mon and Tue 10:00,
# Mon 16:00 (1 h before Tue's day tick). Tue 16:00 stays: no Wed day tick.
HOURS = [0, 3, 5, 8, 11, 13, 15]
LABELS = ["Jan-06", "12:00", "14:00", "Jan-07", "12:00", "14:00", "16:00"]


def test_fixed_ticker_gives_positions_labels_and_offset():
    settings = bbokeh.fixed_ticker(BMAP, START, END)
    pos = np.array(settings["ticker"])
    np.testing.assert_allclose((pos - pos[0]) * 24, HOURS, atol=1e-6)
    assert list(settings["major_label_overrides"]) == settings["ticker"]
    assert list(settings["major_label_overrides"].values()) == LABELS
    assert settings["axis_label"] == "2025-Jan-07"


def test_fixed_ticker_freq_and_fmt():
    settings = bbokeh.fixed_ticker(BMAP, START, END, freq="4h", fmt="%a %H")
    # Mon 16:00 is 1 business hour before Tue's day tick (<= 2 h): dropped.
    assert list(settings["major_label_overrides"].values()) == [
        "Mon 00", "Mon 12", "Tue 00", "Tue 12", "Tue 16",
    ]  # fmt: skip
    assert settings["axis_label"] == ""


def test_xticks_pairs():
    pairs = bbokeh.xticks(BMAP, START, END)
    assert [label for _, label in pairs] == LABELS
    assert [pos for pos, _ in pairs] == bbokeh.fixed_ticker(BMAP, START, END)["ticker"]


def test_fixed_ticker_imports_no_bokeh():
    code = (
        "import sys, busdayaxis; from busdayaxis import bokeh as b;"
        "b.fixed_ticker(busdayaxis.BusdayMap(), '2025-01-06', '2025-01-20');"
        "b.xticks(busdayaxis.BusdayMap(), '2025-01-06', '2025-01-20');"
        "print('bokeh' in sys.modules)"
    )
    out = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    assert out.stdout.strip() == "False"


def test_fixed_ticker_sets_a_bokeh_axis():
    models = pytest.importorskip("bokeh.models")
    axis = models.LinearAxis()
    axis.update(**bbokeh.fixed_ticker(BMAP, START, END))
    assert isinstance(axis.ticker, models.FixedTicker)
    assert [axis.major_label_overrides[t] for t in axis.ticker.ticks] == LABELS
    assert axis.axis_label == "2025-Jan-07"


# ── zoom_ticker ──────────────────────────────────────────────────────────────


def test_levels_hold_every_frequency_within_the_limit():
    levels = bbokeh._levels(BMAP, *bbokeh._range(BMAP, START, END), limit=20)
    got = [(unit, interval, len(pos)) for unit, interval, pos, _ in levels]
    # No year or month starts in two days. Mon 6 Jan 2025 is business day
    # 14,350 after the anchor Mon 5 Jan 1970: a multiple of 2, 5 and 10, not
    # of 20. Hours: 09:00 (the day tick) .. 16:00 on both days; the end, Tue
    # 17:00, is on Tue, so Wed 00:00 at the same position is not a candidate.
    # Ticks at half a step or closer to a day tick are dropped (2 h: 10:00
    # and Mon 16:00; 4 h: Mon 16:00; 6 h and 12 h: 12:00, 3 h from 09:00).
    # 30 minutes: 32 ticks > 20, left out.
    assert got == [
        (2, 1, 2),
        (2, 2, 1),
        (2, 5, 1),
        (2, 10, 1),
        (3, 1, 16),
        (3, 2, 7),
        (3, 3, 6),  # 00:00 (at 09:00), 12:00, 15:00 on both days
        (3, 4, 5),  # 00:00, 12:00, Tue 16:00
        (3, 6, 2),  # 00:00
        (3, 12, 2),
    ]


def _run_js(settings, start, end):
    """Run the ticker and formatter JavaScript in node, as BokehJS calls it."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed: cannot run the ticker's JavaScript")
    ticker, formatter = settings["ticker"], settings["formatter"]
    script = f"""
    const t = {json.dumps(ticker.args)};
    const f = {json.dumps(formatter.args)};
    const major = new Function("cb_data", ...Object.keys(t), {json.dumps(ticker.major_code)});
    const ticks = major({{start: {start}, end: {end}}}, ...Object.values(t));
    const fmt = new Function("tick", "index", "ticks", ...Object.keys(f), {json.dumps(formatter.code)});
    const cache = {{}};
    const labels = ticks.map((x, i) => fmt.call(cache, x, i, ticks, ...Object.values(f)));
    console.log(JSON.stringify({{ticks, labels}}));
    """  # noqa: E501
    out = subprocess.run(
        [node, "-"], input=script, capture_output=True, text=True, check=True
    )
    return json.loads(out.stdout)


@pytest.fixture(scope="module")
def week():
    pytest.importorskip("bokeh")
    # Ticks over four weeks, Mon 6 Jan .. Fri 31 Jan 2025.
    settings = bbokeh.zoom_ticker(BMAP, "2025-01-06 09:00", "2025-01-31 17:00")
    day = 1 / 3  # one business day in positions
    open_mon = BMAP.to_busday(np.datetime64("2025-01-06T09:00"))
    return settings, float(open_mon), day


def test_zoom_ticker_one_day_gives_hours(week):
    settings, mon, day = week
    out = _run_js(settings, mon, mon + day)
    # 8 business hours >= 5: hourly, 9 ticks <= 12: every hour. Tue 00:00 is
    # at Mon 17:00.
    np.testing.assert_allclose((np.array(out["ticks"]) - mon) * 24, range(9))
    assert out["labels"] == [
        "Jan-06", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00",
        "Jan-07",
    ]  # fmt: skip


def test_zoom_ticker_one_week_gives_days(week):
    settings, mon, day = week
    out = _run_js(settings, mon, mon + 5 * day)
    # 6 day ticks, Mon 6 .. Mon 13: 5 days >= 5, 6 ticks <= 11: every day.
    np.testing.assert_allclose((np.array(out["ticks"]) - mon) / day, range(6))
    assert out["labels"] == ["06", "07", "08", "09", "10", "13"]


def test_zoom_ticker_second_week_after_a_pan(week):
    settings, mon, day = week
    out = _run_js(settings, mon + 5 * day, mon + 10 * day)
    np.testing.assert_allclose((np.array(out["ticks"]) - mon) / day, range(5, 11))
    assert out["labels"] == ["13", "14", "15", "16", "17", "20"]


def test_zoom_ticker_four_weeks_gives_two_days(week):
    settings, mon, day = week
    out = _run_js(settings, mon, mon + 19 * day)
    # 20 day ticks > 11; every 2nd business day: 10 ticks.
    np.testing.assert_allclose((np.array(out["ticks"]) - mon) / day, range(0, 20, 2))
    assert out["labels"] == ["06", "08", "10", "14", "16", "20", "22", "24", "28", "30"]


def test_zoom_ticker_axis_label_and_models(week):
    models = pytest.importorskip("bokeh.models")
    settings, _, _ = week
    assert isinstance(settings["ticker"], models.CustomJSTicker)
    assert isinstance(settings["formatter"], models.CustomJSTickFormatter)
    assert settings["axis_label"] == "2025-Jan"


# ── HoloViews and hvPlot ─────────────────────────────────────────────────────


@pytest.fixture
def frame():
    dates = pd.date_range("2025-01-06 09:00", "2025-01-07 16:00", freq="h")
    dates = dates[(dates.hour >= 9) & (dates.hour < 17)]
    return pd.DataFrame(
        {"pos": BMAP.to_busday(dates), "date": dates, "y": np.arange(len(dates))}
    )


def test_hvplot_xticks(frame):
    pytest.importorskip("hvplot.pandas")
    hv = pytest.importorskip("holoviews")
    plot = frame.hvplot.line(x="pos", y="y", hover_cols=["date"]).opts(
        xticks=bbokeh.xticks(BMAP, START, END)
    )
    fig = hv.render(plot, backend="bokeh")
    axis = fig.xaxis[0]
    assert [axis.major_label_overrides[t] for t in axis.ticker.ticks] == LABELS


def test_hvplot_hook_with_zoom_ticker(frame):
    pytest.importorskip("hvplot.pandas")
    hv = pytest.importorskip("holoviews")
    models = pytest.importorskip("bokeh.models")

    def busday_axis(plot, element):
        plot.state.xaxis.update(**bbokeh.zoom_ticker(BMAP, START, END))

    plot = frame.hvplot.line(x="pos", y="y").opts(hooks=[busday_axis])
    fig = hv.render(plot, backend="bokeh")
    assert isinstance(fig.xaxis[0].ticker, models.CustomJSTicker)
    assert fig.xaxis[0].axis_label == "2025-Jan-07"
