"""bqplot adapter: `busdayaxis.bqplot.axis` and `link_zoom`."""

import numpy as np
import pytest

import busdayaxis
from busdayaxis import bqplot as bbqplot

bq = pytest.importorskip("bqplot")

DAYS = busdayaxis.BusdayMap()  # Mon-Fri, all day: one position per day
# A position is 24 hours of business time: an 8-hour day is 1/3, an hour 1/24.
HOURS = busdayaxis.BusdayMap(bushours=(9, 17))


def test_day_ticks_are_consecutive_business_days():
    # Wed 8 .. Wed 15 Jan 2025: the weekend 11-12 is cut out.
    settings = bbqplot.axis(DAYS, "2025-01-08", "2025-01-15", freq="D")
    values = settings["tick_values"]
    np.testing.assert_allclose(np.diff(values), [1, 1, 1, 1, 1])
    assert list(settings["tick_labels"].values()) == [
        "08",
        "09",
        "10",
        "13",
        "14",
        "15",
    ]
    assert settings["label"] == "2025-Jan"


def test_label_keys_are_written_as_javascript_writes_numbers():
    # Whole positions: JavaScript writes 14354, Python 14354.0.
    settings = bbqplot.axis(DAYS, "2025-01-08", "2025-01-10", freq="D")
    keys = list(settings["tick_labels"])
    assert keys == [str(int(v)) for v in settings["tick_values"]]
    assert all("." not in k for k in keys)


def test_js_key():
    assert bbqplot._js_key(3.0) == "3"
    assert bbqplot._js_key(-2.0) == "-2"
    assert bbqplot._js_key(0.5) == "0.5"
    assert bbqplot._js_key(4785.125) == "4785.125"


def test_hour_ticks_sit_one_24th_apart():
    # Thursday 9 Jan, 09:00 .. 12:00, every hour: 09 (day start), 10, 11, 12.
    settings = bbqplot.axis(HOURS, "2025-01-09 09:00", "2025-01-09 12:00", freq="h")
    np.testing.assert_allclose(np.diff(settings["tick_values"]), [1 / 24] * 3)
    assert list(settings["tick_labels"].values()) == [
        "Jan-09",
        "10:00",
        "11:00",
        "12:00",
    ]


def _axis() -> object:
    return bq.Axis(scale=bq.LinearScale())


def test_link_zoom_sets_the_full_range_first():
    axis = _axis()
    bbqplot.link_zoom(axis, DAYS, "2025-01-08", "2025-01-15", freq="D")
    assert list(axis.tick_labels.values()) == ["08", "09", "10", "13", "14", "15"]
    assert axis.label == "2025-Jan"


def test_link_zoom_follows_the_scale_range():
    axis = _axis()
    bbqplot.link_zoom(axis, HOURS, "2025-01-08 09:00", "2025-01-14 17:00")
    thu, fri = HOURS.to_busday(["2025-01-09 09:00", "2025-01-10 09:00"])
    axis.scale.min = float(thu)
    axis.scale.max = float(fri)  # Thursday 09:00 .. 17:00
    # Eight hours: hourly ticks; a day start carries the date.
    assert list(axis.tick_labels.values()) == [
        "Jan-09",
        *[f"{h}:00" for h in range(10, 17)],
        "Jan-10",
    ]
    np.testing.assert_allclose(axis.tick_values, thu + np.arange(9) / 24)
    assert axis.label == "2025-Jan-10"
    # A bound of None counts as the end of the full range.
    axis.scale.max = None
    assert "Jan-14" in axis.tick_labels.values()
    assert "Jan-08" not in axis.tick_labels.values()
    assert float(fri) in axis.tick_values


def test_unlink_stops_following():
    axis = _axis()
    unlink = bbqplot.link_zoom(axis, DAYS, "2025-01-08", "2025-01-15", freq="D")
    before = dict(axis.tick_labels)
    unlink()
    axis.scale.min = float(DAYS.to_busday("2025-01-13"))
    assert axis.tick_labels == before


def test_link_zoom_beyond_the_calendar_keeps_ticks():
    # Regression: a view past 1678-2262 (about 28 wheel steps out on a
    # 36-year daily chart) raised a NaT error and froze the ticks.
    axis = _axis()
    bbqplot.link_zoom(axis, DAYS, "1990-01-01", "2025-12-31")
    axis.scale.min = -1e6
    axis.scale.max = 1e6
    years = [int(label) for label in axis.tick_labels.values()]
    assert years
    assert min(years) >= 1678 and max(years) <= 2262


def test_link_zoom_ignores_a_nan_bound():
    axis = _axis()
    bbqplot.link_zoom(axis, DAYS, "2025-01-08", "2025-01-15", freq="D")
    before = dict(axis.tick_labels)
    axis.scale.min = float("nan")
    assert axis.tick_labels == before


def test_link_zoom_on_a_date_scale_raises_a_clear_error():
    # Regression: the error was "float() argument must be ... not
    # 'datetime.datetime'", from inside the observer.
    axis = bq.Axis(scale=bq.DateScale())
    with pytest.raises(TypeError, match="LinearScale"):
        bbqplot.link_zoom(axis, DAYS, "2025-01-08", "2025-01-15")


def test_link_zoom_keeps_the_title_on_zoom():
    # Regression: every pan or zoom replaced the axis label with the offset.
    axis = _axis()
    bbqplot.link_zoom(
        axis, HOURS, "2025-01-08 09:00", "2025-01-14 17:00", title="Time (CET)"
    )
    assert axis.label == "Time (CET), 2025-Jan"
    thu, fri = HOURS.to_busday(["2025-01-09 09:00", "2025-01-10 09:00"])
    axis.scale.min, axis.scale.max = float(thu), float(fri)
    assert axis.label == "Time (CET), 2025-Jan-10"
