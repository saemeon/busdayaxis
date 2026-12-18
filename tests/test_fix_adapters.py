"""Regressions of the adapters found in the 0.4.0 review."""

import json

import numpy as np
import pytest

import busdayaxis
from busdayaxis import bokeh as bbokeh
from busdayaxis import dygraphs as bdygraphs
from busdayaxis import echarts as becharts
from busdayaxis import highcharts as bhighcharts
from busdayaxis import plotly as bplotly


def test_bokeh_levels_step_whole_weeks_of_a_seven_day_week():
    # With all 7 days on, a week is 7 business days: the core's day steps
    # of 5, 10 and 20 become 7, 14 and 28.
    bmap = busdayaxis.BusdayMap(weekmask="1111111")
    lo, hi = np.datetime64("2025-01-01"), np.datetime64("2025-06-30")
    levels = bbokeh._levels(bmap, lo, hi, limit=2000)
    days = [interval for unit, interval, _, _ in levels if unit == 2]
    assert days == [1, 2, 7, 14, 28]
    # The 7-day level holds the ticks of the core at that frequency.
    seven = next(pos for unit, n, pos, _ in levels if (unit, n) == (2, 7))
    np.testing.assert_allclose(seven, bmap.ticks(lo, hi, freq="7D").positions)


def test_dygraphs_axis_refuses_numbers():
    # Epoch milliseconds of 6 and 7 Jan 2025: read as microseconds, they
    # would be dates in January 1970.
    bmap = busdayaxis.BusdayMap()
    with pytest.raises(TypeError, match="not numbers"):
        bdygraphs.axis(bmap, [1736150400000, 1736236800000])


def test_highcharts_to_ms_gives_none_for_nat():
    # 2025-01-06 is 20094 days after 1970-01-01: 20094 * 86_400_000 ms.
    ms = bhighcharts.to_ms(["2025-01-06", "NaT"])
    assert ms == [20094 * 86_400_000, None]
    assert json.dumps(ms) == "[1736121600000, null]"


def test_plotly_zoom_ticks_escapes_a_closing_script_tag():
    bmap = busdayaxis.BusdayMap()
    script = bplotly.zoom_ticks(bmap, "2025-01-06", "2025-01-31", title="a</script><b>")
    assert "</script>" not in script
    # JavaScript reads "<\/" in a string as "</".
    assert '"title":"a<\\/script><b>"' in script
    assert json.loads('"a<\\/script><b>"') == "a</script><b>"


def test_echarts_break_bounds_keep_milliseconds():
    # The session opens 0.5 s after 09:00 (9 + 1/7200 hours) and closes at
    # 17:00: the break from Monday's close ends at Tuesday 09:00:00.500.
    bmap = busdayaxis.BusdayMap(bushours=(9 + 1 / 7200, 17))
    bounds = becharts.breaks(bmap, "2025-01-06 12:00", "2025-01-07 12:00")
    gap = next(b for b in bounds if b["start"] == "2025-01-06 17:00:00")
    assert gap["end"] == "2025-01-07 09:00:00.500"
