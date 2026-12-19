"""Regressions of the core (`busdayaxis._core`) for the nits of the 0.4.0 review."""

import types
import warnings

import numpy as np
import pandas as pd
import pytest

import busdayaxis


def _d(values):
    return np.array(values, dtype="datetime64[us]")


# ── bushours accepts any Mapping ─────────────────────────────────────────────


def test_bushours_accepts_a_mapping_proxy():
    # Mon 09:00-17:00; Tue-Fri keep the whole day: Mon 00:00 to Tue 00:00 is
    # 8 business hours.
    bmap = busdayaxis.BusdayMap(bushours=types.MappingProxyType({"Mon": (9, 17)}))
    p = bmap.to_busday(_d(["2025-01-06T00:00", "2025-01-07T00:00"]))
    assert p[1] - p[0] == pytest.approx(8 / 24)
    np.testing.assert_array_equal(bmap.weekmask, [1, 1, 1, 1, 1, 0, 0])


# ── Data mode: a start of only NaT is no range ───────────────────────────────


def test_ticks_with_only_nat_raise_the_range_error():
    dates = pd.date_range("2025-01-06 09:00", periods=8, freq="h")
    bmap = busdayaxis.BusdayMap(data=dates)
    with pytest.raises(ValueError, match="Pass the range"):
        bmap.ticks(_d(["NaT", "NaT"]))


# ── maxticks ────────────────────────────────────────────────────


def test_maxticks_below_one_raises():
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    with pytest.raises(ValueError, match="maxticks"):
        bmap.ticks("2025-01-06", "2025-01-20", minticks=0, maxticks=0)


# ── A business day without business hours is closed ─────────────────────────

# Mon and Fri 09:00-17:00, Tue-Thu the whole day, Sat and Sun no hours.
_HOURS = {"Mon": (9, 17), "Fri": (9, 17)}


def test_weekday_without_hours_is_closed():
    bmap = busdayaxis.BusdayMap(bushours=_HOURS, weekmask="1111111")
    np.testing.assert_array_equal(bmap.weekmask, [1, 1, 1, 1, 1, 0, 0])
    ticks = bmap.ticks("2025-01-06", "2025-01-20", freq="D")
    expected = [f"2025-01-{d:02d}" for d in (6, 7, 8, 9, 10, 13, 14, 15, 16, 17, 20)]
    np.testing.assert_array_equal(ticks.dates, _d(expected))
    assert np.all(np.diff(ticks.positions) > 0)


def test_weekday_without_hours_keeps_its_positions():
    # Sat has no hours: Sat 12:00 lies on Fri 17:00, which is Mon 09:00.
    bmap = busdayaxis.BusdayMap(bushours=_HOURS, weekmask="1111111")
    p = bmap.to_busday(_d(["2025-01-10T17:00", "2025-01-11T12:00", "2025-01-13T09:00"]))
    assert p[0] == p[1] == p[2]


def test_week_without_business_hours_raises():
    with pytest.raises(ValueError, match="weekmask"):
        busdayaxis.BusdayMap(bushours={"Mon": (9, 17)}, weekmask="0000011")


# ── repr ─────────────────────────────────────────────────────────────────────


def test_repr_names_the_settings():
    bmap = busdayaxis.BusdayMap(
        bushours=(9, 17), holidays=["2025-01-01", "2025-12-25", "2025-12-26"]
    )
    assert repr(bmap) == (
        "BusdayMap(weekmask='1111100', holidays=3 dates, bushours=(9, 17))"
    )


def test_repr_of_dict_bushours():
    bmap = busdayaxis.BusdayMap(bushours={"Mon": (9.5, 12), "Tue": [(9, 12), (13, 17)]})
    assert repr(bmap) == (
        "BusdayMap(weekmask='1111100', bushours={'Mon': (9.5, 12), "
        "'Tue': [(9, 12), (13, 17)], 'Wed': (0, 24), 'Thu': (0, 24), "
        "'Fri': (0, 24)})"
    )


def test_repr_in_data_mode():
    # 60 business days with 8 hourly points each: 480 points.
    days = pd.bdate_range("2025-01-06", periods=60)
    dates = (days.repeat(8) + pd.to_timedelta(np.tile(range(9, 17), 60), "h")).values
    bmap = busdayaxis.BusdayMap(data=dates, spacing="equal")
    assert repr(bmap) == (
        "BusdayMap(weekmask='1111100', bushours=(0, 24), data=480 points, "
        "spacing='equal')"
    )


# ── The data-mode warning names the caller's line ───────────────────────────


def test_data_warning_names_the_caller():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        bmap = busdayaxis.BusdayMap(data=_d(["2025-01-06T09:00"]))
        bmap.with_data(_d(["2025-01-06T09:00"]))
    assert [w.filename for w in caught] == [__file__, __file__]


# ── Public properties ────────────────────────────────────────────────────────


def test_properties_match_numpy():
    holidays = ["2025-01-04", "2025-01-01", "2025-12-25"]  # 2025-01-04 is a Sat
    bmap = busdayaxis.BusdayMap(bushours=(9, 17), holidays=holidays)
    cal = np.busdaycalendar(weekmask="1111100", holidays=holidays)
    assert bmap.weekmask.dtype == bool
    np.testing.assert_array_equal(bmap.weekmask, cal.weekmask)
    assert bmap.holidays.dtype == np.dtype("datetime64[D]")
    np.testing.assert_array_equal(bmap.holidays, _d(["2025-01-01", "2025-12-25"]))
    assert bmap.bushours == {wd: [(9.0, 17.0)] for wd in range(7)}
    assert bmap.spacing == "time"
    assert bmap.data is None


def test_properties_from_busdaycal():
    cal = np.busdaycalendar(weekmask="1111110", holidays=["2025-01-01"])
    bmap = busdayaxis.BusdayMap(busdaycal=cal)
    np.testing.assert_array_equal(bmap.weekmask, [1, 1, 1, 1, 1, 1, 0])
    np.testing.assert_array_equal(bmap.holidays, cal.holidays)


def test_data_property():
    dates = pd.date_range("2025-01-06 09:00", periods=8, freq="h")
    bmap = busdayaxis.BusdayMap(data=dates, spacing="equal")
    np.testing.assert_array_equal(bmap.data, dates.values.astype("datetime64[us]"))
    assert bmap.spacing == "equal"
    again = busdayaxis.BusdayMap().with_data(dates[:4])
    assert len(again.data) == 4


def test_properties_are_read_only():
    bmap = busdayaxis.BusdayMap(bushours=(9, 17), holidays=["2025-01-01"])
    for name in ("weekmask", "holidays", "bushours", "spacing", "data"):
        with pytest.raises(AttributeError):
            setattr(bmap, name, None)
    bmap.weekmask[:] = False
    bmap.holidays[:] = np.datetime64("2025-02-03")
    bmap.bushours[0].append((20.0, 21.0))
    assert bmap.weekmask.sum() == 5
    assert bmap.holidays[0] == np.datetime64("2025-01-01")
    assert bmap.bushours[0] == [(9.0, 17.0)]
