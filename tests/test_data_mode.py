"""Data mode of the busday scale (``data=``, ``spacing=``, ``maxgap=``).

Expected axis widths are worked out by hand in hours: the transform maps to
days, so tests compare ``np.diff(v) * 24``.
"""

import datetime as dt

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import busdayaxis
from busdayaxis._data import collect_values

HOUR = 1 / 24


def _hours_between(scale, stamps):
    """Return the axis widths between neighbouring *stamps*, in hours."""
    v = scale.get_transform().transform(mdates.date2num(pd.DatetimeIndex(stamps)))
    return np.diff(v) * 24


def _two_sessions(first="2025-01-06", second="2025-01-07"):
    """Hourly points 09:00..16:00 on two days (Mon 6 and Tue 7 Jan 2025)."""
    return pd.DatetimeIndex(
        [
            *pd.date_range(f"{first} 09:00", periods=8, freq="h"),
            *pd.date_range(f"{second} 09:00", periods=8, freq="h"),
        ]
    )


def _to_dt(nums):
    return [mdates.num2date(x, tz=dt.timezone.utc).replace(tzinfo=None) for x in nums]


# ── transform ────────────────────────────────────────────────────────────────


def test_overnight_gap_shrinks_to_one_step():
    # 16:00 -> 09:00 is 17 h > 1.5 h, so it becomes one typical step (1 h).
    scale = busdayaxis.BusdayScale(data=_two_sessions())
    np.testing.assert_allclose(_hours_between(scale, _two_sessions()), [1.0] * 15)


def test_time_spacing_keeps_uneven_steps():
    # Steps 0.5, 0.5, 1, 1 h; upper quartile 1 h; limit 1.5 h: no gap.
    stamps = ["2025-01-06 09:00", "09:30", "10:00", "11:00", "12:00"]
    stamps = [stamps[0]] + [f"2025-01-06 {s}" for s in stamps[1:]]
    scale = busdayaxis.BusdayScale(data=pd.DatetimeIndex(stamps))
    np.testing.assert_allclose(_hours_between(scale, stamps), [0.5, 0.5, 1, 1])


def test_equal_spacing_gives_every_entry_the_typical_width():
    # Steps 0.5, 0.5, 1, 1 h; upper quartile 1 h.
    stamps = [f"2025-01-06 {s}" for s in ["09:00", "09:30", "10:00", "11:00", "12:00"]]
    scale = busdayaxis.BusdayScale(data=pd.DatetimeIndex(stamps), spacing="equal")
    np.testing.assert_allclose(_hours_between(scale, stamps), [1.0] * 4)


def test_equal_spacing_puts_a_gap_at_one_entry():
    scale = busdayaxis.BusdayScale(data=_two_sessions(), spacing="equal")
    np.testing.assert_allclose(_hours_between(scale, _two_sessions()), [1.0] * 15)


def test_maxgap_sets_what_counts_as_a_gap():
    # Steps 0.5, 0.5, 0.5, 0.5, 3 h; upper quartile 0.5 h, so by default the
    # 3 h step is a gap of width 0.5 h. With maxgap 4 h it is not a gap.
    times = ["09:00", "09:30", "10:00", "10:30", "11:00", "14:00"]
    stamps = [f"2025-01-06 {s}" for s in times]
    scale = busdayaxis.BusdayScale(data=pd.DatetimeIndex(stamps))
    np.testing.assert_allclose(_hours_between(scale, stamps), [0.5] * 5)
    for maxgap in (dt.timedelta(hours=4), np.timedelta64(4, "h"), 4 / 24):
        scale = busdayaxis.BusdayScale(data=pd.DatetimeIndex(stamps), maxgap=maxgap)
        np.testing.assert_allclose(_hours_between(scale, stamps), [0.5] * 4 + [3])


