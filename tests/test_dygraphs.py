"""dygraphs adapter: `busdayaxis.dygraphs.axis`, its ticker and legend formatter."""

import json
import shutil
import subprocess
import tracemalloc

import numpy as np
import pandas as pd
import pytest

import busdayaxis
from busdayaxis import dygraphs as bdygraphs

NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node is not installed")

BMAP = busdayaxis.BusdayMap(bushours=(9, 17))
# Wed 8 Jan 09:00 .. Tue 14 Jan 17:00, every hour.
DATES = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="h")


def _call(js: str, *args: object, pixels_per_label: int = 60) -> object:
    """Run the JS function *js* in node with *args*; return its JSON result."""
    script = (
        f"var f = ({js});\n"
        f"var opts = function(k) {{ return {pixels_per_label}; }};\n"
        f"var args = {json.dumps(list(args))};\n"
        "if (args.length > 3) args[3] = opts;\n"
        "console.log(JSON.stringify(f.apply(null, args)));\n"
    )
    out = subprocess.run(
        [NODE, "-e", script], capture_output=True, text=True, check=True
    )
    return json.loads(out.stdout)


def _pos(*dates: str) -> list[float]:
    return BMAP.to_busday(np.array(dates, dtype="datetime64[us]")).tolist()


def test_offset_becomes_the_axis_label():
    # Day ticks leave out year and month.
    settings = bdygraphs.axis(BMAP, DATES, freq="D")
    assert settings["label"] == "2025-Jan"
    assert set(settings) == {"ticker", "value_formatter", "label"}


def test_no_label_without_offset():
    settings = bdygraphs.axis(BMAP, DATES, fmt="%d.%m.")
    assert "label" not in settings


def test_empty_dates_raise():
    with pytest.raises(ValueError, match="empty"):
        bdygraphs.axis(BMAP, [])


@needs_node
def test_fixed_freq_ticker_returns_visible_ticks():
    js = bdygraphs.axis(BMAP, DATES, freq="D")["ticker"]
    lo, hi = _pos("2025-01-09 09:00", "2025-01-10 12:00")
    ticks = _call(js, lo, hi, 800, None)
    # Thu and Fri day starts; the day labels, as for the full range.
    assert [t["label"] for t in ticks] == ["09", "10"]
    assert [t["v"] for t in ticks] == pytest.approx(
        _pos("2025-01-09 09:00", "2025-01-10 09:00")
    )


@needs_node
def test_zoom_ticker_picks_the_finest_level_that_fits():
    js = bdygraphs.axis(BMAP, DATES)["ticker"]
    lo, hi = _pos("2025-01-08 09:00", "2025-01-14 17:00")
    # 300 px at 60 px per label: at most 5 ticks. Five business days: days.
    ticks = _call(js, lo, hi, 300, None)
    assert [t["label"] for t in ticks] == ["08", "09", "10", "13", "14"]
    # Thursday 09:00-16:30: 4h gives 09 (day start) and 12:00; 2h adds 14:00
    # (10:00 and 16:00 lie half a step from a day start); hourly gives 8.
    lo, hi = _pos("2025-01-09 09:00", "2025-01-09 16:30")
    ticks = _call(js, lo, hi, 300, None)
    assert [t["label"] for t in ticks] == ["Jan-09", "12:00", "14:00"]


@needs_node
def test_zoom_ticker_labels_the_day_start_at_minute_levels():
    js = bdygraphs.axis(BMAP, DATES)["ticker"]
    # Thursday 09:00-10:15, at most 5 ticks: 15 minutes gives 6, 30 minutes
    # 3. The day start (drawn at 09:00) shows the day, not "00:00".
    lo, hi = _pos("2025-01-09 09:00", "2025-01-09 10:15")
    ticks = _call(js, lo, hi, 300, None)
    assert [t["label"] for t in ticks] == ["Jan-09", "09:30", "10:00"]


@needs_node
def test_zoom_ticker_falls_back_to_the_coarsest_level():
    js = bdygraphs.axis(BMAP, DATES)["ticker"]
    lo, hi = _pos("2025-01-08 09:00", "2025-01-14 17:00")
    # 60 px: one label; even the coarsest level with ticks (days: 5) is too
    # many, but year to week levels have none or one in view.
    ticks = _call(js, lo, hi, 60, None)
    assert len(ticks) == 1


@needs_node
def test_value_formatter_shows_the_real_date():
    dates = pd.to_datetime(["2025-01-10 15:00", "2025-01-10 16:00", "2025-01-13 09:00"])
    js = bdygraphs.axis(BMAP, dates)["value_formatter"]
    x = _pos("2025-01-10 16:00", "2025-01-13 09:00")
    # By row.
    assert _call(js, x[1], None, "price", None, 2) == "2025-01-13 09:00"
    # Without row: the nearest position. Fri 16:00 and Mon 09:00 lie one
    # business hour apart; 20 minutes after 16:00 is nearer to 16:00.
    hour = (x[1] - x[0]) / 1
    assert _call(js, x[0] + hour / 3) == "2025-01-10 16:00"
    assert _call(js, x[0] + 2 * hour / 3) == "2025-01-13 09:00"


def test_chart_renders_the_javascript():
    dygraphs = pytest.importorskip("dygraphs")
    chart = dygraphs.Dygraph(
        {"x": BMAP.to_busday(DATES).tolist(), "price": list(range(len(DATES)))}
    )
    chart.axis("x", **bdygraphs.axis(BMAP, DATES, freq="D"))
    html = chart.to_html()
    assert '"ticker": (function(min, max, pixels, opts)' in html
    assert '"xlabel": "2025-Jan"' in html


def test_axis_ignores_missing_dates():
    dates = pd.date_range("2025-01-06 09:00", periods=50, freq="h").to_numpy().copy()
    dates[3] = np.datetime64("NaT", "ns")
    settings = bdygraphs.axis(BMAP, dates)
    # The legend label of the missing row is empty.
    assert '""' in settings["value_formatter"]


def test_axis_skips_levels_far_too_fine_for_long_data():
    # Three years of 5-minute bars in business hours: about 76,000 points.
    # A 5-minute level would have one tick per point, so it is skipped
    # before it is computed. The coarsest kept level is years.
    dates = pd.date_range("2022-01-03", "2025-01-03", freq="5min")
    dates = dates[(dates.dayofweek < 5) & (dates.hour >= 9) & (dates.hour < 17)]
    tracemalloc.start()
    ticker = bdygraphs.axis(BMAP, dates)["ticker"]
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    # Computing the 5-minute level took about 1.6 GB.
    assert peak < 300e6
    levels = json.loads(ticker.split("var levels = ")[1].split(";\n")[0])
    assert all(len(positions) <= 1000 for positions, _ in levels)
    assert levels[0][1] == ["2022", "2023", "2024", "2025"]
