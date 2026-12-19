"""Regression tests for bugs fixed in 0.2.2."""

import copy
import datetime as dt
import pickle
import warnings

import matplotlib
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import busdayaxis


def _weekdays(ticks):
    return {mdates.num2date(t, tz=dt.timezone.utc).strftime("%a") for t in ticks}


def _hhmm(ticks):
    return [mdates.num2date(t, tz=dt.timezone.utc).strftime("%H:%M") for t in ticks]


# ── rcParams["timezone"] must not shift the naive wall-clock axis ─────────────


@pytest.mark.parametrize("tz", ["UTC", "America/New_York", "Asia/Tokyo"])
def test_rcparams_timezone_does_not_shift_scale(tz):
    x = mdates.date2num([dt.datetime(2025, 1, 6, 9, 30), dt.datetime(2025, 1, 6, 15)])
    with matplotlib.rc_context({"timezone": tz}):
        fig, ax = plt.subplots()
        ax.set_xscale("busday", bushours=(9.5, 16))
        y = ax.xaxis.get_transform().transform(x)
        back = ax.xaxis.get_transform().inverted().transform(y)
        plt.close(fig)
    assert y[1] - y[0] == pytest.approx(5.5 / 24)
    np.testing.assert_allclose(back, x)


def test_rcparams_timezone_does_not_shift_locators_or_gaps():
    dates = pd.date_range("2025-01-06 09:30", "2025-01-08 16:00", freq="30min")
    with matplotlib.rc_context({"timezone": "America/New_York"}):
        fig, ax = plt.subplots()
        ax.plot(dates, range(len(dates)))
        ax.set_xscale("busday", bushours=(9.5, 16))

        ax.xaxis.set_major_locator(busdayaxis.HourLocator(byhour=[10, 12, 14]))
        fig.canvas.draw()
        assert set(_hhmm(ax.get_xticks())) == {"10:00", "12:00", "14:00"}

        mid = busdayaxis.MidBusdayLocator()
        mid.set_axis(ax.xaxis)
        assert set(_hhmm(mid())) == {"12:45"}

        gaps = busdayaxis.mark_gaps(ax)
        assert {_hhmm([g.get_xdata()[0]])[0] for g in gaps} == {"16:00"}

        labels = [t.get_text() for t in ax.get_xticklabels()]
        plt.close(fig)
    # Labelled in wall-clock time, not New York time (05:00).
    assert "10:00" in labels
    assert "05:00" not in labels


# ── set_xscale before plotting keeps the busday locator ───────────────────────


def test_set_xscale_before_plot_keeps_busday_locator():
    dates = pd.date_range("2025-01-01", periods=30)  # includes weekends
    fig, ax = plt.subplots()
    ax.set_xscale("busday")
    ax.plot(dates, range(30))
    fig.canvas.draw()

    assert isinstance(ax.xaxis.get_major_locator(), busdayaxis.BusdayAutoLocator)
    assert _weekdays(ax.get_xticks()).isdisjoint({"Sat", "Sun"})
    plt.close(fig)


def test_set_xscale_before_plot_matches_plot_before_set_xscale():
    dates = pd.date_range("2025-01-03", periods=6)

    fig1, ax1 = plt.subplots()
    ax1.plot(dates, range(6))
    ax1.set_xscale("busday")
    fig1.canvas.draw()

    fig2, ax2 = plt.subplots()
    ax2.set_xscale("busday")
    ax2.plot(dates, range(6))
    fig2.canvas.draw()

    np.testing.assert_allclose(ax1.get_xticks(), ax2.get_xticks())
    plt.close(fig1)
    plt.close(fig2)


# ── NaN / NaT / out-of-range values ───────────────────────────────────────────


def test_nat_in_x_data_draws():
    x = pd.to_datetime(["2025-01-06 10:00", None, "2025-01-08 10:00"])
    fig, ax = plt.subplots()
    ax.plot(x, [1, 2, 3])
    ax.set_xscale("busday", bushours=(9, 17))
    fig.canvas.draw()
    plt.close(fig)


