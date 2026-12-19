"""Tests for busdayaxis.seaborn: the busday scale for seaborn.objects."""

import copy
import inspect
import warnings

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

so = pytest.importorskip("seaborn.objects")
from seaborn._core.scales import ContinuousBase  # noqa: E402

from busdayaxis.seaborn import Busday  # noqa: E402

HOUR = 1 / 24  # one business hour, in axis units


@pytest.fixture(autouse=True)
def _close_figures():
    # seaborn 0.13 passes `copy=` to pandas, which pandas 3 deprecates.
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="The copy keyword is deprecated")
        yield
    plt.close("all")


def _frame():
    """Hourly prices, Wed 8 Jan 09:00 to Tue 14 Jan 17:00, trading 09-17."""
    index = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="h")
    keep = (index.dayofweek < 5) & (index.hour >= 9) & (index.hour <= 17)
    times = index[keep]
    return pd.DataFrame(
        {"time": times, "price": np.arange(len(times), dtype=float)}
    ).assign(half=lambda df: df.index % 2)


def _draw(plot):
    fig = plt.figure()
    plot.on(fig).plot()
    fig.canvas.draw()
    return fig


def _pos(ax, *stamps):
    return ax.xaxis.get_transform().transform(mdates.date2num(pd.to_datetime(stamps)))


def test_every_facet_gets_the_busday_scale():
    plot = (
        so.Plot(_frame(), x="time", y="price")
        .facet("half")
        .add(so.Line())
        .scale(x=Busday(bushours=(9, 17)))
    )
    fig = _draw(plot)
    assert len(fig.axes) == 2
    for ax in fig.axes:
        assert ax.xaxis.get_scale() == "busday"
        fri_close, mon_open = _pos(ax, "2025-01-10 17:00", "2025-01-13 09:00")
        assert fri_close == pytest.approx(mon_open)
        nine, ten = _pos(ax, "2025-01-13 09:00", "2025-01-13 10:00")
        assert ten - nine == pytest.approx(HOUR)


def test_lines_keep_the_plotted_dates():
    # seaborn moves x into the scale's space and back; a time inside a
    # session must come back unchanged.
    fig = _draw(
        so.Plot(_frame(), x="time", y="price")
        .add(so.Line())
        .scale(x=Busday(bushours=(9, 17)))
    )
    x = np.asarray(fig.axes[0].lines[0].get_xdata(), dtype=float)
    assert x[1] == pytest.approx(mdates.date2num(pd.Timestamp("2025-01-08 10:00")))


def test_ticks_skip_the_weekend():
    fig = _draw(
        so.Plot(_frame(), x="time", y="price")
        .add(so.Line())
        .scale(x=Busday(bushours=(9, 17)))
    )
    days = {
        mdates.num2date(t).strftime("%a") for t in fig.axes[0].xaxis.get_majorticklocs()
    }
    assert days.isdisjoint({"Sat", "Sun"})


def test_auto_takes_the_gaps_from_the_data():
    # Hourly points with nights and a weekend between: in data mode each gap
    # keeps one typical step, so all points stand one hour apart.
    df = _frame()
    fig = _draw(
        so.Plot(df, x="time", y="price").add(so.Line()).scale(x=Busday(data="auto"))
    )
    pos = _pos(fig.axes[0], *df["time"])
    np.testing.assert_allclose(np.diff(pos), HOUR)


def test_one_scale_object_serves_several_plots():
    scale = Busday(bushours=(9, 17))
    for _ in range(2):
        fig = _draw(
            so.Plot(_frame(), x="time", y="price").add(so.Line()).scale(x=scale)
        )
        assert fig.axes[0].xaxis.get_scale() == "busday"
    assert scale == Busday(bushours=(9, 17))


def test_seaborn_internals_the_scale_relies_on():
    # Busday overrides private seaborn methods; fail loudly if they change.
    assert list(inspect.signature(ContinuousBase._setup).parameters) == [
        "self",
        "data",
        "prop",
        "axis",
    ]
    assert list(inspect.signature(ContinuousBase._get_scale).parameters) == [
        "self",
        "name",
        "forward",
        "inverse",
    ]
    assert "_get_transform" in vars(ContinuousBase)
    assert issubclass(Busday, so.Temporal)


def test_busday_with_busdaycal_can_be_copied():
    cal = np.busdaycalendar(holidays=["2025-01-20"])
    scale = copy.deepcopy(Busday(bushours=(9, 17), busdaycal=cal))
    assert scale.busdaycal is None
    assert scale.weekmask == "1111100"
    assert list(scale.holidays) == [np.datetime64("2025-01-20")]


def test_busday_refuses_positional_arguments():
    # Regression: Busday((9, 17)) put the hours into so.Temporal's `values`
    # and kept bushours=(0, 24), without an error.
    from busdayaxis.seaborn import Busday

    with pytest.raises(TypeError, match="keyword arguments only"):
        Busday((9, 17))
    assert "values" not in repr(Busday(bushours=(9, 17)))
