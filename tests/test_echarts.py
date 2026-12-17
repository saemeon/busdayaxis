"""ECharts adapter: `busdayaxis.echarts.breaks` and `axis`."""

import json
import shutil
import subprocess

import numpy as np
import pandas as pd
import pytest

import busdayaxis
from busdayaxis import echarts as becharts

# Thu 16 .. Wed 22 Jan 2025; Mon 20 Jan is a holiday. Sessions 09:30-12:00
# and 13:30-17:00: a lunch break and a half-hour open.
LUNCH = {"bushours": [(9.5, 12), (13.5, 17)], "holidays": ["2025-01-20"]}


def _pairs(breaks):
    assert all(b["gap"] == 0 for b in breaks)
    return [[b["start"], b["end"]] for b in breaks]


# ── breaks ───────────────────────────────────────────────────────────────────


def test_lunch_weekend_and_holiday_give_disjoint_breaks():
    # Fri 17 Jan 10:00 .. Tue 21 Jan 16:00: Friday's lunch, then Fri 17:00 ..
    # Tue 09:30 in one break (night, weekend, holiday Monday, night), then
    # Tuesday's lunch. The nights before and after the range are left out.
    breaks = becharts.breaks(
        busdayaxis.BusdayMap(**LUNCH), "2025-01-17 10:00", "2025-01-21 16:00"
    )
    assert _pairs(breaks) == [
        ["2025-01-17 12:00:00", "2025-01-17 13:30:00"],
        ["2025-01-17 17:00:00", "2025-01-21 09:30:00"],
        ["2025-01-21 12:00:00", "2025-01-21 13:30:00"],
    ]


def test_breaks_in_epoch_milliseconds():
    # Fri 3 Jan 12:00 .. Mon 6 Jan 12:00, all-day sessions: the weekend,
    # Sat 4 Jan 00:00 UTC = 1735948800000 to Mon 6 Jan 00:00 = 1736121600000.
    breaks = becharts.breaks(
        busdayaxis.BusdayMap(), "2025-01-03 12:00", "2025-01-06 12:00", epoch_ms=True
    )
    assert _pairs(breaks) == [[1735948800000, 1736121600000]]


def test_data_gap_keeps_one_typical_step():
    # Hourly 09:00-16:00 on Mon 6 and Wed 8 Jan. The gap keeps one step (1 h),
    # half an hour next to each data point: Mon 16:30 .. Wed 08:30 is cut out.
    # The range defaults to the first and last data point.
    stamps = pd.DatetimeIndex(
        [
            *pd.date_range("2025-01-06 09:00", periods=8, freq="h"),
            *pd.date_range("2025-01-08 09:00", periods=8, freq="h"),
        ]
    )
    breaks = becharts.breaks(busdayaxis.BusdayMap(data=stamps))
    assert _pairs(breaks) == [["2025-01-06 16:30:00", "2025-01-08 08:30:00"]]


@pytest.mark.parametrize(
    "kwargs",
    [
        LUNCH,
        {"bushours": {"Mon": (9, 12), "Tue": (8, 18), "Fri": (9.5, 17)}},
        {"bushours": [(9, 12), (13, 17)], "holidays": ["2025-01-08", "2025-01-24"]},
    ],
)
def test_breaks_cut_out_exactly_the_collapsed_time(kwargs):
    # A time is inside a break if and only if the map collapses it: its
    # business time does not change just after it. Breaks are sorted and
    # never overlap or touch.
    bmap = busdayaxis.BusdayMap(**kwargs)
    lo, hi = np.datetime64("2025-01-03T13:00"), np.datetime64("2025-01-28T11:00")
    breaks = np.array(_pairs(becharts.breaks(bmap, lo, hi)), dtype="datetime64[s]")
    assert np.all(breaks[:, 1] > breaks[:, 0])
    assert np.all(breaks[1:, 0] > breaks[:-1, 1])
    t = np.arange(lo, hi, np.timedelta64(10, "m")).astype("datetime64[s]")
    inside = np.any((t[:, None] >= breaks[:, 0]) & (t[:, None] < breaks[:, 1]), axis=1)
    flat = bmap.to_busday(t + np.timedelta64(1, "m")) == bmap.to_busday(t)
    np.testing.assert_array_equal(inside, flat)


