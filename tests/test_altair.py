"""Altair adapter: `busdayaxis.altair.axis`, `scale` and `x`."""

import re

import numpy as np
import pandas as pd
import pytest

import busdayaxis
from busdayaxis import altair as baltair

# Mon 6 Jan 2025 09:00 to Fri 10 Jan 17:00, bushours 9-17. One axis unit is
# 24 business hours, so a business day is 8/24 = 1/3. Mon 6 Jan 09:00 has
# np.busday_count("1970-01-01", "2025-01-06") = 14352 business days before
# it: position 14352 / 3 = 4784.
START, END = "2025-01-06 09:00", "2025-01-10 17:00"
MONDAY = 4784.0


def _bmap():
    return busdayaxis.BusdayMap(bushours=(9, 17))


def _svg_texts(chart):
    """Return the text elements of the chart rendered by Vega (vl-convert)."""
    vlc = pytest.importorskip("vl_convert")
    svg = vlc.vegalite_to_svg(chart.to_dict())
    return re.findall(r"<text[^>]*>([^<]*)</text>", svg)


def _tick_chart(bmap, axis, scale):
    alt = pytest.importorskip("altair")
    dates = pd.date_range(START, periods=5, freq="D")
    df = pd.DataFrame({"pos": bmap.to_busday(dates)})
    chart = (
        alt.Chart(df)
        .mark_tick()
        .encode(x=alt.X("pos", type="quantitative", axis=alt.Axis(**axis), scale=scale))
    )
    return chart


# ── plain dicts ──────────────────────────────────────────────────────────────


def test_axis_values_are_tick_positions_and_title_is_the_offset():
    props = baltair.axis(_bmap(), START, END, freq="D")
    want = [MONDAY + k / 3 for k in range(5)]
    np.testing.assert_allclose(props["values"], want, atol=1e-6)
    assert props["title"] == "2025-Jan"


def test_axis_without_offset_has_no_title():
    props = baltair.axis(_bmap(), START, END, freq="D", fmt="%d.%m.")
    assert props["title"] is None


def test_scale_domain_is_the_range_in_positions():
    props = baltair.scale(_bmap(), START, END)
    # Fri 17:00 closes the fifth business day: 4784 + 5/3.
    np.testing.assert_allclose(props["domain"], [MONDAY, MONDAY + 5 / 3], atol=1e-6)
    assert props["zero"] is False
    assert props["nice"] is False


# ── the label expression, evaluated by Vega ──────────────────────────────────


def test_label_expr_gives_each_position_its_label():
    bmap = _bmap()
    chart = _tick_chart(
        bmap, baltair.axis(bmap, START, END, freq="D"), baltair.scale(bmap, START, END)
    )
    assert _svg_texts(chart) == ["06", "07", "08", "09", "10", "2025-Jan"]


def test_label_expr_gives_hours_their_labels():
    bmap = _bmap()
    end = "2025-01-06 17:00"
    chart = _tick_chart(
        bmap, baltair.axis(bmap, START, end, freq="2h"), baltair.scale(bmap, START, end)
    )
    # 10:00 is half a step (1 h) from the day-start tick at 09:00: dropped.
    assert _svg_texts(chart) == [
        "Jan-06",
        "12:00",
        "14:00",
        "16:00",
        "2025-Jan-06",
    ]


def test_label_expr_escapes_quotes():
    bmap = _bmap()
    props = baltair.axis(bmap, START, END, freq="D", fmt="%d'%m\"")
    chart = _tick_chart(bmap, props, baltair.scale(bmap, START, END))
    texts = _svg_texts(chart)
    assert texts[0] in {"06'01\"", "06&#39;01&quot;", "06'01&quot;"}
    assert len(texts) == 5


def test_other_values_get_no_label():
    bmap = _bmap()
    props = baltair.axis(bmap, START, END, freq="D")
    props["values"] = [*props["values"], MONDAY + 1 / 6]
    props["tickCount"] += 1
    chart = _tick_chart(bmap, props, baltair.scale(bmap, START, END))
    assert _svg_texts(chart) == ["06", "07", "08", "09", "10", "2025-Jan"]


