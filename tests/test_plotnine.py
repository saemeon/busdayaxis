"""Tests for busdayaxis.plotnine: the mizani transform and the plotnine scale."""

import datetime as dt
import warnings

import numpy as np
import pytest

pytest.importorskip("plotnine")
import pandas as pd
import plotnine as p9
from mizani.transforms import gettrans

import busdayaxis
from busdayaxis.plotnine import busday_trans, scale_x_busday

D64 = "datetime64[us]"
HOUR = 1 / 24  # one business hour, in axis units


def _nine_to_five():
    return busdayaxis.BusdayMap(bushours=(9, 17))


# transform and inverse -------------------------------------------------------


def test_transform_steps_in_business_time():
    t = busday_trans(_nine_to_five())
    x = t.transform(
        pd.Series(
            pd.to_datetime(
                [
                    "2025-01-06 09:00",  # Mon open
                    "2025-01-06 13:00",  # +4 business hours
                    "2025-01-10 17:00",  # Fri close
                    "2025-01-13 09:00",  # Mon open: same place as Fri close
                    "2025-01-11 12:00",  # Saturday: also there
                ]
            )
        )
    )
    d = np.diff(x)
    # Mon 13:00 to Fri 17:00: 4 + 4 * 8 business hours.
    np.testing.assert_allclose(d, [4 * HOUR, 36 * HOUR, 0, 0], atol=1e-9)


@pytest.mark.parametrize(
    "x",
    [
        pd.Series(pd.to_datetime(["2025-01-06 10:30", "2025-01-09 16:00"])),
        [dt.datetime(2025, 1, 6, 10, 30), dt.datetime(2025, 1, 9, 16)],
        (pd.Timestamp("2025-01-06 10:30"), pd.Timestamp("2025-01-09 16:00")),
        np.array(["2025-01-06T10:30", "2025-01-09T16:00"], dtype="datetime64[ns]"),
    ],
    ids=["series", "datetimes", "timestamps", "numpy"],
)
def test_round_trip(x):
    t = busday_trans(_nine_to_five())
    back = t.inverse(t.transform(x))
    expected = np.array(["2025-01-06T10:30", "2025-01-09T16:00"], dtype=D64)
    np.testing.assert_array_equal(back, expected)


def test_time_zone_is_read_in_utc_as_in_the_core():
    # New York is UTC-5 in January: 07:00 and 10:00 there are 12:00 and
    # 15:00 UTC, three business hours apart on a 9-17 schedule.
    t = busday_trans(_nine_to_five())
    aware = pd.Series(pd.to_datetime(["2025-01-06 07:00", "2025-01-06 10:00"]))
    aware = aware.dt.tz_localize("America/New_York")
    utc = pd.Series(pd.to_datetime(["2025-01-06 12:00", "2025-01-06 15:00"]))
    with pytest.warns(UserWarning, match="in UTC"):
        got = t.transform(aware)
    np.testing.assert_allclose(got, t.transform(utc))
    np.testing.assert_allclose(np.diff(got), [3 * HOUR])


def test_empty_transform():
    t = busday_trans()
    assert len(t.transform(pd.Series([], dtype="datetime64[ns]"))) == 0


def test_diff_type_to_num_counts_business_hours():
    t = busday_trans(_nine_to_five())
    out = t.diff_type_to_num([dt.timedelta(hours=6), pd.Timedelta(days=1)])
    np.testing.assert_allclose(out, [6 * HOUR, 24 * HOUR])


def test_gettrans_by_name_leaves_out_weekends():
    t = gettrans("busday")
    x = t.transform([dt.datetime(2025, 1, 10, 12), dt.datetime(2025, 1, 13, 12)])
    np.testing.assert_allclose(np.diff(x), [1.0])


# breaks and labels -----------------------------------------------------------


def test_breaks_and_labels_by_hand():
    t = busday_trans(_nine_to_five(), freq="D")
    limits = (np.datetime64("2025-01-06T09:00"), np.datetime64("2025-01-10T17:00"))
    breaks = t.breaks(limits)
    days = ["2025-01-06", "2025-01-07", "2025-01-08", "2025-01-09", "2025-01-10"]
    np.testing.assert_array_equal(breaks, np.array(days, dtype=D64))
    # plotnine labels the inverse of the transformed breaks: session opens.
    labels = t.format(t.inverse(t.transform(breaks)))
    assert labels == ["06", "07", "08", "09", "10"]


def test_breaks_and_labels_match_core_ticks():
    bmap = busdayaxis.BusdayMap(bushours=(9, 17), holidays=["2025-01-08"])
    t = busday_trans(bmap)
    lo, hi = np.datetime64("2025-01-06T09:00"), np.datetime64("2025-01-17T17:00")
    ticks = bmap.ticks(lo, hi)
    breaks = t.breaks((lo, hi))
    np.testing.assert_array_equal(breaks, ticks.dates)
    np.testing.assert_allclose(t.transform(breaks), ticks.positions)
    assert t.format(t.inverse(t.transform(breaks))) == ticks.labels
    # The holiday has no tick.
    assert "08" not in ticks.labels


