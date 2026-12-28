"""Tick places in data mode: day ticks on the data, no colliding labels."""

import numpy as np
import pandas as pd
import pytest

import busdayaxis


def _closes(first, last, missing=(), hour=17.5):
    """Return daily closes at *hour* on the business days *first* to *last*."""
    days = pd.bdate_range(first, last).difference(pd.to_datetime(list(missing)))
    return (days + pd.Timedelta(hours=hour)).values


def _view(bmap, stamps, margin=0.05):
    """Return the view of a plot of *stamps*: the data plus 5 % each side."""
    p = bmap.to_busday(stamps[[0, -1]])
    m = margin * (p[1] - p[0])
    return bmap.from_busday([p[0] - m, p[1] + m])


@pytest.mark.parametrize("spacing", ["time", "equal"])
def test_day_ticks_of_daily_closes_sit_on_the_closes(spacing):
    # Closes at 17:30 from Mon 25 Mar to Fri 5 Apr 2024; Good Friday (29 Mar)
    # and Easter Monday (1 Apr) have no data. Each close is one business day
    # after the previous one; the Easter gap shrinks to one typical step, also
    # one day. So one day tick on each close, one axis unit apart.
    closes = _closes("2024-03-25", "2024-04-05", ["2024-03-29", "2024-04-01"])
    bmap = busdayaxis.BusdayMap(data=closes, spacing=spacing)
    ticks = bmap.ticks()
    np.testing.assert_array_equal(ticks.dates, closes)
    assert np.diff(ticks.positions).min() >= 0.9


def test_a_day_tick_after_the_data_keeps_the_spacing_of_the_closes():
    # Closes at 17:30 from Mon 25 Mar to Fri 5 Apr 2024, plotted with 5 %
    # margins: the view ends 0.55 day after Fri 17:30. Mon 8 Apr 00:00 lies
    # only 6.5 hours after the last close; it moves to 17:30, one day after
    # the close, as the ticks on the data are. 17:30 is outside the view.
    closes = _closes("2024-03-25", "2024-04-05", ["2024-03-29", "2024-04-01"])
    bmap = busdayaxis.BusdayMap(data=closes)
    ticks = bmap.ticks(*_view(bmap, closes))
    np.testing.assert_array_equal(ticks.dates, closes)
    assert np.diff(ticks.positions).min() >= 0.9


def test_a_day_tick_moves_to_the_first_point_of_its_day():
    # Hourly points 10:00..16:00 on Mon 6 and Tue 7 Jan 2025, bushours 9-17:
    # the day ticks stand on 10:00, the first point of each day.
    stamps = pd.DatetimeIndex(
        [
            *pd.date_range("2025-01-06 10:00", periods=7, freq="h"),
            *pd.date_range("2025-01-07 10:00", periods=7, freq="h"),
        ]
    ).values
    bmap = busdayaxis.BusdayMap(bushours=(9, 17), data=stamps)
    ticks = bmap.ticks(stamps[0], stamps[-1], freq="D")
    expected = np.array(["2025-01-06T10:00", "2025-01-07T10:00"], dtype="M8[us]")
    np.testing.assert_array_equal(ticks.dates, expected)


def test_a_moved_day_tick_that_opens_the_month_gets_the_month_label():
    # Closes at 17:30 from Mon 26 Aug to Fri 6 Sep 2024. Mon 2 Sep opens
    # September (the 1st is a Sunday): label "Sep", as in calendar mode.
    closes = _closes("2024-08-26", "2024-09-06")
    ticks = busdayaxis.BusdayMap(data=closes).ticks()
    labels = dict(
        zip(ticks.dates.astype("M8[D]").astype(str), ticks.labels, strict=True)
    )
    assert labels["2024-09-02"] == "Sep"