def test_explicit_settings_apply_first():
    # bushours 9-17 collapse the nights. Mon 16:00 -> Wed 09:00 is then
    # 1 h (Mon) + 8 h (Tue, all-days weekmask) = 9 h of business time: a gap.
    stamps = _two_sessions("2025-01-06", "2025-01-08")
    scale = busdayaxis.BusdayScale(bushours=(9, 17), data=stamps)
    np.testing.assert_allclose(_hours_between(scale, stamps), [1.0] * 15)
    # Without data mode the same step is 9 h wide.
    plain = busdayaxis.BusdayScale(bushours=(9, 17))
    assert _hours_between(plain, stamps)[7] == pytest.approx(9.0)


def test_data_mode_keeps_weekend_data():
    # Fri 10 and Sat 11 Jan 2025. The default weekmask (Mon-Fri) would clip
    # all Saturday points to one position; data mode keeps all seven days.
    stamps = _two_sessions("2025-01-10", "2025-01-11")
    scale = busdayaxis.BusdayScale(data=stamps)
    np.testing.assert_allclose(_hours_between(scale, stamps), [1.0] * 15)


@pytest.mark.parametrize("spacing", ["time", "equal"])
def test_half_a_step_at_each_data_point_stays_to_scale(spacing):
    # Daily points Tue 7 .. Fri 10 and Mon 13 Jan 2025: typical step 1 day,
    # the weekend step (3 days) is a gap. A bar of width 0.8 day on Fri keeps
    # 0.4 day on both sides; the gap is 1 day wide on the axis.
    days = pd.to_datetime(
        ["2025-01-07", "2025-01-08", "2025-01-09", "2025-01-10", "2025-01-13"]
    )
    scale = busdayaxis.BusdayScale(data=days, spacing=spacing)
    fri = pd.Timestamp("2025-01-10")
    bar = [fri - pd.Timedelta(hours=9.6), fri, fri + pd.Timedelta(hours=9.6)]
    np.testing.assert_allclose(_hours_between(scale, bar), [9.6, 9.6])
    np.testing.assert_allclose(_hours_between(scale, days), [24, 24, 24, 24])


def test_extrapolates_in_business_time_outside_the_data():
    scale = busdayaxis.BusdayScale(data=_two_sessions())
    before = ["2025-01-06 07:00", "2025-01-06 09:00"]
    after = ["2025-01-07 16:00", "2025-01-07 18:00"]
    assert _hours_between(scale, before) == pytest.approx([2.0])
    assert _hours_between(scale, after) == pytest.approx([2.0])


def test_round_trip_of_the_data_points():
    stamps = _two_sessions()
    x = mdates.date2num(stamps)
    for spacing in ("time", "equal"):
        t = busdayaxis.BusdayScale(data=stamps, spacing=spacing).get_transform()
        back = t.inverted().transform(t.transform(x))
        assert np.max(np.abs(back - x)) * 86_400e6 < 2  # microseconds


def test_date_numbers_are_accepted_as_data():
    stamps = _two_sessions()
    a = busdayaxis.BusdayScale(data=stamps).get_transform()
    b = busdayaxis.BusdayScale(data=mdates.date2num(stamps)).get_transform()
    x = mdates.date2num(stamps)
    np.testing.assert_array_equal(a.transform(x), b.transform(x))


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        ({"spacing": "entries"}, "spacing"),
        ({"data": "artists"}, "data"),
        ({"data": [0.0, 1.0], "maxgap": 0}, "maxgap"),
    ],
)
def test_invalid_arguments_raise(kwargs, match):
    with pytest.raises(ValueError, match=match):
        busdayaxis.BusdayScale(**kwargs)


# ── data="auto" ──────────────────────────────────────────────────────────────


def test_auto_reads_the_plotted_line():
    fig, ax = plt.subplots()
    ax.plot(_two_sessions(), np.arange(16))
    ax.set_xscale("busday", data="auto")
    np.testing.assert_allclose(
        _hours_between(ax.xaxis._scale, _two_sessions()), [1.0] * 15
    )
    plt.close(fig)


