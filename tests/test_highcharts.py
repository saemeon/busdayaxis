"""Highcharts adapter: `busdayaxis.highcharts.breaks`, `tick_positions`, `to_ms`.

Expected values by hand. A day is 86_400_000 ms, an hour 3_600_000 ms. The
weekly pattern is anchored at Monday 1970-01-05, 4 days after the epoch:
Monday 00:00 is 345_600_000 ms.
"""

import itertools

import numpy as np
import pandas as pd
import pytest

import busdayaxis
from busdayaxis import highcharts as bhighcharts

H = 3_600_000
DAY = 24 * H
WEEK = 7 * DAY
MON = 4 * DAY  # 1970-01-05 00:00


def _brk(a, b, repeat=None):
    out = {"from": a, "to": b, "breakSize": 0}
    if repeat is not None:
        out["repeat"] = repeat
    return out


# ── to_ms ────────────────────────────────────────────────────────────────────


def test_to_ms():
    # 2025-01-01 is 20089 days after 1970-01-01 (55 years, 14 leap days).
    assert bhighcharts.to_ms(["1970-01-01T00:00:01", "2025-01-01"]) == [
        1000,
        20089 * DAY,
    ]


# ── breaks: the weekly pattern ───────────────────────────────────────────────


@pytest.mark.parametrize(
    ("kwargs", "want"),
    [
        # Sat, Sun off: Sat 00:00 (day 5) to Mon 00:00 (day 7), every week.
        ({}, [_brk(MON + 5 * DAY, MON + 7 * DAY, WEEK)]),
        # Fri, Sat off: Fri 00:00 to Sun 00:00.
        (
            {"weekmask": "Sun Mon Tue Wed Thu"},
            [_brk(MON + 4 * DAY, MON + 6 * DAY, WEEK)],
        ),
        # Every day 9-17: one night break, repeated daily.
        (
            {"weekmask": "1111111", "bushours": (9, 17)},
            [_brk(MON + 17 * H, MON + DAY + 9 * H, DAY)],
        ),
        # Every day with a lunch break: lunch and night, daily.
        (
            {"weekmask": "1111111", "bushours": [(9, 12), (13.5, 17)]},
            [
                _brk(MON + 12 * H, MON + 13.5 * H, DAY),
                _brk(MON + 17 * H, MON + DAY + 9 * H, DAY),
            ],
        ),
        # Every day, all day: nothing to cut out.
        ({"weekmask": "1111111"}, []),
    ],
)
def test_breaks_pattern(kwargs, want):
    got = bhighcharts.breaks(busdayaxis.BusdayMap(**kwargs))
    assert got == want


def test_breaks_weekdays_9_to_17():
    # Four nights Mon-Thu, then Fri 17:00 to Mon 09:00: the Monday morning
    # (00:00-09:00) joins the weekend across the week end.
    got = bhighcharts.breaks(busdayaxis.BusdayMap(bushours=(9, 17)))
    nights = [
        _brk(MON + d * DAY + 17 * H, MON + (d + 1) * DAY + 9 * H, WEEK)
        for d in range(4)
    ]
    weekend = _brk(MON + 4 * DAY + 17 * H, MON + 7 * DAY + 9 * H, WEEK)
    assert got == [*nights, weekend]


def test_breaks_per_day_hours_are_weekly():
    # Friday closes at 13:00, the other days at 17:00: not one daily shape.
    bmap = busdayaxis.BusdayMap(
        bushours={0: (9, 17), 1: (9, 17), 2: (9, 17), 3: (9, 17), 4: (9, 13)}
    )
    got = bhighcharts.breaks(bmap)
    assert all(b["repeat"] == WEEK for b in got)
    assert got[-1] == _brk(MON + 4 * DAY + 13 * H, MON + 7 * DAY + 9 * H, WEEK)


# ── breaks: holidays and data gaps ───────────────────────────────────────────


def _ms(s):
    return int(np.datetime64(s, "ms").astype(np.int64))


