"""Neutral ticks and labels: `BusdayMap.ticks` and `format_ticks`."""

import datetime as dt
import warnings

import matplotlib.dates as mdates
import numpy as np
import pandas as pd
import pytest

import busdayaxis
from busdayaxis._core import format_ticks, parse_freq


def _d(values):
    return np.array(values, dtype="datetime64[us]")


def _str(dates):
    return [str(d)[:16] for d in dates]


# ── format_ticks against Matplotlib's ConciseDateFormatter ───────────────────

CALENDAR_TICKS = {
    "hours": pd.date_range("2025-01-06 00:00", periods=7, freq="4h"),
    "months": pd.date_range("2025-01-01", periods=12, freq="MS"),
    "years": pd.date_range("2019-01-01", periods=7, freq="YS"),
    "days": pd.date_range("2025-03-01", periods=10, freq="3D"),
    "minutes": pd.date_range("2025-01-06 09:00", periods=7, freq="10min"),
}


@pytest.mark.parametrize("dates", CALENDAR_TICKS.values(), ids=CALENDAR_TICKS.keys())
def test_concise_labels_match_matplotlib_on_calendar_ticks(dates):
    # On plain calendar ticks (each unit starts on a tick), the labels and the
    # offset are Matplotlib's, the reference.
    loc = mdates.AutoDateLocator()
    ref = mdates.ConciseDateFormatter(loc, tz=dt.timezone.utc)
    want = ref.format_ticks(mdates.date2num(dates))
    labels, offset = format_ticks(dates)
    assert labels == want
    assert offset == ref.get_offset()


def test_fmt_gives_strftime_labels_and_no_offset():
    labels, offset = format_ticks(
        _d(["2025-01-06 09:00", "2025-01-07 13:30"]), "%a %H:%M"
    )
    assert labels == ["Mon 09:00", "Tue 13:30"]
    assert offset == ""


def test_first_tick_of_a_new_month_names_month_and_day():
    # Without a calendar, format_ticks cannot know that Mon 3 Feb 2025 is the
    # first business day of February: it names month and day.
    labels, _ = format_ticks(_d(["2025-01-27", "2025-02-03", "2025-02-10"]), level=2)
    assert labels == ["Jan-27", "Feb-03", "10"]


@pytest.mark.parametrize(
    ("freq", "want"),
    [
        ("2h", (3, 2)),
        ("30min", (4, 30)),
        ("D", (2, 1)),
        ("W", (2, 5)),
        ("MS", (1, 1)),
        ("QS", (1, 3)),
        ("YS", (0, 1)),
        ("15s", (5, 15)),
    ],
)
def test_parse_freq(freq, want):
    assert parse_freq(freq) == want


def test_parse_freq_refuses_unknown_units():
    with pytest.raises(ValueError, match="freq"):
        parse_freq("2fortnights")


# ── BusdayMap.ticks ──────────────────────────────────────────────────────────


def test_intraday_ticks_count_business_hours():
    # Mon 08:00 .. Tue 17:00 with bushours 9-17: 1 business day (< 5), 16
    # business hours. Hourly: 16 <= 1 * 11 fails, 16 <= 2 * 11 holds, so a
    # 2 h interval (10, 12, 14, 16), plus each day start at the session open.
    # 10:00 and Mon 16:00 lie one business hour (half a step) from a day
    # start (the session open): dropped, so the labels do not touch.
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    t = bmap.ticks("2025-01-06 08:00", "2025-01-07 17:00")
    assert t.labels == ["Jan-06", "12:00", "14:00", "Jan-07", "12:00", "14:00", "16:00"]
    assert t.offset == "2025-Jan-07"


def test_daily_ticks_are_evenly_spaced_in_business_days():
    # Three weeks Mon-Fri: 14 business days in [Mon 6, Fri 24). 14 > 1 * 10,
    # 14 <= 2 * 10: every 2nd business day, so steps of 2 on the axis.
    bmap = busdayaxis.BusdayMap()
    t = bmap.ticks("2025-01-06", "2025-01-24")
    np.testing.assert_allclose(np.diff(t.positions), 2.0)


def test_month_start_on_an_off_day_moves_to_the_next_business_day():
    # 1 Feb 2025 is a Saturday: the February tick is Mon 3 Feb.
    t = busdayaxis.BusdayMap().ticks("2025-01-01", "2025-12-31")
    assert "2025-02-03T00:00" in _str(t.dates)
    assert t.labels[_str(t.dates).index("2025-02-03T00:00")] == "Feb"


