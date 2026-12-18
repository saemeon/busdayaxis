"""zoom_ticks: the script relabels a zoomed view as BusdayMap.ticks labels it.

node runs the script with a stand-in for the plotly plot: the test sets the
view, fires plotly_relayout and reads what the script passes to
Plotly.relayout. Needs node; skipped without it.
"""

import json
import shutil
import subprocess

import numpy as np
import pytest

import busdayaxis
from busdayaxis import plotly as bplotly

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

HARNESS = """
var views = __VIEWS__, out = [], handler = null, gd = {
  _fullLayout: {xaxis: {type: '__TYPE__', range: views[0]}},
  on: function (name, f) { handler = f; }
};
var document = {getElementById: function () { return gd; }};
var last = null;
var Plotly = {relayout: function (g, change) {
  last = change; return {then: function (ok) { ok(); }};
}};
__SCRIPT__
views.forEach(function (v) {
  gd._fullLayout.xaxis.range = v;
  handler({});
  out.push({vals: last['xaxis.tickvals'], text: last['xaxis.ticktext'],
            title: last['xaxis.title.text']});
});
console.log(JSON.stringify(out));
"""


def _run(script, views, axis_type):
    code = (
        HARNESS.replace("__VIEWS__", json.dumps(views))
        .replace("__TYPE__", axis_type)
        .replace("__SCRIPT__", script.replace("{plot_id}", "plot"))
    )
    result = subprocess.run(
        [NODE], input=code, capture_output=True, text=True, check=True
    )
    return json.loads(result.stdout)


MAPS = {
    "hours": busdayaxis.BusdayMap(bushours=(9, 17)),
    "lunch_and_holiday": busdayaxis.BusdayMap(
        bushours=[(9, 12), (13.5, 17)], holidays=["2025-04-18"]
    ),
    "all_day": busdayaxis.BusdayMap(),
}
VIEWS = [
    ("2025-01-02 09:00", "2025-06-30 17:00"),  # months
    ("2025-03-03 09:00", "2025-03-28 17:00"),  # weeks
    ("2025-04-14 09:00", "2025-04-23 17:00"),  # days, around the holiday
    ("2025-04-16 10:00", "2025-04-17 15:00"),  # hours over a night
    # Views that end in the last hour or at the close: the ticks there are
    # dropped next to the next day start, which is not in these views.
    ("2025-04-15 13:00", "2025-04-16 16:30"),
    ("2025-04-15 09:00", "2025-04-16 17:00"),
]


def _expected(busday_map, views, **kwargs):
    return [busday_map.ticks(a, b, **kwargs) for a, b in views]


@pytest.mark.parametrize("name", MAPS)
def test_numeric_axis_matches_busdaymap_ticks(name):
    busday_map = MAPS[name]
    script = bplotly.zoom_ticks(busday_map, "2025-01-02", "2025-06-30 17:00")
    views = [
        busday_map.to_busday(np.array([a, b], dtype="datetime64[m]")).tolist()
        for a, b in VIEWS
    ]
    got = _run(script, views, "linear")
    for view, g, want in zip(VIEWS, got, _expected(busday_map, VIEWS), strict=True):
        assert g["text"] == want.labels, view
        np.testing.assert_allclose(g["vals"], want.positions, atol=1e-9)
        assert g["title"] == want.offset, view


@pytest.mark.parametrize("name", MAPS)
def test_date_axis_matches_busdaymap_ticks(name):
    busday_map = MAPS[name]
    script = bplotly.zoom_ticks(busday_map, "2025-01-02", "2025-06-30 17:00")
    views = [[f"{a}:00", f"{b}:00"] for a, b in VIEWS]
    got = _run(script, views, "date")
    for view, g, want in zip(VIEWS, got, _expected(busday_map, VIEWS), strict=True):
        assert g["text"] == want.labels, view
        # Day starts are drawn at the session open, as tickvals does.
        want_ms = busday_map.from_busday(want.positions).astype("datetime64[ms]")
        want_vals = [str(d).replace("T", " ") for d in want_ms]
        assert g["vals"] == want_vals, view
        assert g["title"] == want.offset, view


