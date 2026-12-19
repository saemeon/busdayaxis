"""Libraries that draw on Matplotlib axes: seaborn, seaborn.objects, pandas,
mplfinance, Prophet.

Each test draws on a busday axis with ``bushours=(9, 17)`` and checks where
the hourly points of Fri 10 and Mon 13 Jan 2025 land on the screen. By hand:
with eight business hours a day, Fri 09:00 .. 17:00 are business hours
0 .. 8 and Mon 09:00 .. 17:00 are 8 .. 16. So Fri 17:00 and Mon 09:00 share
one position, and every other hourly step has the same width.
"""

import logging

import matplotlib as mpl
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import busdayaxis

BUSHOURS = (9, 17)
FRI = pd.date_range("2025-01-10 09:00", periods=9, freq="h")
MON = pd.date_range("2025-01-13 09:00", periods=9, freq="h")
TARGETS = FRI.append(MON)
# Business hours since Fri 09:00, counted by hand.
EXPECTED_HOURS = np.r_[0:9, 8:17].astype(float)


@pytest.fixture(autouse=True)
def _close_figures():
    yield
    plt.close("all")


def _screen_x(transform, x_num, targets=TARGETS):
    """Return the screen x of the drawn points at *targets*."""
    x_num = np.asarray(x_num, dtype=float)
    want = mdates.date2num(targets.to_pydatetime())
    idx = [
        int(np.flatnonzero(np.isclose(x_num, w, rtol=0, atol=1e-9))[0]) for w in want
    ]
    screen = transform.transform(np.c_[x_num[idx], np.zeros(len(idx))])[:, 0]
    return screen


def _line_screen_x(line, targets=TARGETS):
    vertices = line.get_path().vertices
    return _screen_x(line.get_transform(), vertices[:, 0], targets)


def _assert_business_hours(screen_x):
    """Screen x must be affine in the hand-counted business hours."""
    width = (screen_x[1] - screen_x[0]) / (EXPECTED_HOURS[1] - EXPECTED_HOURS[0])
    expected = screen_x[0] + width * EXPECTED_HOURS
    assert width > 0
    np.testing.assert_allclose(screen_x, expected, atol=1e-6)
    # Fri 17:00 and Mon 09:00 are adjacent: the same position.
    assert screen_x[8] == pytest.approx(screen_x[9], abs=1e-6)


def _hourly_business_frame():
    """Hourly data Fri 09:00 .. Mon 17:00, business hours only (no frequency)."""
    frame = pd.DataFrame({"t": TARGETS, "y": np.arange(len(TARGETS), dtype=float)})
    return frame


# ── seaborn ──────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("scale_first", [True, False])
def test_seaborn_lineplot(scale_first):
    sns = pytest.importorskip("seaborn")
    fig, ax = plt.subplots()
    if scale_first:
        ax.set_xscale("busday", bushours=BUSHOURS)
    sns.lineplot(data=_hourly_business_frame(), x="t", y="y", ax=ax)
    if not scale_first:
        ax.set_xscale("busday", bushours=BUSHOURS)
    fig.canvas.draw()
    line = ax.get_lines()[0]
    vertices = line.get_path().vertices
    screen_x = line.get_transform().transform(vertices)[:, 0]
    if scale_first:
        # seaborn computes in axis coordinates and averages the y values of
        # equal x. Fri 17:00 and Mon 09:00 share one position, so they become
        # one point with the mean of their y values (8 and 9).
        assert len(screen_x) == len(TARGETS) - 1
        assert vertices[8, 1] == pytest.approx(8.5)
        screen_x = np.insert(screen_x, 9, screen_x[8])
    _assert_business_hours(screen_x)


def test_seaborn_scatterplot():
    sns = pytest.importorskip("seaborn")
    fig, ax = plt.subplots()
    sns.scatterplot(data=_hourly_business_frame(), x="t", y="y", ax=ax)
    ax.set_xscale("busday", bushours=BUSHOURS)
    fig.canvas.draw()
    points = ax.collections[0]
    offsets = points.get_offsets()
    _assert_business_hours(_screen_x(points.get_offset_transform(), offsets[:, 0]))