def test_year_ticks():
    t = busdayaxis.BusdayMap().ticks("2020-01-01", "2025-06-30")
    assert t.labels == ["2020", "2021", "2022", "2023", "2024", "2025"]
    assert _str(t.dates)[2] == "2022-01-03T00:00"  # 1 Jan 2022 is a Saturday
    assert t.offset == ""


def test_freq_and_fmt_override_the_choice():
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    t = bmap.ticks("2025-01-06", "2025-01-07 17:00", freq="4h", fmt="%a %H")
    # Mon 16:00 lies 1 business hour before Tue 00:00 (step 4 h): dropped.
    assert t.labels == ["Mon 00", "Mon 12", "Tue 00", "Tue 12", "Tue 16"]


def test_ticks_skip_a_data_gap_and_the_next_day_opens_at_its_first_point():
    stamps = pd.DatetimeIndex(
        [
            *pd.date_range("2025-01-06 09:00", periods=8, freq="h"),
            *pd.date_range("2025-01-08 09:00", periods=8, freq="h"),
        ]
    )
    bmap = busdayaxis.BusdayMap(data=stamps, spacing="equal")
    t = bmap.ticks(stamps[0], stamps[-1])
    assert not any(s.startswith("2025-01-07") for s in _str(t.dates))
    assert t.labels[0] == "Jan-06"
    # The gap keeps one step: Mon 16:00 sits one position before Wed 09:00,
    # half of the 2 h tick step, so it is dropped; 14:00 comes before Jan-08.
    assert t.labels == ["Jan-06", "12:00", "14:00", "Jan-08", "12:00", "14:00", "16:00"]


def test_positions_are_to_busday_of_the_dates():
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    t = bmap.ticks("2025-01-06", "2025-01-10")
    np.testing.assert_array_equal(t.positions, bmap.to_busday(t.dates))


def test_minticks_asks_for_a_finer_frequency():
    # 1 Jan .. 30 Jun 2025: 5 months, so monthly ticks by default. With
    # minticks 50, months (5) are too few; 128 business days are enough:
    # 128 > 10 * 10, 128 <= 20 * 10, so every 20th business day.
    bmap = busdayaxis.BusdayMap()
    assert bmap.ticks("2025-01-01", "2025-06-30").labels[1] == "Feb"
    fine = bmap.ticks("2025-01-01", "2025-06-30", minticks=50)
    np.testing.assert_allclose(np.diff(fine.positions), 20.0)


# ── Matplotlib: BusdayAutoLocator and BusdayConciseFormatter ──────────────────────


def _draw(locator, formatter, **scale_kwargs):
    import matplotlib.pyplot as plt

    dates = pd.date_range("2025-01-06 09:00", "2025-01-08 16:45", freq="15min")
    fig, ax = plt.subplots()
    ax.plot(dates, np.arange(len(dates)))
    ax.set_xscale("busday", **scale_kwargs)
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(formatter)
    fig.canvas.draw()
    labels = [t.get_text() for t in ax.get_xticklabels()]
    offset = ax.xaxis.get_offset_text().get_text()
    view = mdates.num2date(ax.get_xlim(), tz=dt.timezone.utc)
    scale = ax.xaxis._scale
    plt.close(fig)
    return labels, offset, [v.replace(tzinfo=None) for v in view], scale


def test_matplotlib_pair_shows_the_core_ticks():
    labels, offset, view, scale = _draw(
        busdayaxis.BusdayAutoLocator(),
        busdayaxis.BusdayConciseFormatter(),
        bushours=(9, 17),
    )
    want = scale.busday_map.ticks(*view)
    assert labels == want.labels
    assert offset == want.offset
    assert "Jan-07" in labels


def test_matplotlib_formatter_with_fmt():
    labels, offset, _, _ = _draw(
        busdayaxis.BusdayAutoLocator(freq="D"),
        busdayaxis.BusdayConciseFormatter("%a"),
        bushours=(9, 17),
    )
    assert labels[:3] == ["Mon", "Tue", "Wed"]
    assert offset == ""


def test_matplotlib_locator_needs_a_busday_axis():
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots()
    ax.plot(pd.date_range("2025-01-06", periods=3), [1, 2, 3])
    ax.xaxis.set_major_locator(busdayaxis.BusdayAutoLocator())
    with pytest.raises(ValueError, match="busday"):
        fig.canvas.draw()
    plt.close(fig)


