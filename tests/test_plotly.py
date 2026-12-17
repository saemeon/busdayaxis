"""plotly adapter: `busdayaxis.plotly.rangebreaks` and `tickvals`."""

import numpy as np
import pandas as pd
import pytest

import busdayaxis
from busdayaxis import plotly as bplotly

# Breaks start 1 ms after the close (plotly hides [start, end)); in hours:
MS_H = 1 / 3_600_000


def _bounds(breaks):
    return [b["bounds"] for b in breaks]


# ── rangebreaks: patterns ────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("kwargs", "want"),
    [
        # Sat, Sun off; plotly counts from Sunday = 0: [Sat, Mon).
        ({}, [{"pattern": "day of week", "bounds": [6, 1]}]),
        # Fri, Sat off (Sun-Thu week): [Fri, Sun).
        (
            {"weekmask": "Sun Mon Tue Wed Thu"},
            [{"pattern": "day of week", "bounds": [5, 0]}],
        ),
        # Every day 9-17: the night, wrapping midnight.
        (
            {"weekmask": "1111111", "bushours": (9, 17)},
            [{"pattern": "hour", "bounds": [17 + MS_H, 9.0]}],
        ),
        (
            {"weekmask": "1111111", "bushours": [(9, 12), (13.5, 17)]},
            [
                {"pattern": "hour", "bounds": [12 + MS_H, 13.5]},
                {"pattern": "hour", "bounds": [17 + MS_H, 9.0]},
            ],
        ),
    ],
)
def test_one_kind_of_break_gives_patterns(kwargs, want):
    assert bplotly.rangebreaks(busdayaxis.BusdayMap(**kwargs)) == want


# ── rangebreaks: explicit breaks ─────────────────────────────────────────────


def test_off_hours_and_weekend_give_disjoint_date_breaks():
    # Thu 9 Jan 10:00 .. Tue 14 Jan 12:00, bushours 9-17, Mon-Fri: the nights
    # Thu-Fri and Mon-Tue, and Fri 17:00 .. Mon 09:00 in one break (no
    # overlapping weekend and night breaks: plotly.js issue 7270).
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    breaks = bplotly.rangebreaks(bmap, "2025-01-09 10:00", "2025-01-14 12:00")
    assert _bounds(breaks) == [
        ["2025-01-09 17:00:00.001000", "2025-01-10 09:00:00.000000"],
        ["2025-01-10 17:00:00.001000", "2025-01-13 09:00:00.000000"],
        ["2025-01-13 17:00:00.001000", "2025-01-14 09:00:00.000000"],
    ]


def test_holiday_joins_the_weekend():
    # Mon 13 Jan a holiday: Fri 17:00 .. Tue 09:00 is one break.
    bmap = busdayaxis.BusdayMap(bushours=(9, 17), holidays=["2025-01-13"])
    breaks = bplotly.rangebreaks(bmap, "2025-01-10 10:00", "2025-01-14 12:00")
    assert _bounds(breaks) == [
        ["2025-01-10 17:00:00.001000", "2025-01-14 09:00:00.000000"]
    ]


def test_whole_day_holiday_without_hours():
    bmap = busdayaxis.BusdayMap(holidays=["2025-01-08"])
    breaks = bplotly.rangebreaks(bmap, "2025-01-06", "2025-01-10")
    assert _bounds(breaks) == [
        ["2025-01-08 00:00:00.001000", "2025-01-09 00:00:00.000000"]
    ]


def test_data_gap_keeps_one_typical_step():
    # Hourly 09:00-16:00 on Mon and Wed. With data, every day and hour counts
    # unless set; the gap Mon 16:00 .. Wed 09:00 keeps one step (1 h), half
    # an hour next to each data point: Mon 16:30 .. Wed 08:30 is cut out.
    stamps = pd.DatetimeIndex(
        [
            *pd.date_range("2025-01-06 09:00", periods=8, freq="h"),
            *pd.date_range("2025-01-08 09:00", periods=8, freq="h"),
        ]
    )
    breaks = bplotly.rangebreaks(busdayaxis.BusdayMap(data=stamps))
    assert _bounds(breaks) == [
        ["2025-01-06 16:30:00.001000", "2025-01-08 08:30:00.000000"]
    ]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"bushours": (9, 17)},
        {"bushours": {"Mon": (9, 12), "Tue": (8, 18), "Fri": (9, 17)}},
        {"bushours": [(9, 12), (13, 17)], "holidays": ["2025-01-08", "2025-01-24"]},
    ],
)
def test_breaks_cut_out_exactly_the_collapsed_time(kwargs):
    # A time is inside a break if and only if the map collapses it (its
    # business time does not change just after it) and it is not the close.
    bmap = busdayaxis.BusdayMap(**kwargs)
    _assert_breaks_match_the_map(bmap)


def test_data_gap_and_nights_merge_into_disjoint_breaks():
    # Hourly 9-17, with Wed 15 Jan missing: the data gap overlaps the nights
    # on either side of it.
    stamps = pd.DatetimeIndex(
        [
            t
            for t in pd.date_range("2025-01-03 09:00", "2025-01-28 16:00", freq="h")
            if 9 <= t.hour < 17 and t.weekday() < 5 and t.day != 15
        ]
    )
    _assert_breaks_match_the_map(busdayaxis.BusdayMap(data=stamps, bushours=(9, 17)))


