"""Tests for the review nits before 0.4.0 on the Matplotlib side."""

import datetime as dt
import re
import types

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import busdayaxis
from busdayaxis import _locator, _scale, _utils

# ── bushours as any Mapping ───────────────────────────────────────────────────


def test_scale_accepts_any_mapping_for_bushours():
    hours = {"Mon": [(9, 12), (13, 17)], "Fri": (9, 13)}
    by_proxy = busdayaxis.BusdayScale(bushours=types.MappingProxyType(hours))
    by_dict = busdayaxis.BusdayScale(bushours=hours)
    x = mdates.date2num(
        [
            dt.datetime(2025, 1, 6, 10),
            dt.datetime(2025, 1, 6, 14),
            dt.datetime(2025, 1, 10, 12),
        ]
    )
    np.testing.assert_array_equal(
        by_proxy.get_transform().transform(x), by_dict.get_transform().transform(x)
    )
    # Monday: 3 + 4 business hours; Tuesday to Thursday 24 each; Friday 4.
    assert by_proxy.busday_map.bushours[0] == [(9.0, 12.0), (13.0, 17.0)]
    assert by_proxy.busday_map.bushours[4] == [(9.0, 13.0)]


def test_axis_with_mapping_bushours_draws_ticks():
    dates = pd.date_range("2025-01-06", "2025-01-10 17:00", freq="h")
    fig, ax = plt.subplots()
    ax.plot(dates, np.arange(len(dates)))
    ax.set_xscale("busday", bushours=types.MappingProxyType({"Mon": (9, 17)}))
    fig.canvas.draw()
    assert len(ax.get_xticks()) > 0
    plt.close(fig)


# ── MidBusdayLocator: tz has no effect ────────────────────────────────────────


def test_mid_busday_locator_ignores_tz():
    fig, ax = plt.subplots()
    ax.set_xscale("busday", bushours=(9, 17))
    vmin, vmax = mdates.date2num([dt.datetime(2025, 1, 3), dt.datetime(2025, 1, 8, 23)])
    ticks = {}
    for tz in (None, "Asia/Tokyo"):
        locator = busdayaxis.MidBusdayLocator(tz=tz)
        locator.set_axis(ax.xaxis)
        ticks[tz] = locator.tick_values(vmin, vmax)
    plt.close(fig)
    # Fri 3, Mon 6, Tue 7, Wed 8 January 2025; the middle of 9-17 is 13:00.
    expected = mdates.date2num(
        [dt.datetime(2025, 1, d, 13) for d in (3, 6, 7, 8)]
    ).tolist()
    assert ticks[None] == pytest.approx(expected, abs=1e-9)
    assert ticks["Asia/Tokyo"] == ticks[None]


# ── maxgap is business time ───────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("maxgap", "is_gap"),
    [
        (1.0, False),
        (0.3, True),
        (dt.timedelta(days=1), False),
        (dt.timedelta(hours=8), True),
    ],
)
def test_maxgap_counts_business_time(maxgap, is_gap):
    # Hourly points 09:00-16:00 on Mon 6, Tue 7 and Thu 9 January 2025; no
    # data on Wednesday. Tue 16:00 to Thu 09:00 is 41 calendar hours (1.7
    # days) but 9 business hours (0.375 units of 24 business hours).
    days = ["2025-01-06", "2025-01-07", "2025-01-09"]
    data = [pd.Timestamp(d) + pd.Timedelta(hours=h) for d in days for h in range(9, 17)]
    scale = busdayaxis.BusdayScale(bushours=(9, 17), data=data, maxgap=maxgap)
    x = mdates.date2num([dt.datetime(2025, 1, 7, 16), dt.datetime(2025, 1, 9, 9)])
    lo, hi = scale.get_transform().transform(x)
    # A gap shrinks to one typical step, 1 business hour; else 9 business hours.
    assert hi - lo == pytest.approx(1 / 24 if is_gap else 9 / 24)


# ── docstrings ────────────────────────────────────────────────────────────────

PUBLIC = [
    busdayaxis.BusdayScale,
    busdayaxis.BusdayLocator,
    busdayaxis.AutoDateLocator,
    busdayaxis.WeekdayLocator,
    busdayaxis.DayLocator,
    busdayaxis.HourLocator,
    busdayaxis.MinuteLocator,
    busdayaxis.SecondLocator,
    busdayaxis.MicrosecondLocator,
    busdayaxis.MidBusdayLocator,
    busdayaxis.BusdayAutoLocator,
    busdayaxis.BusdayConciseFormatter,
    busdayaxis.mark_gaps,
    busdayaxis.register_scale,
    busdayaxis.holidays_from_exchange,
]


def _parameters(obj):
    """Return the text of the Parameters section of *obj*'s docstring."""
    match = re.search(
        r"Parameters\n\s*-+\n(.*?)(?:\n\s*\n\s*[A-Z][a-z]+\n\s*-+\n|\Z)",
        obj.__doc__ or "",
        re.DOTALL,
    )
    return match.group(1) if match else ""


@pytest.mark.parametrize("obj", PUBLIC, ids=lambda o: o.__name__)
def test_parameter_descriptions_state_no_default(obj):
    assert "default" not in _parameters(obj).lower()


@pytest.mark.parametrize("obj", PUBLIC, ids=lambda o: o.__name__)
def test_docstrings_say_array_like(obj):
    assert "array-like" not in (obj.__doc__ or "").lower()


def test_busday_locator_documents_args_and_mid_locator_tz():
    assert "*args : " in busdayaxis.BusdayLocator.__doc__
    assert re.search(r"^\s*tz : ", busdayaxis.MidBusdayLocator.__doc__, re.MULTILINE)
    assert "is raised" not in busdayaxis.BusdayLocator.set_tzinfo.__doc__


def test_module_docstrings():
    for module in (_locator, _scale, _utils):
        assert module.__doc__


def test_scale_reexports_no_private_core_names():
    private = [
        n for n in vars(_scale) if n.startswith("_") and n in vars(busdayaxis._core)
    ]
    assert [n for n in private if not n.startswith("__")] == []