def _trades(days, cycle, start=9.5, end=17.5):
    """Return trades on *days* business days from 4 Mar 2024, *cycle* minutes apart."""
    out = []
    for day in pd.bdate_range("2024-03-04", periods=days):
        steps = np.tile(cycle, 400).cumsum()
        t = day + pd.Timedelta(hours=start) + pd.to_timedelta(np.r_[0, steps], "min")
        out += list(t[t <= day + pd.Timedelta(hours=end)])
    return pd.DatetimeIndex(out).values


def test_equal_spacing_keeps_hour_ticks_clear_of_day_ticks():
    # Trades every 1 and 3 minutes in turn from 09:30 to 17:30 on Mon 4 to
    # Thu 7 Mar 2024. Typical step 3 min (upper quartile), mean step 2 min:
    # equal spacing makes the axis 1.5 times the business time, 4 x 8 h x
    # 1.5 = 48 h plus margins, so hour ticks every 6 h (06, 12, 18), and
    # only 12:00 lies in the data. 12:00 is 2.5 h after the day tick at
    # 09:30, 3.75 h on the axis; half a tick step is 3 h, 4.5 h on the axis.
    # So 12:00 goes, and the ticks in the data are the four day starts.
    x = _trades(4, cycle=(1, 3))
    bmap = busdayaxis.BusdayMap(data=x, spacing="equal")
    ticks = bmap.ticks(*_view(bmap, x))
    inside = ticks.dates[(ticks.dates >= x[0]) & (ticks.dates <= x[-1])]
    expected = pd.bdate_range("2024-03-04", periods=4) + pd.Timedelta(hours=9.5)
    np.testing.assert_array_equal(inside, expected.values)
    d = np.diff(ticks.positions)
    assert d.min() >= 0.5 * np.median(d)


@pytest.mark.parametrize("spacing", ["time", "equal"])
def test_random_trades_get_no_hour_tick_close_to_a_day_tick(spacing):
    # Trades at random times (exponential waits, mean 5 minutes) from 09:00
    # to 17:30 on five days (case 3 of the review's data_mode.py). Hour
    # ticks every 6 h; one closer than half a step (3 h) to a day tick goes.
    # A session is 8.5 h, so a kept hour tick is at least 3 / 8.5 = 0.35 of
    # a session from a day tick; 0.3 leaves room for the uneven stretch of
    # equal spacing. With equal spacing, 12:00 ticks used to stay at 0.29 of
    # a session, 3 business hours after the day tick, and their labels
    # collided.
    rng = np.random.default_rng(1)
    out = []
    for day in pd.bdate_range("2024-03-04", periods=5):
        s = day + pd.Timedelta(hours=9)
        t = s + pd.to_timedelta(np.cumsum(rng.exponential(300, 200)), unit="s")
        out += list(t[t < day + pd.Timedelta(hours=17.5)])
    x = pd.DatetimeIndex(out).values.astype("M8[us]")
    bmap = busdayaxis.BusdayMap(data=x, spacing=spacing)
    ticks = bmap.ticks(*_view(bmap, x))
    first = pd.Series(x).groupby(pd.Series(x).dt.date).min().values.astype("M8[us]")
    is_day = np.isin(ticks.dates, first)
    np.testing.assert_array_equal(ticks.dates[is_day], first)
    day_pos = ticks.positions[is_day]
    session = np.median(np.diff(day_pos))
    hour_pos = ticks.positions[~is_day]
    nearest = np.abs(hour_pos[:, None] - day_pos[None, :]).min(axis=1)
    assert nearest.min() >= 0.3 * session


def _sessions(days, freq, start, end):
    """Return the times from *start* to *end* o'clock on each of *days*."""
    stamps = [
        pd.date_range(
            day + pd.Timedelta(hours=start), day + pd.Timedelta(hours=end), freq=freq
        )
        for day in days
    ]
    return pd.DatetimeIndex(np.concatenate(stamps)).values.astype("M8[us]")