def test_ticks_outside_a_zoomed_domain_disappear():
    # Ticks stay fixed: a narrower domain (Tue to Thu) shows fewer of them.
    bmap = _bmap()
    zoom = {"domain": [MONDAY + 0.3, MONDAY + 1.1], "zero": False, "nice": False}
    chart = _tick_chart(bmap, baltair.axis(bmap, START, END, freq="D"), zoom)
    assert _svg_texts(chart) == ["07", "08", "09", "2025-Jan"]


# ── alt.X ────────────────────────────────────────────────────────────────────


def test_x_is_a_quantitative_channel_with_axis_and_scale():
    pytest.importorskip("altair")
    bmap = _bmap()
    spec = baltair.x(bmap, START, END, field="pos", freq="D").to_dict()
    assert spec["field"] == "pos"
    assert spec["type"] == "quantitative"
    want_axis = baltair.axis(bmap, START, END, freq="D")
    # The offset text is the channel title, so that .title() can replace it.
    assert spec["title"] == want_axis.pop("title")
    assert spec["axis"] == want_axis
    assert spec["scale"] == baltair.scale(bmap, START, END)


def test_x_title_comes_before_the_offset():
    pytest.importorskip("altair")
    spec = baltair.x(_bmap(), START, END, field="pos", freq="D", title="Time")
    assert spec.to_dict()["title"] == "Time, 2025-Jan"
    assert "title" not in spec.to_dict()["axis"]


def test_chained_title_replaces_the_offset():
    # Regression: the offset was the axis title, which wins over a chained
    # .title() in Vega-Lite, so the chart kept "2025-Jan".
    pytest.importorskip("altair")
    spec = baltair.x(_bmap(), START, END, field="pos").title("Time").to_dict()
    assert spec["title"] == "Time"
    assert "title" not in spec["axis"]


def test_layered_chart_keeps_every_tick():
    # Regression: a layer with a plain "pos:Q" x (a rule at an event) made
    # Vega thin the 10 fixed values to ceil(width / 40) = 8 or fewer.
    alt = pytest.importorskip("altair")
    bmap = _bmap()
    end = "2025-01-17 17:00"
    dates = pd.bdate_range(START, end)
    df = pd.DataFrame({"pos": bmap.to_busday(dates), "y": range(len(dates))})
    line = (
        alt.Chart(df)
        .mark_line()
        .encode(x=baltair.x(bmap, START, end, field="pos", freq="D"), y="y:Q")
    )
    rule = alt.Chart(df.iloc[[3]]).mark_rule().encode(x="pos:Q")
    texts = _svg_texts(alt.layer(line, rule).properties(width=300))
    days = ["06", "07", "08", "09", "10", "13", "14", "15", "16", "17"]
    assert [t for t in texts if t in days] == days


def test_scale_domain_in_either_order():
    # Regression: scale(bmap, end, start) gave a reversed domain.
    bmap = _bmap()
    assert baltair.scale(bmap, END, START) == baltair.scale(bmap, START, END)
    lo, hi = baltair.scale(bmap, END, START)["domain"]
    assert lo < hi


def test_interactive_chart_keeps_the_axis():
    alt = pytest.importorskip("altair")
    bmap = _bmap()
    dates = pd.date_range(START, periods=5, freq="D")
    df = pd.DataFrame({"date": dates, "pos": bmap.to_busday(dates), "y": range(5)})
    chart = (
        alt.Chart(df)
        .mark_line()
        .encode(x=baltair.x(bmap, START, END, field="pos", freq="D"), y="y:Q")
        .interactive()
    )
    spec = chart.to_dict()
    want = [MONDAY + k / 3 for k in range(5)]
    np.testing.assert_allclose(spec["encoding"]["x"]["axis"]["values"], want, atol=1e-6)
    assert spec["params"][0]["bind"] == "scales"


def test_altair_adapter_does_not_import_altair_at_module_level():
    import ast
    from pathlib import Path

    tree = ast.parse(Path(baltair.__file__).read_text())
    top = {
        a.name.split(".")[0]
        for n in tree.body
        if isinstance(n, ast.Import)
        for a in n.names
    }
    assert "altair" not in top
    assert "matplotlib" not in top