def test_labels_of_a_subset_of_breaks():
    t = busday_trans(_nine_to_five(), freq="D")
    breaks = t.breaks((np.datetime64("2025-01-06"), np.datetime64("2025-01-10T17")))
    inner = t.inverse(t.transform(breaks[1:3]))
    assert t.format(inner) == ["07", "08"]


def test_labels_of_user_breaks():
    t = busday_trans(_nine_to_five(), fmt="%d.%m.")
    user = np.array(["2025-01-07T12:00", "2025-01-08T12:00"], dtype=D64)
    assert t.format(user) == ["07.01.", "08.01."]


# plotnine --------------------------------------------------------------------


def _hourly():
    t = pd.date_range("2025-01-06 09:00", "2025-01-17 17:00", freq="1h")
    t = t[(t.hour >= 9) & (t.hour <= 17) & (t.dayofweek < 5)]
    return pd.DataFrame(
        {"time": t, "y": np.arange(len(t)), "g": np.where(t.day < 13, "a", "b")}
    )


def _x_views(plot):
    plot.draw()
    return [pp.x for pp in plot.layout.panel_params]


def test_plot_ticks_match_core_ticks():
    bmap = _nine_to_five()
    df = _hourly()
    plot = p9.ggplot(df, p9.aes("time", "y")) + p9.geom_line() + scale_x_busday(bmap)
    (view,) = _x_views(plot)
    ticks = bmap.ticks(*bmap.from_busday(view.range))
    inside = (ticks.positions >= view.range[0]) & (ticks.positions <= view.range[1])
    np.testing.assert_allclose(view.breaks, ticks.positions[inside])
    expected = [s for s, i in zip(ticks.labels, inside, strict=True) if i]
    assert list(view.labels) == expected
    # Ten business days: every second one (counted in business days).
    assert list(view.labels) == ["06", "08", "10", "14", "16", "20"]


def test_zoom_gets_hour_ticks():
    df = _hourly()
    plot = (
        p9.ggplot(df, p9.aes("time", "y"))
        + p9.geom_line()
        + scale_x_busday(_nine_to_five(), expand=(0, 0))
        + p9.coord_cartesian(
            xlim=(pd.Timestamp("2025-01-08 09:00"), pd.Timestamp("2025-01-08 17:00"))
        )
    )
    (view,) = _x_views(plot)
    hours = [f"{h}:00" for h in range(10, 17)]
    # The close (17:00) is where the next day opens: its day label.
    assert list(view.labels) == ["Jan-08", *hours, "Jan-09"]
    np.testing.assert_allclose(np.diff(view.breaks), [HOUR] * 8, atol=1e-9)


def test_free_facets_get_own_ticks():
    df = _hourly()
    plot = (
        p9.ggplot(df, p9.aes("time", "y"))
        + p9.geom_line()
        + scale_x_busday(_nine_to_five())
        + p9.facet_wrap("g", scales="free_x")
    )
    a, b = _x_views(plot)
    # Fri 17:00 is where Mon 13 opens: week a ends on its tick.
    assert list(a.labels) == ["06", "07", "08", "09", "10", "13"]
    assert list(b.labels) == ["13", "14", "15", "16", "17", "20"]


def test_scale_x_datetime_route_warns_and_matches():
    bmap = _nine_to_five()
    df = _hourly()
    base = p9.ggplot(df, p9.aes("time", "y")) + p9.geom_line()
    (ours,) = _x_views(base + scale_x_busday(bmap))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", p9.exceptions.PlotnineWarning)
        (dated,) = _x_views(base + p9.scale_x_datetime(trans=busday_trans(bmap)))
    np.testing.assert_allclose(dated.breaks, ours.breaks)
    assert list(dated.labels) == list(ours.labels)


def test_data_mode_equal_spacing():
    df = _hourly()
    bmap = busdayaxis.BusdayMap(data=df["time"], spacing="equal")
    plot = p9.ggplot(df, p9.aes("time", "y")) + p9.geom_point() + scale_x_busday(bmap)
    plot.draw()
    x = plot.layout.panel_params[0].x
    # Each data point one step apart: the transformed column is evenly spaced.
    pos = bmap.to_busday(df["time"])
    np.testing.assert_allclose(np.diff(pos), np.diff(pos)[0])
    assert next(iter(x.labels)) == "06"


def test_scale_without_map_leaves_out_weekends():
    scale = scale_x_busday()
    x = scale.transform([dt.datetime(2025, 1, 10, 12), dt.datetime(2025, 1, 13, 12)])
    np.testing.assert_allclose(np.diff(x), [1.0])


@pytest.mark.parametrize("name", ["date_breaks", "date_labels"])
def test_date_breaks_and_date_labels_name_freq_and_fmt(name):
    # Regression: the error named scale_x_continuous, which the user did not
    # call, and not the arguments to use.
    from busdayaxis.plotnine import scale_x_busday

    with pytest.raises(TypeError, match=r"takes (freq|fmt)= instead"):
        scale_x_busday(busdayaxis.BusdayMap(), **{name: "1 day"})
