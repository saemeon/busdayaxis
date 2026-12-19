"""Regressions of the core (`busdayaxis._core`) found in the 0.4.0 review."""

import datetime as dt
import time

import numpy as np
import pandas as pd
import pytest

import busdayaxis
from busdayaxis._core import business_mask, parse_freq, to_datetime64


def _d(values):
    return np.array(values, dtype="datetime64[us]")


# ── Session close and next open share one business time ─────────────────────


def test_close_and_next_open_are_equal():
    # Mon 17:00 and Tue 09:00 are the same business time, to the bit.
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    days = pd.bdate_range("2020-01-01", "2025-12-31")
    close = bmap.to_busday(days[:-1] + pd.Timedelta(hours=17))
    opening = bmap.to_busday(days[1:] + pd.Timedelta(hours=9))
    assert np.array_equal(close, opening)


def test_busday_position_is_exact():
    # 14088 business days from 1970-01-01 to 2024-01-02, each 8 h = 1/3 day.
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    assert bmap.to_busday("2024-01-02") == 4696.0


def test_equal_spacing_keeps_order_with_bushours():
    # Hourly data 09:00-17:00: each business hour is one step of 1/24.
    d = pd.date_range("2025-01-06 09:00", "2025-01-08 17:00", freq="h")
    d = d[(d.hour >= 9) & (d.hour <= 17)]
    bmap = busdayaxis.BusdayMap(bushours=(9, 17), data=d, spacing="equal")
    p = bmap.to_busday(
        ["2025-01-06 16:00", "2025-01-06 17:00", "2025-01-07 09:00", "2025-01-07 10:00"]
    )
    np.testing.assert_allclose(p - p[0], [0, 1 / 24, 1 / 24, 2 / 24], atol=1e-12)
    assert np.all(np.diff(bmap.to_busday(d)) >= 0)


def test_gap_limit_with_points_at_open_and_close():
    # One point at the open and one at the close of each business day, with
    # three weeks without data: 20 days (21 distinct points), then 10 days
    # (11 distinct points); one data gap.
    first = pd.bdate_range("2025-01-06", "2025-01-31")
    second = pd.bdate_range("2025-02-24", "2025-03-07")
    days = first.append(second)
    d = (days + pd.Timedelta(hours=9)).append(days + pd.Timedelta(hours=17))
    bmap = busdayaxis.BusdayMap(bushours=(9, 17), data=d.sort_values())
    assert len(bmap._knots.u) == 32
    assert int(bmap._knots.gap.sum()) == 1


# ── Holidays are calendar dates ─────────────────────────────────────────────


@pytest.mark.parametrize(
    "holidays",
    [
        pd.DatetimeIndex(["2025-01-01"]).tz_localize("Europe/Zurich"),
        [pd.Timestamp("2025-01-01", tz="Europe/Zurich")],
        [dt.datetime(2025, 1, 1, tzinfo=dt.timezone(dt.timedelta(hours=1)))],
    ],
    ids=["DatetimeIndex", "Timestamp", "datetime"],
)
def test_tz_aware_holiday_keeps_its_date(holidays):
    bmap = busdayaxis.BusdayMap(bushours=(9, 17), holidays=holidays)
    p = bmap.to_busday(
        ["2024-12-31 09:00", "2025-01-01 09:00", "2025-01-01 17:00", "2025-01-02 09:00"]
    )
    # 31 Dec is open (1/3 wide), 1 Jan is closed (no width).
    np.testing.assert_allclose(np.diff(p), [1 / 3, 0, 0], atol=1e-12)


# ── business_mask at the session edges ──────────────────────────────────────