def test_ticks_every_second_day_count_only_days_with_data():
    # Hourly prices 09:00-17:00 from Mon 16 Dec 2024 to Fri 10 Jan 2025;
    # no data on 24, 25, 26 Dec and 1 Jan. Each day is 8 h of data plus a
    # night shrunk to one step (1 h): 9 h, 0.375 on the axis; the Christmas
    # and New Year gaps shrink to 1 h too. Day ticks every second day with
    # data are then 0.75 apart. Counting the missing days put "27" 0.375
    # after "23", and "Jan-02" 0.375 after "31".
    missing = pd.to_datetime(["2024-12-24", "2024-12-25", "2024-12-26", "2025-01-01"])
    days = pd.bdate_range("2024-12-16", "2025-01-10").difference(missing)
    x = _sessions(days, "h", 9, 17)
    bmap = busdayaxis.BusdayMap(data=x)
    ticks = bmap.ticks(*_view(bmap, x))
    np.testing.assert_allclose(np.diff(ticks.positions), 0.75, atol=1e-9)
    on_days = ticks.dates.astype("M8[D]")
    assert not np.isin(on_days, missing.values.astype("M8[D]")).any()


def test_a_day_narrowed_by_an_outage_loses_its_tick():
    # Half-hourly prices 09:00-17:30, Mon 25 Mar to Fri 5 Apr 2024, Easter
    # without data, and an outage from Wed 27 11:00 to Thu 28 14:00. A day
    # is 8.5 h plus a night of one step (0.5 h): 9 h, 0.375. Wed keeps 2 h
    # (09:00-10:30, then a gap of 0.5 h): the Thu tick at 14:00 is 0.083
    # after the Wed tick, and Apr-02 is 4 h (0.167) after Thu. Median
    # distance 0.375: Thu is closer than half of it to Wed and goes (the
    # later of two day ticks); Wed to Apr-02 is then 0.25 and stays.
    easter = pd.to_datetime(["2024-03-29", "2024-04-01"])
    days = pd.bdate_range("2024-03-25", "2024-04-05").difference(easter)
    x = _sessions(days, "30min", 9, 17.5)
    x = x[
        (x < np.datetime64("2024-03-27T11:00"))
        | (x >= np.datetime64("2024-03-28T14:00"))
    ]
    bmap = busdayaxis.BusdayMap(data=x)
    ticks = bmap.ticks(*_view(bmap, x))
    days = ["03-25", "03-26", "03-27", "04-02", "04-03", "04-04", "04-05"]
    expected = pd.to_datetime([f"2024-{d} 09:00" for d in days])
    np.testing.assert_array_equal(ticks.dates, expected.values)
    d = np.diff(ticks.positions)
    np.testing.assert_allclose(d, [0.375, 0.375, 0.25, 0.375, 0.375, 0.375], atol=1e-9)


@pytest.mark.parametrize("spacing", ["time", "equal"])
def test_daily_data_at_midnight_keeps_the_tick_before_a_gap(spacing):
    # Candles stamped 00:00: the day before a gap has a data point, so it is
    # no gap day, although all its time until the next point lies in the gap.
    dates = pd.to_datetime(
        ["2017-01-01", "2017-01-02", "2017-01-03", "2017-01-06", "2017-01-07"]
    )
    bmap = busdayaxis.BusdayMap(data=dates, spacing=spacing)
    ticks = bmap.ticks(dates[0], dates[-1], freq="D")
    assert list(pd.DatetimeIndex(ticks.dates)) == list(dates)
    assert list(ticks.labels) == ["Jan", "02", "03", "06", "07"]
    # The first day of the data, before a gap, too.
    dates = pd.to_datetime(["2022-08-01", "2022-08-03", "2022-08-04"])
    bmap = busdayaxis.BusdayMap(data=dates, spacing=spacing)
    ticks = bmap.ticks(dates[0], dates[-1], freq="D")
    assert list(pd.DatetimeIndex(ticks.dates)) == list(dates)