def test_transform_passes_nan_through_both_ways():
    scale = busdayaxis.BusdayScale(bushours=(9, 17))
    fwd = scale.get_transform()
    x = mdates.date2num(dt.datetime(2025, 1, 6, 10))
    y = fwd.transform(np.array([np.nan, x, np.inf]))
    assert np.isnan(y[0]) and np.isnan(y[2]) and np.isfinite(y[1])

    back = fwd.inverted().transform(np.array([np.nan, y[1]]))
    assert np.isnan(back[0])
    assert back[1] == pytest.approx(x)


@pytest.mark.parametrize("year", [1600, 2300])
def test_dates_outside_calendar_map_to_nan(year):
    scale = busdayaxis.BusdayScale()
    x = mdates.date2num(dt.datetime(year, 1, 3, 10))
    assert np.isnan(scale.get_transform().transform(np.array([x]))[0])


# ── holidays= accepts pandas / datetime64 input ───────────────────────────────


@pytest.mark.parametrize(
    "holidays",
    [
        ["2025-01-07"],
        [dt.date(2025, 1, 7)],
        [pd.Timestamp("2025-01-07")],
        pd.DatetimeIndex(["2025-01-07"]),
        np.array(["2025-01-07"], dtype="datetime64[ns]"),
        pd.Series(pd.to_datetime(["2025-01-07"])),
    ],
)
def test_holidays_accepts_pandas_and_datetime64(holidays):
    scale = busdayaxis.BusdayScale(holidays=holidays)
    t = scale.get_transform()
    mon, wed = mdates.date2num([dt.datetime(2025, 1, 6), dt.datetime(2025, 1, 8)])
    a, b = t.transform(np.array([mon, wed]))
    assert b - a == pytest.approx(1.0)  # Tue 2025-01-07 collapsed


# ── locator wrappers forward positional arguments ─────────────────────────────


def test_locator_wrappers_forward_positional_args():
    hour = busdayaxis.HourLocator([9, 12])
    assert hour._keep_midnight_ticks is None
    assert hour.base_locator.rule._rrule._byhour == (9, 12)

    wk = busdayaxis.WeekdayLocator(mdates.MO)
    assert wk._keep_midnight_ticks is None
    assert wk.base_locator.rule._rrule._byweekday == (0,)

    day = busdayaxis.DayLocator(keep_midnight_ticks=False, interval=2)
    assert day._keep_midnight_ticks is False


def test_keep_midnight_ticks_positional_is_deprecated_but_works():
    # v0.2.1 call forms keep working, with a deprecation warning.
    with pytest.warns(DeprecationWarning, match="keep_midnight_ticks=True"):
        loc = busdayaxis.BusdayLocator(mdates.DayLocator(), True)
    assert loc._keep_midnight_ticks is True

    with pytest.warns(DeprecationWarning, match="keep_midnight_ticks=False"):
        hour = busdayaxis.HourLocator(False, byhour=[9, 12])
    assert hour._keep_midnight_ticks is False
    assert hour.base_locator.rule._rrule._byhour == (9, 12)


def test_keep_midnight_ticks_positional_and_keyword_raises():
    with pytest.raises(TypeError):
        busdayaxis.BusdayLocator(mdates.DayLocator(), True, keep_midnight_ticks=True)
    with pytest.raises(TypeError):
        busdayaxis.HourLocator(True, keep_midnight_ticks=True)


# ── sub-second precision ──────────────────────────────────────────────────────


def test_forward_transform_keeps_subsecond_precision():
    t = busdayaxis.BusdayScale(bushours=(9, 17)).get_transform()
    dates = pd.date_range("2025-01-06 10:00", periods=5, freq="250ms")
    diffs_s = np.diff(t.transform(mdates.date2num(dates))) * 86400
    np.testing.assert_allclose(diffs_s, 0.25, rtol=1e-6)