# ── seaborn.objects ──────────────────────────────────────────────────────────


def test_seaborn_objects_scale_after_plot():
    so = pytest.importorskip("seaborn.objects")
    fig = mpl.figure.Figure()
    so.Plot(_hourly_business_frame(), x="t", y="y").add(so.Line()).on(fig).plot()
    ax = fig.axes[0]
    ax.set_xscale("busday", bushours=BUSHOURS)
    fig.canvas.draw()
    _assert_business_hours(_line_screen_x(ax.get_lines()[0]))


def test_seaborn_objects_replaces_a_scale_set_before():
    # Guards the advice to set the scale after .plot(): Plot.on(ax) sets
    # its own x scale on the axes and drops a busday scale set before.
    so = pytest.importorskip("seaborn.objects")
    fig = mpl.figure.Figure()
    ax = fig.add_subplot()
    ax.set_xscale("busday", bushours=BUSHOURS)
    so.Plot(_hourly_business_frame(), x="t", y="y").add(so.Line()).on(ax).plot()
    assert ax.get_xscale() != "busday"


# ── pandas .plot ─────────────────────────────────────────────────────────────


def test_pandas_plot_index_without_frequency():
    series = _hourly_business_frame().set_index("t")["y"]
    assert series.index.freq is None
    fig, ax = plt.subplots()
    series.plot(ax=ax)
    ax.set_xscale("busday", bushours=BUSHOURS)
    fig.canvas.draw()
    _assert_business_hours(_line_screen_x(ax.get_lines()[0]))


def test_pandas_plot_regular_frequency_needs_x_compat():
    # A regular index (freq="h", nights and weekend included) makes pandas
    # plot periods; x_compat=True makes it plot dates, which the scale needs.
    index = pd.date_range("2025-01-10 09:00", "2025-01-13 17:00", freq="h")
    series = pd.Series(np.arange(len(index), dtype=float), index=index)
    fig, ax = plt.subplots()
    series.plot(ax=ax, x_compat=True)
    ax.set_xscale("busday", bushours=BUSHOURS)
    fig.canvas.draw()
    _assert_business_hours(_line_screen_x(ax.get_lines()[0]))


# pandas itself reads the `locs` attribute that Matplotlib 3.11 deprecates.
@pytest.mark.filterwarnings("ignore:The locs attribute was deprecated")
def test_pandas_plot_regular_frequency_without_x_compat_plots_periods():
    # Guards the advice to pass x_compat=True: without it, pandas puts
    # period ordinals (hours since 1970) on the axis, not Matplotlib dates.
    index = pd.date_range("2025-01-10 09:00", "2025-01-13 17:00", freq="h")
    series = pd.Series(np.arange(len(index), dtype=float), index=index)
    _, ax = plt.subplots()
    series.plot(ax=ax)
    x_num = ax.get_lines()[0].get_path().vertices[:, 0]
    hours_since_1970 = (index - pd.Timestamp("1970-01-01")) / pd.Timedelta(hours=1)
    np.testing.assert_allclose(x_num, hours_since_1970)


# ── mplfinance ───────────────────────────────────────────────────────────────


def _ohlc_frame():
    close = 100 + np.arange(len(TARGETS), dtype=float)
    frame = pd.DataFrame(
        {
            "Open": close - 0.5,
            "High": close + 1,
            "Low": close - 1,
            "Close": close,
            "Volume": np.full(len(TARGETS), 100.0),
        },
        index=TARGETS,
    )
    return frame


def test_mplfinance_external_axes_show_nontrading():
    mpf = pytest.importorskip("mplfinance")
    fig = mpl.figure.Figure()
    ax = fig.add_subplot()
    # show_nontrading=True plots dates (else row numbers); set the scale after
    # mpf.plot, as for Axes.vlines (see the known limitations).
    mpf.plot(_ohlc_frame(), type="candle", ax=ax, show_nontrading=True)
    ax.set_xscale("busday", bushours=BUSHOURS)
    fig.canvas.draw()
    bodies = next(c for c in ax.collections if type(c).__name__ == "PolyCollection")
    centres = np.array(
        [
            (p.vertices[:, 0].min() + p.vertices[:, 0].max()) / 2
            for p in bodies.get_paths()
        ]
    )
    _assert_business_hours(_screen_x(bodies.get_transform(), centres))
    lo, hi = ax.get_xlim()
    assert lo < mdates.date2num(TARGETS[0]) and mdates.date2num(TARGETS[-1]) < hi