def test_auto_reads_scatter_fill_bars_and_vlines_but_not_axhline_or_text():
    d = pd.to_datetime(["2025-01-06", "2025-01-07", "2025-01-08", "2025-01-09"])
    n = mdates.date2num(d)
    fig, ax = plt.subplots()
    ax.scatter(d[:1], [1])
    ax.fill_between(d[1:2], [0], [1])
    ax.bar(d[2:3], [1], width=0.5)
    ax.vlines(d[3:], 0, 1)
    ax.axhline(5)  # x in axes coordinates: 0 and 1 must not count
    ax.text(0.5, 0.5, "text", transform=ax.transAxes)
    got = np.unique(collect_values(ax.xaxis))
    plt.close(fig)
    np.testing.assert_allclose(got, n)


def test_auto_reads_all_axes_that_share_x():
    fig, (a1, a2) = plt.subplots(2, sharex=True)
    a1.plot(_two_sessions()[:8], np.arange(8))
    a2.plot(_two_sessions()[8:], np.arange(8))
    a1.set_xscale("busday", data="auto")
    for ax in (a1, a2):
        widths = _hours_between(ax.xaxis._scale, _two_sessions())
        np.testing.assert_allclose(widths, [1.0] * 15)
    plt.close(fig)


def test_auto_before_plotting_warns():
    fig, ax = plt.subplots()
    with pytest.warns(UserWarning, match="Set the scale after you plot"):
        ax.set_xscale("busday", data="auto")
    plt.close(fig)


def test_auto_ignores_gap_marks():
    fig, ax = plt.subplots()
    ax.plot(_two_sessions(), np.arange(16))
    ax.set_xscale("busday", data="auto")
    busdayaxis.mark_gaps(ax, style="both")
    ax.set_xscale("busday", data="auto")
    np.testing.assert_allclose(
        _hours_between(ax.xaxis._scale, _two_sessions()), [1.0] * 15
    )
    plt.close(fig)


# ── ticks and gap marks ──────────────────────────────────────────────────────


def _ticks(locator, **scale_kwargs):
    fig, ax = plt.subplots()
    ax.plot(_two_sessions(), np.arange(16))
    ax.set_xscale("busday", data="auto", **scale_kwargs)
    ax.xaxis.set_major_locator(locator)
    ax.set_xlim(mdates.date2num(pd.Timestamp("2025-01-06 09:00")), None)
    fig.canvas.draw()
    ticks = _to_dt(ax.get_xticks())
    plt.close(fig)
    return ticks


@pytest.mark.parametrize("spacing", ["time", "equal"])
def test_hour_ticks_inside_a_gap_are_dropped(spacing):
    ticks = _ticks(busdayaxis.HourLocator(byhour=range(0, 24, 3)), spacing=spacing)
    assert [t.strftime("%a %H") for t in ticks] == [
        "Mon 09",
        "Mon 12",
        "Mon 15",
        "Tue 09",
        "Tue 12",
        "Tue 15",
    ]


def test_mixed_sampling_is_not_a_gap():
    # 30-minute mornings (09:00..11:30), hourly afternoons (13:00..16:00):
    # steps 0.5 h (x5), 1.5 h, 1 h (x3), overnight. Upper quartile 1 h, so
    # the hourly steps stay; only the night is a gap (cut to 1 h).
    day = [
        *pd.date_range("09:00", periods=6, freq="30min").strftime("%H:%M"),
        *pd.date_range("13:00", periods=4, freq="h").strftime("%H:%M"),
    ]
    stamps = [f"2025-01-06 {t}" for t in day] + [f"2025-01-07 {t}" for t in day]
    scale = busdayaxis.BusdayScale(data=pd.DatetimeIndex(stamps))
    one_day = [0.5] * 5 + [1.5] + [1.0] * 3
    np.testing.assert_allclose(_hours_between(scale, stamps), [*one_day, 1, *one_day])


def test_day_ticks_do_not_pile_up():
    # bushours 9-17 put Fri 00:00 on Fri 09:00; the Thu tick, moved out of
    # the data gap to Fri 09:00, must not add a second tick there.
    stamps = _two_sessions("2025-01-08", "2025-01-10")
    fig, ax = plt.subplots()
    ax.plot(stamps, np.arange(16))
    ax.set_xscale("busday", bushours=(9, 17), weekmask="1111100", data="auto")
    ax.xaxis.set_major_locator(busdayaxis.DayLocator())
    fig.canvas.draw()
    ticks = mdates.num2date(ax.get_xticks(), tz=dt.timezone.utc)
    u = ax.xaxis._scale.busday_map._busday(
        np.array([t.replace(tzinfo=None) for t in ticks], dtype="datetime64[us]")
    )
    plt.close(fig)
    assert len(np.unique(np.round(u, 9))) == len(u)