@pytest.mark.parametrize(
    "stamp",
    ["2025-01-06 12:30:00", "2025-01-06 16:59:59", "2025-01-10 13:17:41.250"],
)
def test_round_trip_is_exact(stamp):
    t = busdayaxis.BusdayScale(bushours=(9, 17)).get_transform()
    x = mdates.date2num(pd.Timestamp(stamp))
    back = t.inverted().transform(t.transform(np.array([x])))[0]
    assert abs(back - x) * 86400e6 < 1  # within a microsecond


def test_microsecond_locator_ticks_are_distinct():
    dates = pd.date_range("2025-01-06 10:00:00", periods=11, freq="100ms")
    fig, ax = plt.subplots()
    ax.plot(dates, range(11))
    ax.set_xscale("busday", bushours=(9, 17))
    ax.xaxis.set_major_locator(busdayaxis.MicrosecondLocator(interval=250_000))
    fig.canvas.draw()
    ticks = ax.get_xticks()
    pixels = ax.transData.transform(np.column_stack([ticks, np.zeros_like(ticks)]))
    assert len(np.unique(np.round(pixels[:, 0], 3))) == len(ticks) > 1
    plt.close(fig)


def test_auto_date_locator_ticks_a_week_apart_move_off_weekends():
    # 40 business days from Mon 6 January 2025 (to Fri 28 February). The
    # default locator proposes days 1, 8, 15, 22 of each month; 1, 8, 15 and
    # 22 February are Saturdays and used to be dropped, leaving February
    # without a tick. They move to the following Monday.
    dates = pd.bdate_range("2025-01-06", periods=40)
    fig, ax = plt.subplots()
    ax.plot(dates, np.arange(40))
    ax.set_xscale("busday")
    ax.xaxis.set_major_locator(busdayaxis.AutoDateLocator())
    fig.canvas.draw()
    ticks = [mdates.num2date(t).strftime("%Y-%m-%d") for t in ax.get_xticks()]
    plt.close(fig)
    assert ticks[:7] == [
        "2025-01-08", "2025-01-15", "2025-01-22",
        "2025-02-03", "2025-02-10", "2025-02-17", "2025-02-24",
    ]  # fmt: skip


def test_auto_date_locator_ticks_a_few_days_apart_still_skip_weekends():
    # Ten business days: ticks every second day. A tick on a weekend is
    # dropped, as before, not moved onto the next day's tick.
    dates = pd.bdate_range("2025-01-06", periods=10)
    fig, ax = plt.subplots()
    ax.plot(dates, np.arange(10))
    ax.set_xscale("busday")
    ax.xaxis.set_major_locator(busdayaxis.AutoDateLocator())
    fig.canvas.draw()
    ticks = [mdates.num2date(t).strftime("%a %d") for t in ax.get_xticks()]
    plt.close(fig)
    assert ticks == ["Tue 07", "Thu 09", "Mon 13", "Wed 15", "Fri 17"]


def test_to_datetime64_list_mixing_string_and_tz_aware_timestamp():
    # A string next to a tz-aware Timestamp recursed without end.
    from busdayaxis._core import to_datetime64

    values = ["2025-01-02 10:00", pd.Timestamp("2025-01-03 10:00", tz="Europe/Zurich")]
    with pytest.warns(UserWarning, match="UTC"):
        out = to_datetime64(values)
    expected = np.array(
        ["2025-01-02T10:00", "2025-01-03T09:00"], dtype="datetime64[us]"
    )
    np.testing.assert_array_equal(out, expected)


# ── Default ticks: BusdayMap.ticks, in business time ──────────────────────────


def _default_ticks(dates, fmt):
    fig, ax = plt.subplots()
    ax.plot(dates, np.arange(len(dates)))
    ax.set_xscale("busday")
    fig.canvas.draw()
    ticks = [mdates.num2date(t).strftime(fmt) for t in ax.get_xticks()]
    plt.close(fig)
    return ticks