def test_breaks_holiday_adds_its_sessions():
    # Monday 2025-01-20 off: the weekly breaks already cut out the weekend
    # before and the night after, so one break adds its 09:00-17:00.
    bmap = busdayaxis.BusdayMap(bushours=(9, 17), holidays=["2025-01-20"])
    got = bhighcharts.breaks(bmap, "2025-01-16", "2025-01-22")
    assert got[:5] == bhighcharts.breaks(busdayaxis.BusdayMap(bushours=(9, 17)))
    assert got[5:] == [_brk(_ms("2025-01-20T09:00"), _ms("2025-01-20T17:00"))]


def test_breaks_holiday_with_lunch():
    # The lunch break of the holiday is in the weekly pattern already.
    bmap = busdayaxis.BusdayMap(bushours=[(9, 12), (13.5, 17)], holidays=["2025-01-20"])
    got = bhighcharts.breaks(bmap, "2025-01-16", "2025-01-22")
    assert [b for b in got if "repeat" not in b] == [
        _brk(_ms("2025-01-20T09:00"), _ms("2025-01-20T12:00")),
        _brk(_ms("2025-01-20T13:30"), _ms("2025-01-20T17:00")),
    ]


def test_breaks_holiday_on_weekend_adds_nothing():
    bmap = busdayaxis.BusdayMap(holidays=["2025-01-18"])  # A Saturday.
    got = bhighcharts.breaks(bmap, "2025-01-13", "2025-01-24")
    assert got == [_brk(MON + 5 * DAY, MON + 7 * DAY, WEEK)]


def test_breaks_busdaycal_holidays():
    cal = np.busdaycalendar(holidays=["2025-01-20"])
    got = bhighcharts.breaks(
        busdayaxis.BusdayMap(busdaycal=cal), "2025-01-16", "2025-01-22"
    )
    assert got[1:] == [_brk(_ms("2025-01-20"), _ms("2025-01-21"))]


def test_breaks_data_gap():
    # Hourly data, none from 10:00 to 15:00. The gap keeps one typical step
    # (half an hour at each side): the break is 10:30 to 14:30. Data mode
    # keeps all hours; the data has no weekend point, so the weekend (Sat
    # 00:00 to Mon 00:00, every week) is a break as well.
    dates = pd.date_range("2025-01-06 00:00", "2025-01-06 10:00", freq="h").append(
        pd.date_range("2025-01-06 15:00", "2025-01-06 20:00", freq="h")
    )
    got = bhighcharts.breaks(busdayaxis.BusdayMap(data=dates))
    week = 7 * 86_400_000
    assert got == [
        _brk(_ms("1970-01-10T00:00"), _ms("1970-01-12T00:00"), repeat=week),
        _brk(_ms("2025-01-06T10:30"), _ms("2025-01-06T14:30")),
    ]


def test_breaks_data_gap_over_night_does_not_overlap_the_pattern():
    # Sessions 9-17; data stops Mon 16:00 and starts again Wed 10:00. The gap
    # cut (Mon 16:30 to Wed 09:30) crosses two nights; only the parts outside
    # the nightly breaks are added.
    dates = pd.date_range("2025-01-06 09:00", "2025-01-06 16:00", freq="h").append(
        pd.date_range("2025-01-08 10:00", "2025-01-08 16:00", freq="h")
    )
    bmap = busdayaxis.BusdayMap(bushours=(9, 17), weekmask="1111100", data=dates)
    extras = [b for b in bhighcharts.breaks(bmap) if "repeat" not in b]
    assert extras == [
        _brk(_ms("2025-01-06T16:30"), _ms("2025-01-06T17:00")),
        _brk(_ms("2025-01-07T09:00"), _ms("2025-01-07T17:00")),
        _brk(_ms("2025-01-08T09:00"), _ms("2025-01-08T09:30")),
    ]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"bushours": (9, 17), "holidays": ["2025-01-20", "2025-02-03"]},
        {"bushours": [(9, 12), (13.5, 17)], "holidays": ["2025-01-31"]},
        {"bushours": {0: (9, 17), 4: (9, 13)}, "holidays": ["2025-01-24"]},
        {"weekmask": "1111111", "bushours": (8, 20), "holidays": ["2025-01-25"]},
    ],
)
def test_breaks_never_overlap(kwargs):
    # Expand the repeats over the range: no two breaks overlap, and no
    # business time lies in a break (to_busday is flat over each one).
    bmap = busdayaxis.BusdayMap(**kwargs)
    lo, hi = _ms("2025-01-13"), _ms("2025-02-10")
    got = bhighcharts.breaks(bmap, "2025-01-13", "2025-02-10")
    spans = []
    for b in got:
        step = b.get("repeat")
        if step is None:
            spans.append((b["from"], b["to"]))
            continue
        a = b["from"] + (lo - b["from"]) // step * step
        while a < hi:
            spans.append((a, a + b["to"] - b["from"]))
            a += step
    spans.sort()
    assert all(s[1] <= t[0] for s, t in itertools.pairwise(spans))
    edges = np.array(spans, dtype="datetime64[ms]")
    u = bmap.to_busday(edges.ravel()).reshape(-1, 2)
    np.testing.assert_allclose(u[:, 0], u[:, 1], atol=1e-9)


