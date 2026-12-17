"""Helpers shared by the Altair examples: data and comparison rows."""

import altair as alt
import numpy as np
import pandas as pd

import busdayaxis
from busdayaxis import altair as baltair

COLOUR = "#1f77b4"
WIDTH, HEIGHT = 720, 170


def prices(
    dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap, seed: int
) -> np.ndarray:
    """Return a random walk that moves only in business time (flat elsewhere)."""
    rng = np.random.default_rng(seed)
    active = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
    steps = np.where(active, rng.normal(0, 0.002, len(dates)), 0.0)
    return 100 * np.cumprod(1 + steps)


def _tooltip() -> list[alt.Tooltip]:
    return [
        alt.Tooltip("date:T", format="%a %d %b %H:%M"),
        alt.Tooltip("price:Q", format=".2f"),
    ]


def _y() -> alt.Y:
    return alt.Y("price:Q", scale=alt.Scale(zero=False), title=None)


def off_time(
    dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap
) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Return the runs of time *busday_map* leaves out: the flat plateaus."""
    flat = np.diff(busday_map.to_busday(dates)) == 0
    edges = np.diff(np.concatenate([[0], flat.astype(int), [0]]))
    starts = dates[np.nonzero(edges == 1)[0]]
    ends = dates[np.nonzero(edges == -1)[0]]
    return list(zip(starts, ends, strict=True))


def data_gaps(dates: pd.DatetimeIndex) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Return the steps longer than 1.5 typical steps: the missing time."""
    steps = np.diff(dates.asi8)
    long = np.nonzero(steps > 1.5 * np.median(steps))[0]
    return list(zip(dates[long], dates[long + 1], strict=True))


def temporal(
    dates: pd.DatetimeIndex,
    y: np.ndarray,
    title: str,
    shade: list[tuple[pd.Timestamp, pd.Timestamp]],
    *,
    points: bool = False,
) -> alt.LayerChart:
    """Return the price line on Altair's temporal axis, *shade* in grey."""
    df = pd.DataFrame({"date": dates, "price": y})
    line = (
        alt.Chart(df)
        .mark_line(color=COLOUR, strokeWidth=1.3, point=points)
        .encode(x=alt.X("date:T", title=None), y=_y(), tooltip=_tooltip())
    )
    starts, ends = zip(*shade, strict=True) if shade else ((), ())
    rects = (
        alt.Chart(pd.DataFrame({"start": starts, "end": ends}))
        .mark_rect(color="grey", opacity=0.15)
        .encode(x="start:T", x2="end:T")
    )
    chart = alt.layer(rects, line, title=title, width=WIDTH, height=HEIGHT)
    return chart


def busday(
    dates: pd.DatetimeIndex,
    y: np.ndarray,
    title: str,
    busday_map: busdayaxis.BusdayMap,
    name: str,
    *,
    points: bool = False,
) -> alt.Chart:
    """Return the price line on a busday axis, with pan and zoom.

    *name* names the zoom parameter; each chart needs its own, else Altair
    merges the zoom of all charts on the page.
    """
    df = pd.DataFrame({"date": dates, "pos": busday_map.to_busday(dates), "price": y})
    chart = (
        alt.Chart(df, title=title, width=WIDTH, height=HEIGHT)
        .mark_line(color=COLOUR, strokeWidth=1.3, point=points)
        .encode(
            x=baltair.x(busday_map, dates[0], dates[-1], field="pos"),
            y=_y(),
            tooltip=_tooltip(),
        )
        .interactive(name=name, bind_y=False)
    )
    return chart


def page(charts: list[alt.Chart | alt.LayerChart]) -> alt.VConcatChart:
    """Return *charts*, one per row, each with its own x scale."""
    return alt.vconcat(*charts).resolve_scale(x="independent")
