"""pyqtgraph adapter: `busdayaxis.pyqtgraph.BusdayAxisItem`, offscreen."""

import datetime as dt
import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pg = pytest.importorskip(
    "pyqtgraph", reason="pyqtgraph or a Qt binding (PySide6, PyQt6) is missing"
)

import busdayaxis  # noqa: E402
from busdayaxis.pyqtgraph import BusdayAxisItem  # noqa: E402

APP = pg.mkQApp()
BMAP = busdayaxis.BusdayMap(bushours=(9, 17))
DAY = 8 / 24  # one business day of 09:00-17:00, in axis units
# The map's positions differ from exact ones by about 2e-8 days (float sums
# over the calendar): views get this margin, comparisons this tolerance.
EPS = 1e-6


def _pos(date: str) -> float:
    """Axis position of *date*, by hand: business days since 1970 times DAY.

    For a time within business hours; 00:00 sits on the session open.
    """
    d = np.datetime64(date, "m")
    day = d.astype("datetime64[D]")
    hours = (d - day).astype(int) / 60
    hours = min(max(hours, 9), 17) - 9
    return np.busday_count("1970-01-01", day) * DAY + hours / 24


def _view(axis: BusdayAxisItem, start: str, end: str, size: float) -> tuple:
    levels = axis.tickValues(_pos(start) - EPS, _pos(end) + EPS, size)
    assert len(levels) == 1
    _spacing, values = levels[0]
    return values, axis.tickStrings(values, 1.0, _spacing)


def test_week_view_has_one_tick_per_business_day():
    axis = BusdayAxisItem(BMAP)
    values, labels = _view(axis, "2025-01-08 09:00", "2025-01-14 16:00", 800)
    days = ["2025-01-08", "2025-01-09", "2025-01-10", "2025-01-13", "2025-01-14"]
    np.testing.assert_allclose(values, [_pos(d) for d in days], atol=EPS, rtol=0)
    assert labels == ["08", "09", "10", "13", "14"]
    assert axis.offset == "2025-Jan"
    assert axis.labelText == "2025-Jan"


def test_one_day_view_has_hourly_ticks():
    axis = BusdayAxisItem(BMAP)
    values, labels = _view(axis, "2025-01-08 09:00", "2025-01-08 17:00", 800)
    hours = [f"2025-01-08 {h:02d}:00" for h in range(9, 18)]
    np.testing.assert_allclose(values, [_pos(h) for h in hours], atol=EPS, rtol=0)
    # 17:00 is where Thursday opens: that tick names the day.
    assert labels == ["Jan-08"] + [f"{h:02d}:00" for h in range(10, 17)] + ["Jan-09"]


def test_short_axis_has_fewer_ticks():
    axis = BusdayAxisItem(BMAP)
    # 400 px / 80 px per label: at most 5 ticks. The view is a hair over
    # 8 hours, more than 2 h * (5 - 1), so every third hour.
    values, labels = _view(axis, "2025-01-08 09:00", "2025-01-08 17:00", 400)
    hours = [f"2025-01-08 {h:02d}:00" for h in (9, 12, 15, 17)]
    np.testing.assert_allclose(values, [_pos(h) for h in hours], atol=EPS, rtol=0)
    assert labels == ["Jan-08", "12:00", "15:00", "Jan-09"]


def test_ticks_follow_pan():
    axis = BusdayAxisItem(BMAP)
    first, _ = _view(axis, "2025-01-08 09:00", "2025-01-08 17:00", 800)
    # One business day later: Thursday, then the weekend is skipped.
    later, labels = _view(axis, "2025-01-10 09:00", "2025-01-10 17:00", 800)
    np.testing.assert_allclose(np.subtract(later, first), 2 * DAY, atol=EPS)
    assert labels[0] == "Jan-10"


def test_reversed_and_empty_range():
    axis = BusdayAxisItem(BMAP)
    lo, hi = _pos("2025-01-08 09:00"), _pos("2025-01-14 17:00")
    assert axis.tickValues(hi, lo, 800) == axis.tickValues(lo, hi, 800)
    assert axis.tickValues(lo, lo, 800) == []


def test_view_beyond_calendar_is_clipped():
    axis = BusdayAxisItem(BMAP, label_spacing=100)
    values, labels = _view(axis, "1600-01-01", "2400-01-01", 800)
    assert labels[0] == "1700"
    assert all(np.isfinite(values))