def test_day_ticks_inside_a_gap_move_to_the_next_data_point():
    ticks = _ticks(busdayaxis.DayLocator())
    assert dt.datetime(2025, 1, 7, 9) in ticks
    assert dt.datetime(2025, 1, 7) not in ticks


@pytest.mark.parametrize("spacing", ["time", "equal"])
def test_mark_gaps_marks_each_data_gap_once(spacing):
    fig, ax = plt.subplots()
    ax.plot(_two_sessions(), np.arange(16))
    ax.set_xscale("busday", data="auto", spacing=spacing)
    lines = busdayaxis.mark_gaps(ax)
    gaps = _to_dt([line.get_xdata()[0] for line in lines])
    plt.close(fig)
    # Middle of the cut-out time: middle of Mon 16:00 .. Tue 09:00 = Tue 00:30.
    assert len(gaps) == 1
    assert abs(gaps[0] - dt.datetime(2025, 1, 7, 0, 30)) < dt.timedelta(seconds=1)


def test_mark_gaps_combines_closes_and_data_gaps():
    # bushours 9-17; data on Mon and Wed (Tue missing). The close Mon 17:00
    # and the close Tue 17:00 lie in the data gap: one mark, not three.
    stamps = _two_sessions("2025-01-06", "2025-01-08")
    fig, ax = plt.subplots()
    ax.plot(stamps, np.arange(16))
    ax.set_xscale("busday", bushours=(9, 17), data="auto")
    ax.set_xlim(mdates.date2num(stamps[[0, -1]]))  # the margin holds Sun 17:00
    gaps = _to_dt([line.get_xdata()[0] for line in busdayaxis.mark_gaps(ax)])
    plt.close(fig)
    # Middle of 9 h business time (Mon 16-17, Tue 9-17) = Tue 12:30.
    assert len(gaps) == 1
    assert abs(gaps[0] - dt.datetime(2025, 1, 7, 12, 30)) < dt.timedelta(seconds=1)


def test_daily_data_with_missing_days_leaves_the_weekends_out():
    # Business days of H1 2025 with every seventh one missing (Wed 5 and
    # Fri 14 March among them). Fri 7 to Mon 10 March is one business day,
    # as without data mode; the missing days used to raise the gap limit so
    # that the weekends stayed in.
    days = pd.bdate_range("2025-01-01", "2025-06-30")
    days = days[np.arange(len(days)) % 7 != 3]
    bmap = busdayaxis.BusdayMap(data=days)
    fri, mon = bmap.to_busday(pd.to_datetime(["2025-03-07", "2025-03-10"]))
    assert mon - fri == pytest.approx(1.0)
    assert bmap._busday_kwargs["weekmask"] == "1111100"


def test_trades_at_random_times_are_not_cut_into_pieces():
    # Trades at random times (exponential waits, mean one minute) from 09:00
    # to 17:00 on two days, no bushours: the data decides. Only the night is
    # a gap; the axis keeps the whole time span of each day.
    rng = np.random.default_rng(3)
    days = []
    for day in ["2025-01-08", "2025-01-09"]:
        waits = rng.exponential(60, 600).cumsum()
        waits = waits[waits < 8 * 3600]
        days.append(pd.Timestamp(f"{day} 09:00") + pd.to_timedelta(waits, unit="s"))
    stamps = days[0].append(days[1])
    bmap = busdayaxis.BusdayMap(data=stamps)
    assert bmap._knots.gap.sum() == 1
    first = days[0]
    pos = bmap.to_busday(first[[0, -1]])
    span_days = (first[-1] - first[0]) / pd.Timedelta(days=1)
    assert pos[1] - pos[0] == pytest.approx(span_days)