def test_mplfinance_data_mode_leaves_out_gaps_in_the_data():
    mpf = pytest.importorskip("mplfinance")
    # Hourly candles, business hours only, with a halt (Fri 11:00 .. 14:00
    # missing). With data="auto", every gap keeps one typical step, so all
    # 14 candles are evenly spaced: Fri 09, 10, 14, 15, 16, Mon 09 .. 17.
    times = FRI[[0, 1, 5, 6, 7]].append(MON)
    close = 100 + np.arange(len(times), dtype=float)
    frame = pd.DataFrame(
        {"Open": close, "High": close + 1, "Low": close - 1, "Close": close + 0.5},
        index=times,
    )
    fig = mpl.figure.Figure()
    ax = fig.add_subplot()
    # Data mode reads every vertex of the candle bodies; narrow candles keep
    # those close to the candle times.
    mpf.plot(
        frame,
        type="candle",
        ax=ax,
        show_nontrading=True,
        update_width_config={"candle_width": 0.6 / 24},
    )
    ax.set_xscale("busday", data="auto")
    fig.canvas.draw()
    bodies = next(c for c in ax.collections if type(c).__name__ == "PolyCollection")
    centres = np.array(
        [
            (p.vertices[:, 0].min() + p.vertices[:, 0].max()) / 2
            for p in bodies.get_paths()
        ]
    )
    screen_x = bodies.get_transform().transform(np.c_[centres, centres * 0])[:, 0]
    steps = np.diff(screen_x)
    assert len(steps) == 13
    np.testing.assert_allclose(steps, steps[0], atol=1e-6)


# ── Prophet ──────────────────────────────────────────────────────────────────


@pytest.fixture(scope="module")
def prophet_forecast():
    prophet = pytest.importorskip("prophet")
    logging.getLogger("cmdstanpy").setLevel(logging.WARNING)
    index = pd.date_range("2025-01-06 09:00", "2025-01-17 17:00", freq="h")
    index = index[(index.hour >= 9) & (index.hour <= 17) & (index.dayofweek < 5)]
    rng = np.random.default_rng(0)
    history = pd.DataFrame(
        {
            "ds": index,
            "y": np.sin(np.arange(len(index)) / 3) + rng.normal(0, 0.1, len(index)),
        }
    )
    model = prophet.Prophet(
        daily_seasonality=True, weekly_seasonality=False, yearly_seasonality=False
    ).fit(history)
    forecast = model.predict(history[["ds"]])
    return model, forecast


def test_prophet_plot(prophet_forecast):
    model, forecast = prophet_forecast
    fig = model.plot(forecast)
    ax = fig.axes[0]
    ax.set_xscale("busday", bushours=BUSHOURS)
    fig.canvas.draw()
    line = next(ln for ln in ax.get_lines() if ln.get_label() == "Forecast")
    _assert_business_hours(_line_screen_x(line))


def test_prophet_plot_plotly_with_rangebreaks(prophet_forecast):
    pytest.importorskip("plotly")
    from prophet.plot import plot_plotly

    from busdayaxis import plotly as bplotly

    model, forecast = prophet_forecast
    fig = plot_plotly(model, forecast)
    bmap = busdayaxis.BusdayMap(bushours=BUSHOURS)
    fig.update_xaxes(rangebreaks=bplotly.rangebreaks(bmap, TARGETS[0], TARGETS[-1]))
    assert fig.layout.xaxis.type == "date"
    # Fri 09:00 .. Mon 17:00: one break, Fri 17:00 .. Mon 09:00.
    assert [list(b.bounds) for b in fig.layout.xaxis.rangebreaks] == [
        ["2025-01-10 17:00:00.001000", "2025-01-13 09:00:00.000000"]
    ]