def test_weekly_ticks_start_each_week_despite_holidays():
    # Mon 20 Jan 2025 is a holiday: that week starts on Tue 21. Counting every
    # 5th business day instead would shift all later ticks to Tuesdays.
    bmap = busdayaxis.BusdayMap(holidays=["2025-01-20"])
    t = bmap.ticks("2025-01-06", "2025-02-07", freq="W", fmt="%a %d")
    assert t.labels == ["Mon 06", "Mon 13", "Tue 21", "Mon 27", "Mon 03"]
    # A view that starts mid-week has no tick until the next week starts.
    t = bmap.ticks("2025-01-08", "2025-02-07", freq="W", fmt="%a %d")
    assert t.labels == ["Mon 13", "Tue 21", "Mon 27", "Mon 03"]


def test_day_start_at_minute_level_names_the_day():
    # 09:00-12:00, 30-minute ticks: the day start sits at the 09:00 open and
    # must name the day, not show "00:00".
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    t = bmap.ticks("2025-01-09 09:00", "2025-01-09 12:00")
    assert t.labels == ["Jan-09", "09:30", "10:00", "10:30", "11:00", "11:30", "12:00"]


def test_weekly_ticks_on_a_seven_day_week_fall_on_mondays():
    # Every day is a business day: a week is 7 of them. 2025-01-01 is a
    # Wednesday, so the first week start is Mon 6 January, the last Mon 31
    # March: 13 Mondays.
    bmap = busdayaxis.BusdayMap(weekmask="1111111")
    t = bmap.ticks("2025-01-01", "2025-03-31", freq="W", fmt="%a %d")
    assert t.labels == [
        "Mon 06", "Mon 13", "Mon 20", "Mon 27", "Mon 03", "Mon 10", "Mon 17",
        "Mon 24", "Mon 03", "Mon 10", "Mon 17", "Mon 24", "Mon 31",
    ]  # fmt: skip


def test_one_intraday_tick_per_day_is_kept_on_every_day():
    # Sessions 09:00-12:00 and 13:30-17:00, holiday Mon 20 January: one tick
    # at 15:00 each day, two business hours before the close, so every day
    # gets it, not only the last.
    bmap = busdayaxis.BusdayMap(bushours=[(9, 12), (13.5, 17)], holidays=["2025-01-20"])
    t = bmap.ticks("2025-01-16 09:00", "2025-01-22 17:00")
    assert t.labels == [
        "Jan-16", "15:00", "Jan-17", "15:00", "Jan-21", "15:00", "Jan-22", "15:00",
    ]  # fmt: skip


@pytest.mark.parametrize(
    "values",
    [
        pd.DatetimeIndex(["2025-01-06 09:00"]).tz_localize("America/New_York"),
        pd.Series(pd.DatetimeIndex(["2025-01-06 09:00"])).dt.tz_localize(
            "America/New_York"
        ),
        pd.Timestamp("2025-01-06 09:00", tz="America/New_York"),
        [dt.datetime(2025, 1, 6, 9, tzinfo=dt.timezone(dt.timedelta(hours=-5)))],
    ],
)
def test_time_zone_aware_input_is_read_in_utc_with_a_warning(values):
    # 09:00 in New York (UTC-5 in January) is 14:00 UTC, as Matplotlib reads it.
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    with pytest.warns(UserWarning, match="in UTC"):
        pos = bmap.to_busday(values)
    expected = bmap.to_busday(_d(["2025-01-06T14:00"]))
    np.testing.assert_allclose(np.ravel(pos), expected)


def test_naive_input_gives_no_time_zone_warning():
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        bmap.to_busday(pd.DatetimeIndex(["2025-01-06 09:00"]))
        bmap.to_busday([dt.datetime(2025, 1, 6, 9)])


def test_month_name_only_on_a_tick_that_opens_the_month():
    # Ticks every 20 business days, 1 Jan .. 31 May 2025: 20 Jan, 17 Feb,
    # 17 Mar, 14 Apr, 12 May. None opens its month, so a bare "Feb" would
    # read as 1 Feb: each gets month and day; the first names January.
    t = busdayaxis.BusdayMap().ticks("2025-01-01", "2025-05-31")
    assert [d[:10] for d in _str(t.dates)] == [
        "2025-01-20",
        "2025-02-17",
        "2025-03-17",
        "2025-04-14",
        "2025-05-12",
    ]
    assert t.labels == ["Jan-20", "Feb-17", "Mar-17", "Apr-14", "May-12"]


def test_first_business_day_of_a_month_gets_the_month_name():
    # Weekly ticks on Mondays; Mon 3 Feb 2025 is the first business day of
    # February (1 Feb is a Saturday), so it opens the month.
    labels, _ = format_ticks(
        _d(["2025-01-27", "2025-02-03", "2025-02-10"]),
        level=2,
        starts=np.array([False, True, False]),
    )
    assert labels == ["Jan-27", "Feb", "10"]
