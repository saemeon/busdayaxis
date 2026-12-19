import pytest


def test_busday_locator_import():
    from busdayaxis._locator import BusdayLocator

    locator = BusdayLocator()
    assert locator is not None


def test_busday_locator_with_axis():
    import matplotlib.pyplot as plt

    from busdayaxis._locator import BusdayLocator

    fig, ax = plt.subplots()
    locator = BusdayLocator()
    locator.set_axis(ax.xaxis)

    plt.close(fig)


def test_busday_locator_filters_outside_session():
    """BusdayLocator must discard ticks that fall outside the active session.

    With bushours=(9, 17), an HourLocator at every hour from 0–23 should
    return only ticks in [9, 17] on a business day.
    """
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import pandas as pd

    import busdayaxis

    busdayaxis.register_scale()

    dates = pd.date_range("2025-01-06", periods=48, freq="h")  # Mon–Tue
    fig, ax = plt.subplots()
    ax.plot(dates, range(len(dates)))
    ax.set_xscale("busday", bushours=(9, 17))
    ax.xaxis.set_major_locator(busdayaxis.HourLocator(byhour=range(0, 24)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H"))
    ax.set_xlim(
        mdates.date2num(pd.Timestamp("2025-01-06")),
        mdates.date2num(pd.Timestamp("2025-01-07")),
    )

    ticks = ax.xaxis.get_major_locator()()
    tick_dates = mdates.num2date(ticks)
    hours = [d.hour for d in tick_dates]

    # Hours should be within business hours 9-17 (day start at 0 is also allowed)
    assert all(0 <= h <= 17 for h in hours), (
        f"Expected only hours 0–17, got {sorted(set(hours))}"
    )
    # But no hours before 9 except day start
    assert all(h == 0 or h >= 9 for h in hours), (
        f"Expected day start (0) or hours >= 9, got {sorted(set(hours))}"
    )

    plt.close(fig)


def test_busday_locator_with_base_locator():
    """BusdayLocator wrapping a DayLocator returns one tick per business day."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import pandas as pd

    import busdayaxis

    busdayaxis.register_scale()

    dates = pd.date_range("2025-01-06", periods=5, freq="B")  # Mon–Fri
    fig, ax = plt.subplots()
    ax.plot(dates, range(len(dates)))

    ax.xaxis.set_major_locator(busdayaxis.DayLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%a"))

    ax.set_xscale("busday")

    ticks = ax.xaxis.get_major_locator()()
    assert len(ticks) == 5, f"Expected 5 ticks for 5 business days, got {len(ticks)}"

    plt.close(fig)


def test_filter_ticks_empty():
    """_filter_ticks returns [] for empty input."""
    from busdayaxis._locator import BusdayLocator

    locator = BusdayLocator()
    assert locator._filter_ticks([]) == []


def test_keep_midnight_ticks_explicit_true():
    """keep_midnight_ticks=True always keeps midnight ticks."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import pandas as pd

    import busdayaxis

    busdayaxis.register_scale()
    dates = pd.date_range("2025-01-06", periods=24, freq="h")
    fig, ax = plt.subplots()
    ax.plot(dates, range(len(dates)))
    ax.set_xscale("busday", bushours=(9, 17))
    ax.xaxis.set_major_locator(
        busdayaxis.HourLocator(byhour=range(0, 24), keep_midnight_ticks=True)
    )

    ticks = ax.xaxis.get_major_locator()()
    tick_hours = [mdates.num2date(t).hour for t in ticks]
    assert 0 in tick_hours

    plt.close(fig)


def test_keep_midnight_ticks_explicit_false():
    """keep_midnight_ticks=False suppresses midnight ticks."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import pandas as pd

    import busdayaxis

    busdayaxis.register_scale()
    dates = pd.date_range("2025-01-06", periods=24, freq="h")
    fig, ax = plt.subplots()
    ax.plot(dates, range(len(dates)))
    ax.set_xscale("busday", bushours=(9, 17))
    ax.xaxis.set_major_locator(
        busdayaxis.HourLocator(byhour=range(0, 24), keep_midnight_ticks=False)
    )

    ticks = ax.xaxis.get_major_locator()()
    tick_hours = [mdates.num2date(t).hour for t in ticks]
    assert 0 not in tick_hours

    plt.close(fig)


def test_locator_delegate_methods():
    """set_tzinfo, datalim_to_dt, viewlim_to_dt, _get_unit, _get_interval,
    tick_values.
    """
    import datetime as dt

    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import pandas as pd

    import busdayaxis

    busdayaxis.register_scale()
    dates = pd.date_range("2025-01-06", periods=5, freq="D")
    fig, ax = plt.subplots()
    ax.plot(dates, range(5))
    ax.set_xscale("busday")

    locator = busdayaxis.BusdayLocator(mdates.DayLocator())
    locator.set_axis(ax.xaxis)

    vmin = mdates.date2num(dates[0].to_pydatetime())
    vmax = mdates.date2num(dates[-1].to_pydatetime())
    ax.set_xlim(vmin, vmax)

    locator.set_tzinfo(dt.timezone.utc)
    assert locator.datalim_to_dt() is not None
    assert locator.viewlim_to_dt() is not None
    assert locator._get_unit() is not None
    assert locator._get_interval() is not None
    assert locator() is not None

    plt.close(fig)


def test_locator_raises_on_non_busday_axis():
    """BusdayLocator raises ValueError when attached to a non-busday axis."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    import busdayaxis

    fig, ax = plt.subplots()  # default linear scale
    locator = busdayaxis.BusdayLocator(mdates.DayLocator())
    locator.set_axis(ax.xaxis)
    with pytest.raises(ValueError, match="busday"):
        locator()
    plt.close(fig)


def test_locator_subclasses():
    """WeekdayLocator, MinuteLocator, SecondLocator, MicrosecondLocator instantiate."""
    import busdayaxis

    assert busdayaxis.WeekdayLocator() is not None
    assert busdayaxis.MinuteLocator() is not None
    assert busdayaxis.SecondLocator() is not None
    assert busdayaxis.MicrosecondLocator() is not None


def test_mid_busday_locator_no_axis():
    """MidBusdayLocator.__call__ returns [] when axis is None."""
    from busdayaxis._locator import MidBusdayLocator

    locator = MidBusdayLocator()
    assert locator() == []


def test_mid_busday_locator_tick_values():
    """MidBusdayLocator places one tick per business day at midpoint."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import pandas as pd

    import busdayaxis

    busdayaxis.register_scale()
    dates = pd.date_range("2025-01-06", periods=5, freq="D")  # Mon–Fri
    fig, ax = plt.subplots()
    ax.plot(dates, range(5))
    ax.set_xscale("busday", bushours=(9, 17))
    ax.set_xlim(
        mdates.date2num(pd.Timestamp("2025-01-06")),
        mdates.date2num(pd.Timestamp("2025-01-10 23:59")),
    )
    ax.xaxis.set_minor_locator(busdayaxis.MidBusdayLocator())

    ticks = ax.xaxis.get_minor_locator()()
    assert len(ticks) == 5
    assert mdates.num2date(ticks[0]).hour == 13  # midpoint of 9–17

    plt.close(fig)


def test_mid_busday_locator_per_day_varied_midpoints():
    """MidBusdayLocator uses each day's own hours for its midpoint.

    Mon 9–13 → midpoint 11:00; Tue 10–18 → midpoint 14:00.
    """
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import pandas as pd

    import busdayaxis

    busdayaxis.register_scale()
    dates = pd.date_range("2025-01-06", periods=48, freq="h")  # Mon–Tue
    fig, ax = plt.subplots()
    ax.plot(dates, range(len(dates)))
    ax.set_xscale("busday", bushours={"Mon": (9, 13), "Tue": (10, 18)})
    ax.set_xlim(
        mdates.date2num(pd.Timestamp("2025-01-06")),
        mdates.date2num(pd.Timestamp("2025-01-07 23:59")),
    )
    ax.xaxis.set_minor_locator(busdayaxis.MidBusdayLocator())

    ticks = ax.xaxis.get_minor_locator()()
    assert len(ticks) == 2
    assert mdates.num2date(ticks[0]).hour == 11  # Mon: (9+13)/2
    assert mdates.num2date(ticks[1]).hour == 14  # Tue: (10+18)/2

    plt.close(fig)


def test_mid_busday_locator_no_busdays():
    """MidBusdayLocator returns [] when the range contains no business days."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    import busdayaxis

    busdayaxis.register_scale()
    fig, ax = plt.subplots()
    ax.set_xscale("busday")

    locator = busdayaxis.MidBusdayLocator()
    locator.set_axis(ax.xaxis)

    sat = mdates.datestr2num("2025-01-04")
    sun = mdates.datestr2num("2025-01-05")
    assert locator.tick_values(sat, sun) == []

    plt.close(fig)


def test_busday_locator_filters_lunch_gap():
    """With multi-interval bushours, ticks during the lunch gap are removed."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import pandas as pd

    import busdayaxis

    busdayaxis.register_scale()

    dates = pd.date_range("2025-01-06", periods=24, freq="h")  # Mon
    fig, ax = plt.subplots()
    ax.plot(dates, range(len(dates)))
    ax.set_xscale("busday", bushours=[(9, 12), (13, 17)])
    ax.xaxis.set_major_locator(
        busdayaxis.HourLocator(byhour=range(0, 24), keep_midnight_ticks=False)
    )
    ax.set_xlim(
        mdates.date2num(pd.Timestamp("2025-01-06")),
        mdates.date2num(pd.Timestamp("2025-01-07")),
    )

    ticks = ax.xaxis.get_major_locator()()
    hours = {mdates.num2date(t).hour for t in ticks}

    # Session hours, plus the 17:00 close: the view ends after it, at
    # Tuesday 00:00, so no open follows in view.
    assert hours == {9, 10, 11, 13, 14, 15, 16, 17}
    assert 12 not in hours  # the lunch close shares 13:00's place

    plt.close(fig)


def test_mid_busday_locator_multi_interval():
    """MidBusdayLocator midpoint uses first open and last close of the session."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import pandas as pd

    import busdayaxis

    busdayaxis.register_scale()

    dates = pd.date_range("2025-01-06", periods=5, freq="D")  # Mon–Fri
    fig, ax = plt.subplots()
    ax.plot(dates, range(5))
    ax.set_xscale("busday", bushours=[(9, 12), (13, 17)])
    ax.set_xlim(
        mdates.date2num(pd.Timestamp("2025-01-06")),
        mdates.date2num(pd.Timestamp("2025-01-10 23:59")),
    )
    ax.xaxis.set_minor_locator(busdayaxis.MidBusdayLocator())

    ticks = ax.xaxis.get_minor_locator()()
    assert len(ticks) == 5
    assert mdates.num2date(ticks[0]).hour == 13  # midpoint of (9+17)/2

    plt.close(fig)


# ── Locator subclass behavior tests ─────────────────────────────────────────


def test_weekday_locator_filters_holidays():
    """WeekdayLocator skips holidays even if they fall on a weekday."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import pandas as pd

    import busdayaxis

    busdayaxis.register_scale()
    # Mon 2025-01-06 is a normal day; make Wed 2025-01-08 a holiday
    dates = pd.date_range("2025-01-06", periods=5, freq="D")
    fig, ax = plt.subplots()
    ax.plot(dates, range(5))
    ax.set_xscale("busday", holidays=["2025-01-08"])
    ax.xaxis.set_major_locator(busdayaxis.WeekdayLocator())
    ax.set_xlim(
        mdates.date2num(pd.Timestamp("2025-01-06")),
        mdates.date2num(pd.Timestamp("2025-01-10 23:59")),
    )

    ticks = ax.xaxis.get_major_locator()()
    tick_days = [mdates.num2date(t).day for t in ticks]
    assert 8 not in tick_days  # Wed holiday filtered

    plt.close(fig)


def test_minute_locator_filters_outside_bushours():
    """MinuteLocator only returns ticks within business hours."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import pandas as pd

    import busdayaxis

    busdayaxis.register_scale()
    dates = pd.date_range("2025-01-06 08:00", periods=180, freq="min")
    fig, ax = plt.subplots()
    ax.plot(dates, range(len(dates)))
    ax.set_xscale("busday", bushours=(9, 12))
    ax.xaxis.set_major_locator(
        busdayaxis.MinuteLocator(byminute=[0, 30], keep_midnight_ticks=False)
    )
    ax.set_xlim(
        mdates.date2num(pd.Timestamp("2025-01-06 08:00")),
        mdates.date2num(pd.Timestamp("2025-01-06 13:00")),
    )

    ticks = ax.xaxis.get_major_locator()()
    times = [mdates.num2date(t).strftime("%H:%M") for t in ticks]
    # The 12:00 close is the right edge of the business time in view.
    assert times == ["09:00", "09:30", "10:00", "10:30", "11:00", "11:30", "12:00"]

    plt.close(fig)


def test_auto_date_locator_on_busday_axis():
    """AutoDateLocator produces ticks only on business days."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import pandas as pd

    import busdayaxis

    busdayaxis.register_scale()
    dates = pd.date_range("2025-01-01", periods=30, freq="D")
    fig, ax = plt.subplots()
    ax.plot(dates, range(len(dates)))
    ax.set_xscale("busday")
    ax.xaxis.set_major_locator(busdayaxis.AutoDateLocator())

    ticks = ax.xaxis.get_major_locator()()
    import numpy as np

    for t in ticks:
        d = mdates.num2date(t).replace(tzinfo=None)
        day64 = np.datetime64(d.date(), "D")
        assert np.is_busday(day64)

    plt.close(fig)


def test_locator_nonsingular():
    """BusdayLocator.nonsingular delegates to base locator."""
    import busdayaxis

    locator = busdayaxis.DayLocator()
    result = locator.nonsingular(0.0, 0.0)
    assert result[0] < result[1]  # should expand singular range


@pytest.mark.parametrize(
    ("bushours", "middle"),
    [
        ((9, 17), "13:00"),
        ([(9, 12), (13, 17)], "13:30"),  # 7 h: 3.5 h in, 30 min after lunch
        ([(9, 10), (13, 17)], "14:30"),  # 5 h: 2.5 h in
    ],
)
def test_mid_busday_locator_is_the_middle_of_business_time(bushours, middle):
    """The tick halves the day's width on the axis, lunch breaks left out."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import pandas as pd

    import busdayaxis

    dates = pd.date_range("2025-01-06", "2025-01-10 23:00", freq="h")
    fig, ax = plt.subplots()
    ax.plot(dates, range(len(dates)))
    ax.set_xscale("busday", bushours=bushours)
    locator = busdayaxis.MidBusdayLocator()
    locator.set_axis(ax.xaxis)
    ticks = mdates.num2date(locator())
    plt.close(fig)
    assert {f"{t:%H:%M}" for t in ticks} == {middle}
    assert {f"{t:%a}" for t in ticks} == {"Mon", "Tue", "Wed", "Thu", "Fri"}


def test_mid_busday_locator_at_the_start_of_lunch():
    """6 h with a 2 h lunch: 3 h in is 12:00, the same place as 14:00."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd

    import busdayaxis

    dates = pd.date_range("2025-01-06", "2025-01-10 23:00", freq="h")
    fig, ax = plt.subplots()
    ax.plot(dates, range(len(dates)))
    ax.set_xscale("busday", bushours=[(9, 12), (14, 17)])
    locator = busdayaxis.MidBusdayLocator()
    locator.set_axis(ax.xaxis)
    ticks = [mdates.num2date(t).replace(tzinfo=None) for t in locator()]
    (tick,) = [t for t in ticks if t.day == 7]
    plt.close(fig)
    busday_map = busdayaxis.BusdayMap(bushours=[(9, 12), (14, 17)])
    places = busday_map.to_busday(
        pd.to_datetime(["2025-01-07 09:00", "2025-01-07 17:00", tick])
    )
    np.testing.assert_allclose(places[2] - places[0], (places[1] - places[0]) / 2)


def test_mid_busday_locator_skips_days_without_data():
    """In data mode, a day without data (a halt) gets no tick."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import pandas as pd

    import busdayaxis

    stamps = pd.date_range("2025-01-06 09:00", "2025-01-10 16:00", freq="h")
    dates = stamps[(stamps.hour >= 9) & (stamps.hour < 17) & (stamps.day != 9)]
    fig, ax = plt.subplots()
    ax.plot(dates, range(len(dates)))
    ax.set_xscale("busday", bushours=(9, 17), data="auto")
    locator = busdayaxis.MidBusdayLocator()
    locator.set_axis(ax.xaxis)
    ticks = mdates.num2date(locator())
    plt.close(fig)
    assert [f"{t:%a %H:%M}" for t in ticks] == [
        "Mon 13:00",
        "Tue 13:00",
        # Wed: 09:00 to the gap mark, 7.5 h on the axis; the middle is 3.75 h in.
        "Wed 12:45",
        "Fri 13:00",
    ]


def _hour_ticks(locator, start, end, bushours=(9, 17)):
    """Return the ticks of *locator* on a busday axis viewing *start* to *end*."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd

    x = pd.date_range(start, end, freq="15min")
    fig, ax = plt.subplots()
    ax.plot(x, np.arange(len(x)))
    ax.set_xscale("busday", bushours=bushours)
    ax.set_xlim(
        mdates.date2num(pd.Timestamp(start)), mdates.date2num(pd.Timestamp(end))
    )
    ax.xaxis.set_major_locator(locator)
    fig.canvas.draw()
    ticks = [mdates.num2date(t).strftime("%a %H:%M") for t in ax.get_xticks()]
    plt.close(fig)
    return ticks


@pytest.mark.parametrize(
    ("byhour", "end", "expected"),
    [
        # The close at the right edge of the view gets its tick.
        (
            [9, 13, 17],
            "2025-01-07 17:00",
            ["Mon 09:00", "Mon 13:00", "Tue 09:00", "Tue 13:00", "Tue 17:00"],
        ),
        # Between two days, Mon 17:00 shares its place with Tue 09:00: no tick.
        ([13, 17], "2025-01-07 17:00", ["Mon 13:00", "Tue 13:00", "Tue 17:00"]),
        # The view ends at Wed 09:00, which has its own tick at Tue 17:00's place.
        (
            [9, 17],
            "2025-01-08 09:00",
            ["Mon 09:00", "Tue 09:00", "Wed 09:00"],
        ),
    ],
)
def test_close_tick_only_at_the_edge(byhour, end, expected):
    import busdayaxis

    locator = busdayaxis.HourLocator(byhour=byhour)
    assert _hour_ticks(locator, "2025-01-06 09:00", end) == expected


def test_close_tick_before_the_weekend():
    import busdayaxis

    locator = busdayaxis.HourLocator(byhour=range(9, 18, 2))
    ticks = _hour_ticks(locator, "2025-01-10 09:00", "2025-01-10 17:00")
    assert ticks == ["Fri 09:00", "Fri 11:00", "Fri 13:00", "Fri 15:00", "Fri 17:00"]


def test_set_tzinfo_has_no_effect_and_warns():
    """A locator time zone would shift the ticks off the wall-clock axis."""
    import zoneinfo

    import busdayaxis

    locator = busdayaxis.HourLocator(byhour=[10, 12, 14])
    with pytest.warns(UserWarning, match="no effect"):
        locator.set_tzinfo(zoneinfo.ZoneInfo("America/New_York"))
    ticks = _hour_ticks(locator, "2025-01-06 09:00", "2025-01-06 16:00")
    assert ticks == ["Mon 10:00", "Mon 12:00", "Mon 14:00"]


def test_set_tzinfo_utc_is_silent():
    import datetime as dt
    import warnings

    import busdayaxis

    locator = busdayaxis.HourLocator()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        locator.set_tzinfo(dt.timezone.utc)
        locator.set_tzinfo(None)