def test_business_mask_edges_for_every_five_minute_open():
    # The open is inside business hours, the close (one hour later) outside.
    wrong = []
    for minute in range(0, 23 * 60, 5):
        s = dt.time(minute // 60, minute % 60)
        e = dt.time(minute // 60 + 1, minute % 60)
        hours = dict.fromkeys(range(5), (s, e))
        bushours = busdayaxis.BusdayMap(bushours=hours)._bushours
        day = np.datetime64("2025-01-06", "us")  # Monday
        dates = day + np.array([minute, minute + 60], dtype="timedelta64[m]")
        got = business_mask(
            dates, bushours, {"weekmask": "1111100"}, keep_midnight=False
        )
        if got.tolist() != [True, False]:
            wrong.append(s)
    assert wrong == []


# ── BusdayMap.gaps follows the range rule ───────────────────────────────────


def test_gaps_in_either_order():
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    forward = bmap.gaps("2025-03-03", "2025-03-10")
    assert len(forward) == 5  # closes Mon to Fri
    np.testing.assert_array_equal(bmap.gaps("2025-03-10", "2025-03-03"), forward)


def test_gaps_of_a_dates_array():
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    dates = _d(["2025-03-05", "2025-03-03", "2025-03-10"])
    np.testing.assert_array_equal(
        bmap.gaps(dates), bmap.gaps("2025-03-03", "2025-03-10")
    )


def test_gaps_refuse_numbers():
    with pytest.raises(TypeError, match="not numbers"):
        busdayaxis.BusdayMap().gaps(0, 10**12)


# ── Range: an empty list is no range ────────────────────────────────────────


def test_empty_dates_give_the_range_error():
    with pytest.raises(ValueError, match="Pass the range"):
        busdayaxis.BusdayMap().ticks([])


# ── Explicit freq: cap and checks ───────────────────────────────────────────


def test_explicit_freq_with_too_many_ticks_raises():
    # January 2024: 22 business days of 86 400 s.
    t0 = time.perf_counter()
    with pytest.raises(ValueError, match="1900800"):
        busdayaxis.BusdayMap().ticks("2024-01-01", "2024-01-31", freq="1s")
    assert time.perf_counter() - t0 < 1


def test_explicit_freq_below_the_cap_works():
    # January 2024 with (9, 17): 22 days of 8 h.
    ticks = busdayaxis.BusdayMap(bushours=(9, 17)).ticks(
        "2024-01-01", "2024-01-31", freq="1h"
    )
    assert 150 < len(ticks.dates) < 200


def test_zero_freq_raises_valueerror():
    with pytest.raises(ValueError, match="freq"):
        parse_freq("0h")
    with pytest.raises(ValueError, match="freq"):
        busdayaxis.BusdayMap().ticks("2025-01-06", "2025-01-07", freq="0h")


# ── Sub-second ticks ────────────────────────────────────────────────────────


def test_subsecond_view_gets_millisecond_ticks():
    # 400 ms: 50 ms steps give 9 ticks (at most 11).
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    ticks = bmap.ticks("2025-01-06 10:00:00", "2025-01-06 10:00:00.400")
    want = ["10:00", *(f"00.{n:02d}" for n in range(5, 41, 5))]
    assert ticks.labels == want
    assert ticks.offset == "2025-Jan-06 10:00"


def test_millisecond_freq_parses():
    assert parse_freq("100ms") == (6, 100)
    ticks = busdayaxis.BusdayMap().ticks(
        "2025-01-06 10:00:00", "2025-01-06 10:00:00.300", freq="100ms"
    )
    assert ticks.labels == ["10:00", "00.1", "00.2", "00.3"]


# ── NaT in object input ─────────────────────────────────────────────────────


@pytest.mark.parametrize("missing", [pd.NaT, None, np.datetime64("NaT")])
def test_list_with_nat(missing):
    got = to_datetime64([pd.Timestamp("2025-01-06"), missing])
    assert got[0] == np.datetime64("2025-01-06")
    assert np.isnat(got[1])
    p = busdayaxis.BusdayMap().to_busday([pd.Timestamp("2025-01-06"), missing])
    assert np.isnan(p[1])


# ── Ticks fields in the docstring ───────────────────────────────────────────


def test_ticks_docstring_names_the_fields():
    doc = busdayaxis.BusdayMap.ticks.__doc__
    returns = doc[doc.index("Returns") : doc.index("Raises")]
    for field in ("dates", "positions", "labels", "offset"):
        assert f"``{field}``" in returns


def test_locator_with_a_freq_falls_back_when_zoomed_out_too_far():
    # 1-second ticks over a month are about 1.9 million: the locator must
    # still give ticks (the automatic ones), not stop the figure from drawing.
    pytest.importorskip("matplotlib")
    import matplotlib.pyplot as plt

    from busdayaxis import BusdayAutoLocator

    fig, ax = plt.subplots()
    ax.plot(np.array(["2025-01-01", "2025-02-01"], dtype="datetime64[D]"), [0, 1])
    ax.set_xscale("busday", bushours=(9, 17))
    ax.xaxis.set_major_locator(BusdayAutoLocator(freq="1s"))
    fig.canvas.draw()
    ticks = ax.xaxis.get_major_locator()()
    plt.close(fig)
    assert 2 <= len(ticks) <= 20
