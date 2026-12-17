"""Helpers shared by the plotly examples: data, a comparison figure, saving."""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import busdayaxis

OUT = Path(__file__).resolve().parents[1] / "docs" / "assets" / "libraries" / "plotly"
COLOUR = "#1f77b4"


def prices(dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap, seed: int) -> np.ndarray:
    """Return a random walk that moves only in business time (flat elsewhere)."""
    rng = np.random.default_rng(seed)
    active = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
    steps = np.where(active, rng.normal(0, 0.002, len(dates)), 0.0)
    return 100 * np.cumprod(1 + steps)


def compare(titles: list[str]) -> go.Figure:
    """Return a figure with one row per title; x axes are not shared."""
    fig = make_subplots(rows=len(titles), cols=1, subplot_titles=titles, vertical_spacing=0.18)
    fig.update_layout(height=250 * len(titles), showlegend=False, margin={"t": 40, "b": 30, "l": 50, "r": 20})
    return fig


def line(x: object, y: np.ndarray, mode: str = "lines", marker_size: int = 4, **kwargs: object) -> go.Scatter:
    """Return the price line, in the same colour on every row."""
    return go.Scatter(
        x=x,
        y=y,
        mode=mode,
        line={"color": COLOUR, "width": 1.3},
        marker={"color": COLOUR, "size": marker_size},
        **kwargs,
    )


def shade_off_time(fig: go.Figure, dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap, row: int) -> None:
    """Shade the time *busday_map* leaves out, on a plain date axis."""
    flat = np.diff(busday_map.to_busday(dates)) == 0
    start = None
    for i, is_flat in enumerate(flat):
        if is_flat and start is None:
            start = dates[i]
        if not is_flat and start is not None:
            fig.add_vrect(x0=start, x1=dates[i], fillcolor="grey", opacity=0.15, line_width=0, row=row, col=1)
            start = None
    if start is not None:
        fig.add_vrect(x0=start, x1=dates[-1], fillcolor="grey", opacity=0.15, line_width=0, row=row, col=1)


def save(fig: go.Figure, name: str) -> Path:
    """Write *fig* to ``docs/assets/libraries/plotly/<name>.html`` (plotly.js from the CDN)."""
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.html"
    fig.write_html(path, include_plotlyjs="cdn", full_html=True)
    return path