def test_breaks_errors():
    with pytest.raises(ValueError, match="spacing='equal'"):
        bhighcharts.breaks(busdayaxis.BusdayMap(spacing="equal"))
    with pytest.raises(ValueError, match="Pass the range"):
        bhighcharts.breaks(busdayaxis.BusdayMap(holidays=["2025-01-20"]))


# ── tick_positions ───────────────────────────────────────────────────────────


def test_tick_positions():
    # Daily ticks Thu 16 to Tue 21 Jan 2025, skipping the weekend; each at
    # the 09:00 open, since Highcharts drops a tick at 00:00 (in a break).
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    got = bhighcharts.tick_positions(
        bmap, "2025-01-16", "2025-01-21 17:00", freq="D", fmt="%d"
    )
    days = ["2025-01-16", "2025-01-17", "2025-01-20", "2025-01-21"]
    positions = [_ms(d + "T09:00") for d in days]
    assert got["tickPositions"] == positions
    assert got["labels"]["format"] == "".join(
        f"{{#eq value {p}}}{d[-2:]}{{/eq}}"
        for p, d in zip(positions, days, strict=True)
    )
    assert "title" not in got


def test_tick_positions_offset_title():
    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    got = bhighcharts.tick_positions(bmap, "2025-01-16", "2025-01-17 17:00")
    assert got["title"] == {"text": bmap.ticks("2025-01-16", "2025-01-17 17:00").offset}


# ── highcharts-stock accepts the dicts ───────────────────────────────────────


def test_highcharts_stock_options():
    pytest.importorskip("highcharts_stock")
    from highcharts_stock.options import HighchartsStockOptions

    bmap = busdayaxis.BusdayMap(bushours=(9, 17), holidays=["2025-01-20"])
    x_axis = {
        "type": "datetime",
        "breaks": bhighcharts.breaks(bmap, "2025-01-16", "2025-01-22"),
        **bhighcharts.tick_positions(bmap, "2025-01-16", "2025-01-22"),
    }
    options = HighchartsStockOptions.from_dict({"xAxis": x_axis})
    got = options.to_dict()["xAxis"]
    got = got[0] if isinstance(got, list) else got
    assert [
        {k: b[k] for k in ("from", "to", "breakSize", "repeat") if k in b}
        for b in got["breaks"]
    ] == x_axis["breaks"]
    assert got["tickPositions"] == x_axis["tickPositions"]


def test_numbers_are_epoch_milliseconds():
    # Regression: numbers were read as microseconds, so the range fell in
    # 1970 and the holiday Mon 20 Jan 2025 got no break, without an error.
    bmap = busdayaxis.BusdayMap(holidays=["2025-01-20"])
    lo, hi = bhighcharts.to_ms(["2025-01-13", "2025-01-24"])
    got = bhighcharts.breaks(bmap, lo, hi)
    assert got == bhighcharts.breaks(bmap, "2025-01-13", "2025-01-24")
    holiday = bhighcharts.to_ms(["2025-01-20"])[0]
    assert any(b["from"] <= holiday < b["to"] for b in got if "repeat" not in b)
