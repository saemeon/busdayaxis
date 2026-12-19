"""Regressions of the review nits before 0.4.0: the adapters and the core."""

import json
import re

import numpy as np
import pytest

import busdayaxis
from busdayaxis import _core
from busdayaxis import dygraphs as bdygraphs
from busdayaxis import plotly as bplotly
from busdayaxis import plotnine as bplotnine

D64 = "datetime64[us]"


def test_dygraphs_numbers_error_names_dates():
    bmap = busdayaxis.BusdayMap()
    with pytest.raises(TypeError, match=r"^dates must be dates, not numbers"):
        bdygraphs.axis(bmap, [1736150400000, 1736236800000])


def test_zoom_levels_drop_a_frequency_by_its_estimate():
    # Mon 6 Jan to Fri 31 Jan 2025, Mon-Fri, 24 h: 0 years, 0 months,
    # 19 business days before the last day, 19 * 24 = 456 hours. With a
    # limit of 10: days 19/1 > 10 go, 19/2 = 9.5 stays; hours 456/12 = 38
    # and finer go; years and months (0 ticks estimated) stay.
    bmap = busdayaxis.BusdayMap()
    lo, hi = np.datetime64("2025-01-06", "us"), np.datetime64("2025-01-31", "us")
    got = [(unit, n) for unit, n, _ in _core._zoom_levels(bmap, lo, hi, 10)]
    years = [(_core.YEARLY, n) for n in _core._INTERVALS[_core.YEARLY]]
    months = [(_core.MONTHLY, n) for n in _core._INTERVALS[_core.MONTHLY]]
    days = [(_core.DAILY, n) for n in (2, 5, 10, 20)]
    assert got == years + months + days


def _dygraphs_levels(settings: dict) -> list:
    text = re.search(r"var levels = (.*?);\n", settings["ticker"], re.S).group(1)
    return json.loads(text)


def test_dygraphs_drops_a_level_by_its_estimate_not_its_ticks():
    # Data mode, daily data in the weeks of 6 and 27 Jan 2025 only. The day
    # level counts 19 business days (estimate > limit 15), but has only 10
    # ticks: the days in the gap move to Mon 27 Jan. The one rule drops it,
    # as Bokeh does. The week level (19 / 5 = 3.8) keeps Mon 6 and Mon 27.
    dates = np.concatenate(
        (
            np.arange("2025-01-06", "2025-01-11", dtype="datetime64[D]"),
            np.arange("2025-01-27", "2025-02-01", dtype="datetime64[D]"),
        )
    ).astype(D64)
    bmap = busdayaxis.BusdayMap(data=dates)
    levels = _dygraphs_levels(bdygraphs.axis(bmap, dates, limit=15))
    assert len(levels) == 1
    np.testing.assert_allclose(
        levels[0][0], bmap.to_busday(np.array(["2025-01-06", "2025-01-27"], D64))
    )


def test_adapters_use_the_core_names():
    # Nit 15 and 16: no copies of core tables, no alias of the property.
    assert not hasattr(bplotly, "_MAXTICKS_BY_UNIT")
    assert not hasattr(bplotnine, "_US_PER_DAY")
    assert not hasattr(bplotnine, "_to_naive")
    assert not hasattr(busdayaxis.BusdayMap, "_weekmask")
    script = bplotly.zoom_ticks(busdayaxis.BusdayMap(), "2025-01-06", "2025-01-31")
    assert '"most":[11,12,11,12,11,11]' in script


def test_ticks_clip_minticks_to_maxticks():
    # Mon 6 to Thu 9 Jan 2025: 3 business days. With maxticks=3, minticks
    # (5) becomes 3, so days are the unit; 3 <= 2 * (3 - 1) gives a 2-day
    # step: 2 ticks at 00:00, not 7 ticks every 12 hours.
    bmap = busdayaxis.BusdayMap()
    ticks = bmap.ticks("2025-01-06", "2025-01-09", maxticks=3)
    assert 1 <= len(ticks.dates) <= 3
    assert np.all(ticks.dates == ticks.dates.astype("datetime64[D]"))
    lo, hi = np.datetime64("2025-01-06", "us"), np.datetime64("2025-01-09", "us")
    assert bmap._freq(lo, hi, None, 5, 3) == (_core.DAILY, 2)


def test_plotly_hour_break_after_a_close_at_midnight():
    # A close at 24:00 starts its break 1 ms after midnight. plotly.js
    # disables an hour break with a bound above 24 (checked in a browser,
    # plotly.js of plotly 7.2): [24 + 1 ms, 9] cut out nothing.
    bmap = busdayaxis.BusdayMap(bushours=(9, 24), weekmask="1111111")
    breaks = bplotly.rangebreaks(bmap)
    assert breaks == [{"pattern": "hour", "bounds": [1 / 3_600_000, 9.0]}]