def test_default_ticks_eight_weeks_fall_on_every_monday():
    # 40 business days from Mon 6 January 2025: a tick each Monday, so
    # February has ticks and none falls on a weekend.
    ticks = _default_ticks(pd.bdate_range("2025-01-06", periods=40), "%Y-%m-%d %a")
    assert ticks == [
        f"{d:%Y-%m-%d} Mon"
        for d in pd.date_range("2025-01-06", "2025-03-03", freq="W-MON")
    ]


def test_default_ticks_two_weeks_fall_on_every_business_day():
    ticks = _default_ticks(pd.bdate_range("2025-01-06", periods=10), "%a %d")
    assert ticks == [f"{d:%a %d}" for d in pd.bdate_range("2025-01-06", periods=10)]


# ── Time-zone-aware data on a Matplotlib axis warns ───────────────────────────


@pytest.mark.parametrize("tz", ["Europe/Zurich", "UTC"])
def test_tz_aware_data_on_the_scale_warns(tz):
    # Matplotlib stores tz-aware dates as UTC numbers, so business hours
    # apply to UTC: Zurich 09:00 is 08:00 UTC and lands on the 09:00 open.
    dates = pd.date_range("2025-03-03 09:00", periods=8, freq="h", tz=tz)
    fig, ax = plt.subplots()
    ax.plot(dates, range(8))
    with pytest.warns(UserWarning, match="time-zone-aware"):
        ax.set_xscale("busday", bushours=(9, 17))
    plt.close(fig)


def test_naive_data_on_the_scale_does_not_warn():
    dates = pd.date_range("2025-03-03 09:00", periods=8, freq="h")
    fig, ax = plt.subplots()
    ax.plot(dates, range(8))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        ax.set_xscale("busday", bushours=(9, 17))
    plt.close(fig)


# ── A busdaycal map and scale can be copied and pickled ───────────────────────


def test_busdaycal_map_can_be_copied_and_pickled():
    # plotnine deep-copies the plot before drawing; numpy.busdaycalendar
    # cannot be pickled, so storing it made every such plot fail.
    cal = np.busdaycalendar(weekmask="1111100", holidays=["2025-01-20"])
    bmap = busdayaxis.BusdayMap(bushours=(9, 17), busdaycal=cal)
    for copied in (copy.deepcopy(bmap), pickle.loads(pickle.dumps(bmap))):
        # Fri 17 Jan 17:00 and Tue 21 Jan 09:00 (Mon 20 Jan is a holiday)
        # share a position, as in the original.
        fri, tue = copied.to_busday(
            np.array(["2025-01-17T17:00", "2025-01-21T09:00"], dtype="datetime64[us]")
        )
        assert fri == pytest.approx(tue)


def test_figure_with_busdaycal_scale_can_be_pickled():
    cal = np.busdaycalendar(holidays=["2025-01-20"])
    fig, ax = plt.subplots()
    ax.plot(pd.date_range("2025-01-15", periods=5, freq="B"), range(5))
    ax.set_xscale("busday", busdaycal=cal)
    pickle.loads(pickle.dumps(fig))
    plt.close(fig)


# ── pandas plots a regular index as periods: the scale warns ──────────────────


@pytest.mark.parametrize("with_freq", [True, False])
def test_pandas_periods_on_the_scale_warn(with_freq):
    # Business days, with or without freq (an index read from a CSV has
    # none): pandas plots them as period numbers, not dates, so the busday
    # axis read them as days since 1970 and showed 2009.
    idx = pd.bdate_range("2025-01-01", periods=40)
    if not with_freq:
        idx = pd.DatetimeIndex(idx.astype(str))
    fig, ax = plt.subplots()
    pd.Series(np.arange(40.0), index=idx).plot(ax=ax)
    with pytest.warns(UserWarning, match="x_compat=True"):
        ax.set_xscale("busday")
    plt.close(fig)


def test_pandas_with_x_compat_does_not_warn():
    fig, ax = plt.subplots()
    pd.Series(np.arange(40.0), index=pd.bdate_range("2025-01-01", periods=40)).plot(
        ax=ax, x_compat=True
    )
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        ax.set_xscale("busday")
    plt.close(fig)
