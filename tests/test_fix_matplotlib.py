"""Regression tests for the Matplotlib part (review before 0.4.0)."""

import subprocess
import sys
import textwrap

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import busdayaxis

# ── wrapper locators: docstrings on the class ─────────────────────────────────

WRAPPERS = [
    "AutoDateLocator",
    "WeekdayLocator",
    "DayLocator",
    "HourLocator",
    "MinuteLocator",
    "SecondLocator",
    "MicrosecondLocator",
]


@pytest.mark.parametrize("name", WRAPPERS)
def test_wrapper_locator_has_class_docstring(name):
    # Sphinx (autoclass_content "class") and help() read the class docstring.
    doc = getattr(busdayaxis, name).__doc__
    assert doc is not None
    assert doc.startswith(f"Business-day-aware `matplotlib.dates.{name}`")
    assert "keep_midnight_ticks" in doc
    assert "base_locator" not in doc


# ── mark_gaps: marks are updated in place on a view change ───────────────────


def _week_ax():
    """Return (fig, ax): hourly data Mon 6 to Fri 10 Jan 2025, bushours 9-17."""
    dates = pd.date_range("2025-01-06", periods=5 * 24, freq="h")
    fig, ax = plt.subplots()
    ax.plot(dates, range(len(dates)))
    ax.set_xscale("busday", bushours=(9, 17))
    ax.set_xlim(
        mdates.date2num(pd.Timestamp("2025-01-06")),
        mdates.date2num(pd.Timestamp("2025-01-10 23:59")),
    )
    return fig, ax


# Session closes Tue 7 to Fri 10 Jan 2025, 17:00. 2025-01-07 is day 20095
# since 1970-01-01, and 17:00 is 17/24 of a day.
CLOSES_TUE_TO_FRI = [20095 + k + 17 / 24 for k in range(4)]


@pytest.mark.parametrize(("style", "per_gap"), [("vline", 1), ("broken", 2)])
def test_mark_gaps_reuses_artists_on_view_change(style, per_gap):
    fig, ax = _week_ax()
    marks = busdayaxis.mark_gaps(ax, style=style)
    assert len(marks) == 5 * per_gap  # closes Mon to Fri
    before = list(marks)  # keeps them alive, so no id is used twice
    ax.set_xlim(
        mdates.date2num(pd.Timestamp("2025-01-07")),
        mdates.date2num(pd.Timestamp("2025-01-10 23:59")),
    )
    assert len(marks) == 4 * per_gap
    # A pan must not build new artists: that cost about 1 s for 20 years.
    assert {id(a) for a in marks} <= {id(a) for a in before}
    xs = sorted(float(a.get_xdata()[0]) for a in marks)
    np.testing.assert_allclose(xs, sorted(CLOSES_TUE_TO_FRI * per_gap), atol=1e-9)
    # The surplus mark is removed from the axes; the data line stays.
    assert len(ax.lines) == 1 + 4 * per_gap
    plt.close(fig)


def test_mark_gaps_both_after_view_change():
    fig, ax = _week_ax()
    marks = busdayaxis.mark_gaps(ax, style="both", color="red")
    ax.set_xlim(
        mdates.date2num(pd.Timestamp("2025-01-07")),
        mdates.date2num(pd.Timestamp("2025-01-10 23:59")),
    )
    # 4 vlines first, then a bottom and a top slash for each gap.
    assert len(marks) == 12
    vlines, slashes = marks[:4], marks[4:]
    np.testing.assert_allclose(
        [a.get_xdata()[0] for a in vlines], CLOSES_TUE_TO_FRI, atol=1e-9
    )
    assert all(list(a.get_ydata()) == [0, 1] for a in vlines)
    assert [float(a.get_ydata()[0]) for a in slashes] == [0.0, 1.0] * 4
    assert all(a.get_color() == "red" for a in marks)
    # Zoom out again: new marks for the new gaps, with the same style.
    ax.set_xlim(
        mdates.date2num(pd.Timestamp("2025-01-06")),
        mdates.date2num(pd.Timestamp("2025-01-10 23:59")),
    )
    assert len(marks) == 15
    assert all(a.get_color() == "red" for a in marks)
    assert len(ax.lines) == 1 + 15
    plt.close(fig)


# ── BusdayConciseFormatter: NaN ───────────────────────────────────────────────


def test_formatter_returns_empty_label_for_nan():
    fmt = busdayaxis.BusdayConciseFormatter()
    assert fmt(np.nan) == ""
    assert fmt.format_data_short(np.nan) == ""
    # 20094 is Mon 6 Jan 2025 00:00.
    labels = busdayaxis.BusdayConciseFormatter("%Y-%m-%d").format_ticks(
        [20094.0, np.nan]
    )
    assert labels == ["2025-01-06", ""]
    assert busdayaxis.BusdayConciseFormatter().format_ticks([np.nan]) == [""]


# ── guard: the private Matplotlib API that the locators read ──────────────────


def test_matplotlib_axis_keeps_its_scale_in_private_attribute():
    # The locators and mark_gaps read axis._scale, a private Matplotlib name.
    # If Matplotlib renames it, this test fails first.
    fig, ax = plt.subplots()
    ax.set_xscale("busday", bushours=(9, 17))
    assert isinstance(ax.xaxis._scale, busdayaxis.BusdayScale)
    plt.close(fig)


# ── without Matplotlib ────────────────────────────────────────────────────────


def test_all_lists_core_and_matplotlib_names():
    # __init__ lists the Matplotlib names twice: in _MATPLOTLIB_NAMES and __all__.
    core = {"BusdayMap", "__version__", "holidays_from_exchange"}
    assert set(busdayaxis.__all__) == core | set(busdayaxis._MATPLOTLIB_NAMES)
    assert len(busdayaxis.__all__) == len(set(busdayaxis.__all__))


def test_star_import_without_matplotlib():
    code = textwrap.dedent(
        """
        import sys
        sys.modules["matplotlib"] = None
        import busdayaxis

        namespace = {}
        exec("from busdayaxis import *", namespace)
        assert "BusdayMap" in namespace
        assert "holidays_from_exchange" in namespace
        assert "mark_gaps" not in namespace
        assert "mark_gaps" not in busdayaxis.__all__
        try:
            busdayaxis.BusdayScale
        except ImportError as error:
            assert "pip install 'busdayaxis[matplotlib]'" in str(error), error
        else:
            raise AssertionError("no error")
        print("ok")
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "ok"