def _assert_breaks_match_the_map(bmap):
    lo, hi = np.datetime64("2025-01-03T13:00"), np.datetime64("2025-01-28T11:00")
    breaks = np.array(
        _bounds(bplotly.rangebreaks(bmap, lo, hi)), dtype="datetime64[us]"
    )
    assert np.all(breaks[1:, 0] > breaks[:-1, 1])  # sorted and disjoint
    t = np.arange(lo, hi, np.timedelta64(10, "m")).astype("datetime64[us]")
    inside = np.any((t[:, None] >= breaks[:, 0]) & (t[:, None] < breaks[:, 1]), axis=1)
    pos = bmap.to_busday(t)
    flat = np.isclose(
        bmap.to_busday(t + np.timedelta64(1, "m")), pos, rtol=0, atol=1e-9
    )
    # The close itself (business time rose just before it) stays visible.
    rose = pos - bmap.to_busday(t - np.timedelta64(1, "m")) > 1e-9
    at_close = flat & rose
    np.testing.assert_array_equal(inside, flat & ~at_close)


def test_explicit_breaks_need_a_range():
    with pytest.raises(ValueError, match="start and end"):
        bplotly.rangebreaks(busdayaxis.BusdayMap(bushours=(9, 17)))


def test_equal_spacing_has_no_rangebreaks():
    stamps = pd.date_range("2025-01-06", periods=5, freq="D")
    with pytest.raises(ValueError, match="spacing='equal'"):
        bplotly.rangebreaks(busdayaxis.BusdayMap(data=stamps, spacing="equal"))


# ── tickvals ─────────────────────────────────────────────────────────────────


def test_tickvals_on_a_date_axis_sit_at_the_session_open():
    # Day ticks are at 00:00, which a break hides; plotly gets 09:00.
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    settings = bplotly.tickvals(bmap, "2025-01-06 09:00", "2025-01-17 16:00")
    assert settings["tickvals"][:2] == [
        "2025-01-06 09:00:00.000000",
        "2025-01-07 09:00:00.000000",
    ]
    assert (
        settings["ticktext"]
        == bmap.ticks("2025-01-06 09:00", "2025-01-17 16:00").labels
    )
    assert settings["title"] == {"text": "2025-Jan"}


def test_tickvals_numeric_are_axis_positions():
    stamps = pd.date_range("2025-01-06 09:00", periods=40, freq="h")
    bmap = busdayaxis.BusdayMap(data=stamps, spacing="equal")
    settings = bplotly.tickvals(bmap, stamps[0], stamps[-1], numeric=True)
    ticks = bmap.ticks(stamps[0], stamps[-1])
    assert settings["tickvals"] == ticks.positions.tolist()
    assert settings["type"] == "linear"
    assert settings["range"] == bmap.to_busday(stamps[[0, -1]]).tolist()


def test_plotly_accepts_the_settings():
    go = pytest.importorskip("plotly.graph_objects")
    stamps = pd.date_range("2025-01-06 09:00", periods=40, freq="h")
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    fig = go.Figure(go.Scatter(x=stamps, y=np.arange(40)))
    fig.update_xaxes(
        rangebreaks=bplotly.rangebreaks(bmap, stamps[0], stamps[-1]),
        **bplotly.tickvals(bmap, stamps[0], stamps[-1]),
    )
    assert len(fig.layout.xaxis.rangebreaks) > 0
    assert fig.layout.xaxis.ticktext[0] == "Jan-06"


def test_plotly_adapter_does_not_import_plotly():
    import ast
    from pathlib import Path

    tree = ast.parse(Path(bplotly.__file__).read_text())
    names = {
        (n.module or "").split(".")[0]
        if isinstance(n, ast.ImportFrom)
        else a.name.split(".")[0]
        for n in ast.walk(tree)
        if isinstance(n, ast.Import | ast.ImportFrom)
        for a in n.names
    }
    assert "plotly" not in names
    assert "matplotlib" not in names


def test_rangebreaks_with_nothing_to_cut_is_empty():
    # Every day a business day, all day: no break, and no range needed.
    assert bplotly.rangebreaks(busdayaxis.BusdayMap(weekmask="1111111")) == []


@pytest.mark.parametrize(
    ("kwargs", "args"),
    [
        ({"bushours": (9, 17)}, ("2025-01-06 12:00", "2025-01-09 12:00")),  # explicit
        ({"bushours": (9, 17), "weekmask": "1111111"}, ()),  # hour pattern
    ],
)
def test_point_at_the_close_is_not_in_a_break(kwargs, args):
    # Bars are often stamped at the close. plotly hides [start, end) of a
    # break, so a break that starts at 17:00 hides the 17:00 point.
    breaks = bplotly.rangebreaks(busdayaxis.BusdayMap(**kwargs), *args)
    for b in breaks:
        start = b["bounds"][0]
        if "pattern" in b:
            assert start > 17  # hours
        else:
            assert np.datetime64(start) > np.datetime64(start[:10] + "T17:00")