def test_fmt_labels_every_tick():
    axis = BusdayAxisItem(BMAP, fmt="%d.%m.")
    _, labels = _view(axis, "2025-01-08 09:00", "2025-01-14 16:00", 800)
    assert labels == ["08.01.", "09.01.", "10.01.", "13.01.", "14.01."]


def test_tick_strings_of_other_values():
    axis = BusdayAxisItem(BMAP)
    values = [_pos("2025-01-09 09:00"), _pos("2025-01-09 13:00")]
    assert axis.tickStrings(values, 1.0, 1.0) == ["09:00", "13:00"]


def test_show_offset_false_keeps_label():
    axis = BusdayAxisItem(BMAP, show_offset=False)
    axis.setLabel("time")
    _view(axis, "2025-01-08 09:00", "2025-01-14 16:00", 800)
    assert axis.offset == "2025-Jan"
    assert axis.labelText == "time"


def test_datetime_at():
    axis = BusdayAxisItem(BMAP)
    got = axis.datetime_at(_pos("2025-01-09 10:30"))
    assert abs(got - dt.datetime(2025, 1, 9, 10, 30)) < dt.timedelta(milliseconds=10)
    assert axis.datetime_at(1e9) is None


def test_label_spacing_must_be_positive():
    with pytest.raises(ValueError, match="label_spacing"):
        BusdayAxisItem(BMAP, label_spacing=0)


def test_in_plot_widget():
    """The axis draws in a real plot and its ticks follow the view."""
    axis = BusdayAxisItem(BMAP)
    widget = pg.PlotWidget(axisItems={"bottom": axis})
    widget.resize(800, 300)
    x = BMAP.to_busday(np.arange("2025-01-08T09", "2025-01-14T17", dtype="M8[h]"))
    widget.plot(x, np.arange(len(x)))
    widget.setXRange(_pos("2025-01-08 09:00"), _pos("2025-01-08 17:00"), padding=0)
    image = widget.grab()
    assert not image.isNull()
    _, labels = _view(axis, "2025-01-08 09:00", "2025-01-08 17:00", axis.width())
    assert "12:00" in labels or "13:00" in labels


def test_freq_fixes_the_tick_frequency():
    # Without freq, a one-day view gets hourly ticks. With "4h", the ticks
    # are the clock hours 00, 04, ... : 00:00 at the open, 04:00 and 08:00
    # are closed, 12:00 stays, and 16:00 is left out, one business hour
    # before Thursday's tick at 17:00.
    axis = BusdayAxisItem(BMAP, freq="4h")
    values, labels = _view(axis, "2025-01-08 09:00", "2025-01-08 17:00", 800)
    hours = ["2025-01-08 09:00", "2025-01-08 12:00", "2025-01-09 09:00"]
    np.testing.assert_allclose(values, [_pos(h) for h in hours], atol=EPS, rtol=0)
    assert labels == ["Jan-08", "12:00", "Jan-09"]


def test_view_to_a_session_close_names_that_day():
    # Regression: Wed 17:00 and Thu 09:00 share a position, and the end of
    # the view was read as Thursday: offset "2025-Jan-09".
    axis = BusdayAxisItem(BMAP)
    axis.tickValues(_pos("2025-01-08 09:00"), _pos("2025-01-08 17:00"), 800)
    assert axis.offset == "2025-Jan-08"


def test_year_of_a_dropped_edge_label_moves_to_the_offset():
    # Regression: the view of 2024 has its first tick, labelled "2024", on
    # the left edge, where pyqtgraph does not draw it; the other labels are
    # month names and the offset was empty, so no label named the year.
    axis = BusdayAxisItem(BMAP)
    axis.tickValues(_pos("2024-01-01 09:00"), _pos("2024-12-31 17:00"), 800)
    assert axis.offset == "2024"


def test_label_row_is_kept_from_the_start():
    # Regression: the row appeared during the first paint, so a first frame
    # or an export drew the offset over the tick labels, and the plot moved
    # whenever the offset came or went.
    axis = BusdayAxisItem(BMAP)
    assert axis.label.isVisible()
    axis.tickValues(_pos("2015-01-02 09:00"), _pos("2024-12-31 17:00"), 800)
    assert axis.offset == ""
    assert axis.label.isVisible()


def test_title_stays_before_the_offset():
    axis = BusdayAxisItem(BMAP, title="Time")
    assert axis.labelText == "Time"
    _view(axis, "2025-01-08 09:00", "2025-01-14 16:00", 800)
    assert axis.labelText == "Time, 2025-Jan"
