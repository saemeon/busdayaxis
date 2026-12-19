"""Calendar mode and data mode put the same data at the same places.

The cases follow the gallery example ``plot_9f_calendar_vs_data_mode.py``.
Positions are scaled to 0 to 1 over the data, so 0.01 is 1 % of the axis
width. Positions of `BusdayMap.to_busday` are in units of 24 business hours.
"""

import numpy as np
import pandas as pd
import pytest

from busdayaxis import BusdayMap

HOUR = 1 / 24
BOUND = 0.01  # 1 % of the axis width
EASTER = pd.to_datetime(["2024-03-29", "2024-04-01"])
CHRISTMAS = pd.to_datetime(["2024-12-24", "2024-12-25", "2024-12-26", "2025-01-01"])
MARCH = pd.bdate_range("2024-03-25", "2024-04-05").difference(EASTER)


def _sessions(days, freq, start, end):
    """Return the times from *start* to *end* o'clock on each of *days*."""
    stamps = [
        pd.date_range(
            day + pd.Timedelta(hours=start), day + pd.Timedelta(hours=end), freq=freq
        )
        for day in days
    ]
    return pd.DatetimeIndex(np.concatenate(stamps))


def _trades():
    rng = np.random.default_rng(3)
    trades = []
    for day in MARCH:
        start = day + pd.Timedelta(hours=9)
        times = start + pd.to_timedelta(np.cumsum(rng.exponential(240, 200)), unit="s")
        trades.extend(times[times <= day + pd.Timedelta(hours=17.5)])
    return pd.DatetimeIndex(trades)


def _lunch():
    stamps = _sessions(MARCH, "15min", 9, 17.5)
    return stamps[(stamps.hour < 12) | (stamps.hour >= 13)]


def _short_friday():
    june = pd.bdate_range("2024-06-03", "2024-06-14")
    return pd.DatetimeIndex(
        np.concatenate(
            [
                _sessions([day], "30min", 9, 13 if day.weekday() == 4 else 17.5)
                for day in june
            ]
        )
    )


def _crypto():
    stamps = pd.date_range("2024-06-01", "2024-06-07 23:45", freq="15min")
    return stamps[stamps.hour != 22]


FRIDAY_HOURS = {
    "Mon": (9, 17.5),
    "Tue": (9, 17.5),
    "Wed": (9, 17.5),
    "Thu": (9, 17.5),
    "Fri": (9, 13),
}

# name: (dates, calendar that knows every gap of the data)
AGREEING = {
    "half-hourly": (
        _sessions(MARCH, "30min", 9, 17.5),
        {"bushours": (9, 17.5), "holidays": EASTER},
    ),
    "random trades": (_trades(), {"bushours": (9, 17.5), "holidays": EASTER}),
    "daily closes": (
        pd.bdate_range("2024-03-04", "2024-04-26").difference(EASTER)
        + pd.Timedelta(hours=17.5),
        {"holidays": EASTER},
    ),
    "lunch break": (
        _lunch(),
        {"bushours": [(9, 12), (13, 17.5)], "holidays": EASTER},
    ),
    "short Friday": (_short_friday(), {"bushours": FRIDAY_HOURS}),
    "Christmas": (
        _sessions(
            pd.bdate_range("2024-12-16", "2025-01-10").difference(CHRISTMAS),
            "h",
            9,
            17,
        ),
        {"bushours": (9, 17), "holidays": CHRISTMAS},
    ),
    "7-day market": (
        _crypto(),
        {"bushours": [(0, 22), (23, 24)], "weekmask": "1111111"},
    ),
    "monthly": (pd.date_range("2020-01-31", "2024-12-31", freq="BME"), {}),
}


def _scaled(positions):
    return (positions - positions[0]) / (positions[-1] - positions[0])


def largest_difference(dates, calendar, **data_kwargs):
    """Return the largest difference of the scaled positions of *dates*."""
    by_calendar = _scaled(BusdayMap(**calendar).to_busday(dates))
    by_data = _scaled(BusdayMap(data=dates, **data_kwargs).to_busday(dates))
    return np.max(np.abs(by_calendar - by_data))


@pytest.mark.parametrize("name", AGREEING)
def test_calendar_and_data_mode_agree(name):
    dates, calendar = AGREEING[name]
    assert largest_difference(dates, calendar) <= BOUND


# Half-hourly data, no data from Wednesday 27 March 11:00 to Thursday 14:00.
OUTAGE_BEFORE = pd.Timestamp("2024-03-27 10:30")
OUTAGE_AFTER = pd.Timestamp("2024-03-28 14:00")


def _outage():
    stamps = _sessions(MARCH, "30min", 9, 17.5)
    return stamps[(stamps <= OUTAGE_BEFORE) | (stamps >= OUTAGE_AFTER)]


def _outage_width(bmap):
    before, after = bmap.to_busday([OUTAGE_BEFORE, OUTAGE_AFTER])
    return after - before


def test_outage_calendar_keeps_the_hole():
    # Wed 10:30-17:30 and Thu 09:00-14:00: 7 + 5 business hours.
    bmap = BusdayMap(bushours=(9, 17.5), holidays=EASTER)
    assert _outage_width(bmap) == pytest.approx(12 * HOUR)


def test_outage_data_mode_closes_it():
    # The typical step is 30 minutes; the outage keeps at most two of them.
    bmap = BusdayMap(data=_outage())
    assert _outage_width(bmap) <= 2 * 0.5 * HOUR


def test_outage_makes_the_two_modes_differ():
    calendar = {"bushours": (9, 17.5), "holidays": EASTER}
    assert largest_difference(_outage(), calendar) > BOUND


# Six weeks of daily closes at 17:00, then one week of hourly prices 09-17.
DAILY_THEN_HOURLY = (
    pd.bdate_range("2024-02-19", "2024-03-29") + pd.Timedelta(hours=17)
).append(_sessions(pd.bdate_range("2024-04-01", "2024-04-05"), "h", 9, 17))
NIGHT = pd.to_datetime(["2024-04-01 17:00", "2024-04-02 09:00"])


def _night_width(bmap):
    close, open_ = bmap.to_busday(NIGHT)
    return open_ - close


def test_frequency_change_data_mode_keeps_the_nights():
    # Most steps are one day, so a night of 16 hours is no gap: it stays.
    bmap = BusdayMap(data=DAILY_THEN_HOURLY)
    assert _night_width(bmap) == pytest.approx(16 * HOUR)


def test_frequency_change_bushours_close_the_nights():
    bmap = BusdayMap(bushours=(9, 17), data=DAILY_THEN_HOURLY)
    assert _night_width(bmap) == pytest.approx(0)
    assert largest_difference(
        DAILY_THEN_HOURLY, {"bushours": (9, 17)}, bushours=(9, 17)
    ) == pytest.approx(0, abs=1e-9)