def test_data_mode_matches_busdaymap_ticks():
    stamps = np.arange("2025-01-06T09", "2025-01-17T17", dtype="datetime64[h]")
    hours = (stamps - stamps.astype("datetime64[D]")).astype(int)
    day = stamps.astype("datetime64[D]")
    keep = (hours >= 9) & (hours < 17) & np.is_busday(day)
    keep &= day != np.datetime64("2025-01-09")  # a halt
    busday_map = busdayaxis.BusdayMap(bushours=(9, 17), data=stamps[keep])
    views = [
        ("2025-01-06 09:00", "2025-01-17 16:00"),
        ("2025-01-08 09:00", "2025-01-10 16:00"),  # over the halt
    ]
    script = bplotly.zoom_ticks(busday_map)
    pos = [
        busday_map.to_busday(np.array([a, b], dtype="datetime64[m]")).tolist()
        for a, b in views
    ]
    got = _run(script, pos, "linear")
    for view, g, want in zip(views, got, _expected(busday_map, views), strict=True):
        assert g["text"] == want.labels, view


def test_fmt_and_title():
    busday_map = MAPS["hours"]
    script = bplotly.zoom_ticks(
        busday_map, "2025-01-02", "2025-06-30", fmt="%d.%m.", title="Time"
    )
    views = [["2025-03-03 09:00:00", "2025-03-28 17:00:00"]]
    (got,) = _run(script, views, "date")
    want = busday_map.ticks("2025-03-03 09:00", "2025-03-28 17:00", fmt="%d.%m.")
    assert got["text"] == want.labels
    assert got["title"] == "Time"


def test_a_view_finer_than_the_finest_level_keeps_the_finest():
    # Ten years: the minute levels have more than 5000 ticks and are left out.
    busday_map = MAPS["hours"]
    script = bplotly.zoom_ticks(busday_map, "2016-01-04", "2025-12-31")
    views = [["2025-04-16 10:00:00", "2025-04-16 10:20:00"]]
    (got,) = _run(script, views, "date")
    assert len(got["vals"]) <= 1


def test_minutes_with_a_short_range():
    # Two weeks: the minute levels stay under the 5000-tick limit.
    busday_map = MAPS["lunch_and_holiday"]
    script = bplotly.zoom_ticks(busday_map, "2025-04-14", "2025-04-25 17:00")
    views = [
        ("2025-04-16 10:00", "2025-04-16 11:30"),
        ("2025-04-16 11:00", "2025-04-16 14:00"),  # over lunch
    ]
    got = _run(script, [[f"{a}:00", f"{b}:00"] for a, b in views], "date")
    for view, g, want in zip(views, got, _expected(busday_map, views), strict=True):
        assert g["text"] == want.labels, view
        assert g["title"] == want.offset, view


@pytest.mark.parametrize("name", MAPS)
@pytest.mark.parametrize("axis_type", ["date", "linear"])
def test_random_views_match_busdaymap_ticks(name, axis_type):
    busday_map = MAPS[name]
    lo, hi = np.datetime64("2025-03-03T09:00"), np.datetime64("2025-04-30T17:00")
    script = bplotly.zoom_ticks(busday_map, lo, hi)
    rng = np.random.default_rng(0)
    pos_lo, pos_hi = busday_map.to_busday(np.array([lo, hi]))
    # View lengths from an hour to the whole range, on a log scale.
    width = np.exp(rng.uniform(np.log(1 / 24), np.log(pos_hi - pos_lo), 60))
    start = pos_lo + rng.uniform(0, 1, 60) * (pos_hi - pos_lo - width)
    dates = busday_map.from_busday(np.column_stack([start, start + width]))
    dates = dates.astype("datetime64[m]")
    if axis_type == "date":
        views = [[str(a).replace("T", " "), str(b).replace("T", " ")] for a, b in dates]
    else:
        views = busday_map.to_busday(dates).tolist()
    got = _run(script, views, axis_type)
    kept = {(lv["unit"], lv["interval"]) for lv in _levels(script)}
    compared = 0
    for (a, b), g in zip(dates, got, strict=True):
        if busday_map._freq(a, b, None, 5, None) not in kept:
            continue  # a frequency with more than 5000 ticks: left out
        compared += 1
        want = busday_map.ticks(a, b)
        assert g["text"] == want.labels, (a, b)
        assert g["title"] == want.offset, (a, b)
    assert compared >= 50


def _levels(script):
    start = script.index("var D = ") + len("var D = ")
    data, _ = json.JSONDecoder().raw_decode(script[start:])
    return data["levels"]