def test_a_year_of_intraday_breaks():
    # 2025, Mon-Fri 09:00-12:00 and 13:00-17:00, two holidays (Fri 18 Apr,
    # Thu 25 Dec): 2025 has 261 weekdays (52 weeks and Wed 1 Jan), so 259
    # business days, 259 lunch breaks and 258 breaks
    # between sessions on consecutive business days (nights, weekends and
    # holidays merged).
    bmap = busdayaxis.BusdayMap(
        bushours=[(9, 12), (13, 17)], holidays=["2025-04-18", "2025-12-25"]
    )
    breaks = becharts.breaks(bmap, "2025-01-01 09:00", "2025-12-31 17:00")
    days = np.busday_count(
        "2025-01-01", "2026-01-01", holidays=["2025-04-18", "2025-12-25"]
    )
    assert days == 259
    assert len(breaks) == 517


def test_breaks_need_a_range():
    with pytest.raises(ValueError, match="start and end"):
        becharts.breaks(busdayaxis.BusdayMap(bushours=(9, 17)))


def test_equal_spacing_has_no_breaks():
    stamps = pd.date_range("2025-01-06", periods=5, freq="D")
    with pytest.raises(ValueError, match="spacing='equal'"):
        becharts.breaks(busdayaxis.BusdayMap(data=stamps, spacing="equal"))


# ── axis ─────────────────────────────────────────────────────────────────────


def test_axis_ticks_sit_at_the_session_open():
    # Daily ticks over Thu 16 .. Wed 22 Jan: the business days 16, 17, 21 and
    # 22 (weekend and holiday left out), each at its 09:30 open.
    bmap = busdayaxis.BusdayMap(**LUNCH)
    settings = becharts.axis(
        bmap, "2025-01-16 09:30", "2025-01-22 17:00", freq="D", fmt="%d %b"
    )
    values = [
        "2025-01-16 09:30:00",
        "2025-01-17 09:30:00",
        "2025-01-21 09:30:00",
        "2025-01-22 09:30:00",
    ]
    assert settings["type"] == "time"
    assert settings["axisTick"] == {"customValues": values}
    assert settings["axisLabel"]["customValues"] == values
    assert settings["breakArea"] == {"show": False}
    assert settings["breaks"] == becharts.breaks(
        bmap, "2025-01-16 09:30", "2025-01-22 17:00"
    )


def test_axis_offset_text_is_the_axis_name():
    settings = becharts.axis(
        busdayaxis.BusdayMap(bushours=(9, 17)), "2025-01-06 09:00", "2025-01-17 16:00"
    )
    assert settings["name"] == "2025-Jan"
    assert settings["nameLocation"] == "middle"


def test_axis_wraps_the_formatter():
    settings = becharts.axis(
        busdayaxis.BusdayMap(**LUNCH),
        "2025-01-16 09:30",
        "2025-01-22 17:00",
        js_code=lambda source: ("js", source),
    )
    kind, source = settings["axisLabel"]["formatter"]
    assert kind == "js"
    assert source.startswith("function")


def test_formatter_source_has_no_double_quote_or_backslash():
    # pyecharts escapes both when it embeds the source in its page.
    settings = becharts.axis(
        busdayaxis.BusdayMap(**LUNCH),
        "2025-01-16 09:30",
        "2025-01-22 17:00",
        freq="D",
        fmt='%d "%b" \\',
    )
    source = settings["axisLabel"]["formatter"]
    assert '"' not in source
    assert "\\" not in source


def _run_formatter(source, values, tz):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed: cannot run the JavaScript formatter")
    script = f"var f = {source}; console.log(JSON.stringify({values}.map(f)));"
    result = subprocess.run(
        [node, "-e", script],
        capture_output=True,
        text=True,
        check=True,
        env={"TZ": tz},
    )
    return json.loads(result.stdout)


