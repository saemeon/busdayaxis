"""The neutral core: `busdayaxis.BusdayMap` without Matplotlib."""

import ast
import datetime as dt
from pathlib import Path

import matplotlib.dates as mdates
import numpy as np
import pandas as pd
import pytest

import busdayaxis

SRC = Path(busdayaxis.__file__).parent

KWARGS = {
    "default": {},
    "9-17": {"bushours": (9, 17)},
    "lunch": {"bushours": [(9, 12), (13, 17)]},
    "fx": {"bushours": {"Sun": (22, 24), "Fri": (0, 22)}},
    "holidays": {"bushours": (9, 17), "holidays": ["2025-01-08"]},
}


def test_core_imports_no_plotting_library():
    tree = ast.parse((SRC / "_core.py").read_text())
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
    assert names <= {
        "__future__",
        "copy",
        "dataclasses",
        "datetime",
        "warnings",
        "collections",
        "typing",
        "re",
        "numpy",
    }, names


@pytest.mark.parametrize("kw", KWARGS.values(), ids=KWARGS.keys())
def test_map_and_scale_agree(kw):
    dates = pd.date_range("2025-01-03", "2025-01-14", freq="37min")
    bmap = busdayaxis.BusdayMap(**kw)
    scale = busdayaxis.BusdayScale(**kw)
    got = bmap.to_busday(dates)
    want = scale.get_transform().transform(mdates.date2num(dates))
    np.testing.assert_array_equal(got, want)


def test_to_busday_by_hand():
    # bushours 9-17 weigh a business day 8/24 = 1/3. Mon 6 Jan 2025 09:00 to
    # Tue 7 Jan 2025 13:00 is 8 h + 4 h of business time = 12/24 = 0.5 days.
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    p = bmap.to_busday(["2025-01-06 09:00", "2025-01-07 13:00"])
    assert p[1] - p[0] == pytest.approx(0.5)


def test_from_busday_inverts_to_busday():
    dates = np.array(["2025-01-06 10:15", "2025-01-08 16:59"], dtype="datetime64[us]")
    for kw in ({"bushours": (9, 17)}, {"data": dates, "spacing": "equal"}):
        bmap = busdayaxis.BusdayMap(**kw)
        np.testing.assert_array_equal(bmap.from_busday(bmap.to_busday(dates)), dates)


def test_nat_gives_nan():
    p = busdayaxis.BusdayMap().to_busday(np.array(["NaT"], dtype="datetime64[us]"))
    assert np.isnan(p[0])


def test_gaps_are_the_session_closes():
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    got = bmap.gaps("2025-01-09", "2025-01-14")  # Thu .. Tue
    want = np.array(
        ["2025-01-09 17:00", "2025-01-10 17:00", "2025-01-13 17:00"],
        dtype="datetime64[us]",
    )
    np.testing.assert_array_equal(got, want)


def test_touching_intervals_have_no_gap_between_them():
    # 12:00 ends one interval and opens the next: no time is cut there.
    bmap = busdayaxis.BusdayMap(bushours=[(9, 12), (12, 17)])
    got = bmap.gaps("2025-01-09", "2025-01-10 23:00")  # Thu, Fri
    want = np.array(["2025-01-09 17:00", "2025-01-10 17:00"], dtype="datetime64[us]")
    np.testing.assert_array_equal(got, want)


def test_filter_ticks_drops_off_hours_and_keeps_day_starts():
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    ticks = [
        "2025-01-10 00:00",
        "2025-01-10 08:00",
        "2025-01-10 12:00",
        "2025-01-11 00:00",
        "2025-01-11 12:00",
    ]  # Fri, Sat
    days = bmap._filter_ticks(ticks, day_level=True)
    hours = bmap._filter_ticks(ticks, day_level=False)
    assert [str(d)[:16] for d in days] == ["2025-01-10T00:00", "2025-01-10T12:00"]
    assert [str(d)[:16] for d in hours] == ["2025-01-10T12:00"]


def test_with_data_keeps_the_weekmask():
    dates = pd.date_range("2025-01-06 09:00", periods=8, freq="h")
    bmap = busdayaxis.BusdayMap(bushours=(9, 17)).with_data(dates)
    assert bmap._knots is not None
    assert bmap._busday_kwargs["weekmask"] == "1111100"


def test_data_string_is_refused():
    with pytest.raises(ValueError, match="data"):
        busdayaxis.BusdayMap(data="auto")


def test_python_datetimes_are_accepted():
    bmap = busdayaxis.BusdayMap()
    a = bmap.to_busday([dt.datetime(2025, 1, 6, 12)])
    b = bmap.to_busday(np.array(["2025-01-06T12:00"], dtype="datetime64[us]"))
    np.testing.assert_array_equal(a, b)
