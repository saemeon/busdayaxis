"""Helpers shared by the Altair examples: data, comparison rows, saving."""

from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd

import busdayaxis
from busdayaxis import altair as baltair

OUT = Path(__file__).resolve().parents[1] / "docs" / "assets" / "libraries" / "altair"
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


def temporal(
    dates: pd.DatetimeIndex,
    y: np.ndarray,
    title: str,
    busday_map: busdayaxis.BusdayMap | None = None,
    *,
    points: bool = False,
) -> alt.LayerChart:
    """Return the price line on Altair's temporal axis.

    With *busday_map*, shade the time it leaves out (the flat plateaus).
    """
    df = pd.DataFrame({"date": dates, "price": y})
    line = (
        alt.Chart(df)
        .mark_line(color=COLOUR, strokeWidth=1.3, point=points)
        .encode(x=alt.X("date:T", title=None), y=_y(), tooltip=_tooltip())
    )
    layers = [line]
    if busday_map is not None:
        flat = np.diff(busday_map.to_busday(dates)) == 0
        # Runs of flat steps: from the first flat step to the next active one.
        edges = np.diff(np.concatenate([[0], flat.astype(int), [0]]))
        starts = dates[np.nonzero(edges == 1)[0]]
        ends = dates[np.nonzero(edges == -1)[0]]
        shade = (
            alt.Chart(pd.DataFrame({"start": starts, "end": ends}))
            .mark_rect(color="grey", opacity=0.15)
            .encode(x="start:T", x2="end:T")
        )
        layers.insert(0, shade)
    chart = alt.layer(*layers, title=title, width=WIDTH, height=HEIGHT)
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
            x=baltair.x(busday_map, "pos", dates[0], dates[-1]),
            y=_y(),
            tooltip=_tooltip(),
        )
        .interactive(name=name, bind_y=False)
    )
    return chart


def save(charts: list[alt.Chart | alt.LayerChart], name: str) -> Path:
    """Write *charts*, one per row, to ``docs/assets/libraries/altair/<name>.html``.

    Vega is loaded from the CDN, to keep the file small.
    """
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.html"
    page = alt.vconcat(*charts).resolve_scale(x="independent")
    page.save(path)
    return path