@pytest.mark.parametrize("tz", ["UTC", "America/New_York", "Asia/Tokyo"])
def test_formatter_labels_local_date_strings(tz):
    # ECharts reads the tick strings in the browser's time zone and hands the
    # formatter epoch milliseconds; the formatter must find the label in any
    # time zone. A value that is not a tick gets no label.
    settings = becharts.axis(
        busdayaxis.BusdayMap(**LUNCH),
        "2025-01-16 09:30",
        "2025-01-22 17:00",
        freq="D",
        fmt='%d "%b"',
    )
    values = settings["axisLabel"]["customValues"] + ["2025-01-16 10:00:00"]
    ms = (
        "["
        + ", ".join(f"new Date('{v.replace(' ', 'T')}').getTime()" for v in values)
        + "]"
    )
    labels = _run_formatter(settings["axisLabel"]["formatter"], ms, tz)
    assert labels == ['16 "Jan"', '17 "Jan"', '21 "Jan"', '22 "Jan"', ""]


def test_formatter_labels_epoch_milliseconds():
    # Mon 6 Jan 2025 00:00 UTC = 1736121600000; 09:00 is 32400000 ms later.
    settings = becharts.axis(
        busdayaxis.BusdayMap(bushours=(9, 17)),
        "2025-01-06 09:00",
        "2025-01-07 16:00",
        freq="D",
        fmt="%d %b",
        epoch_ms=True,
    )
    values = settings["axisLabel"]["customValues"]
    assert values == [1736154000000, 1736240400000]
    labels = _run_formatter(
        settings["axisLabel"]["formatter"], json.dumps(values), "UTC"
    )
    assert labels == ["06 Jan", "07 Jan"]


def test_pyecharts_accepts_the_axis():
    pytest.importorskip("pyecharts")
    from pyecharts.charts import Line
    from pyecharts.commons.utils import JsCode

    bmap = busdayaxis.BusdayMap(**LUNCH)
    stamps = pd.date_range("2025-01-16 09:30", "2025-01-22 17:00", freq="30min")
    stamps = stamps[bmap.from_busday(bmap.to_busday(stamps)) == stamps]
    chart = (
        Line()
        .add_xaxis([t.strftime("%Y-%m-%d %H:%M:%S") for t in stamps])
        .add_yaxis("price", list(range(len(stamps))))
        .set_global_opts(
            xaxis_opts=becharts.axis(bmap, stamps[0], stamps[-1], js_code=JsCode)
        )
    )
    dumped = chart.dump_options()
    assert '"breaks": [' in dumped
    assert '"formatter": function (value)' in dumped
    assert '"start": "2025-01-16 12:00:00"' in dumped


def test_pyecharts_axis_break_opts_accept_the_breaks():
    pytest.importorskip("pyecharts")
    from pyecharts import options as opts

    breaks = becharts.breaks(
        busdayaxis.BusdayMap(**LUNCH), "2025-01-17 10:00", "2025-01-21 16:00"
    )
    axis = opts.AxisOpts(
        type_="time", axisbreaks_opts=[opts.AxisBreakOpts(**b) for b in breaks]
    )
    dumped = [
        {k: v for k, v in b.opts.items() if v is not None} for b in axis.opts["breaks"]
    ]
    assert dumped == breaks


def test_echarts_adapter_does_not_import_echarts():
    import ast
    from pathlib import Path

    tree = ast.parse(Path(becharts.__file__).read_text())
    names = {
        (n.module or "").split(".")[0]
        if isinstance(n, ast.ImportFrom)
        else a.name.split(".")[0]
        for n in ast.walk(tree)
        if isinstance(n, ast.Import | ast.ImportFrom)
        for a in n.names
    }
    assert "pyecharts" not in names
    assert "matplotlib" not in names


def test_epoch_ms_reads_numbers_as_milliseconds():
    # Regression: numbers were read as microseconds, so the breaks of
    # Fri 3 Jan 09:00 to Mon 6 Jan 17:00 UTC (in ms) landed in January 1970.
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    got = becharts.breaks(bmap, 1735894800000, 1736182800000, epoch_ms=True)
    want = becharts.breaks(bmap, "2025-01-03 09:00", "2025-01-06 17:00", epoch_ms=True)
    assert got == want
    # Fri 17:00 to Mon 09:00, by hand.
    assert got == [{"start": 1735923600000, "end": 1736154000000, "gap": 0}]


def test_numbers_without_epoch_ms_raise():
    with pytest.raises(TypeError, match="not numbers"):
        becharts.breaks(
            busdayaxis.BusdayMap(bushours=(9, 17)), 1735894800000, 1736182800000
        )
