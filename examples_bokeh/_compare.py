"""Helpers shared by the Bokeh examples: data, comparison figures, saving."""

from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.layouts import column
from bokeh.models import BoxAnnotation, ColumnDataSource, HoverTool
from bokeh.plotting import figure
from bokeh.plotting import save as bokeh_save
from bokeh.resources import CDN

import busdayaxis

OUT = Path(__file__).resolve().parents[1] / "docs" / "assets" / "libraries" / "bokeh"
COLOUR = "#1f77b4"
TOOLS = "xpan,xwheel_zoom,reset"


def prices(
    dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap, seed: int
) -> np.ndarray:
    """Return a random walk that moves only in business time (flat elsewhere)."""
    rng = np.random.default_rng(seed)
    active = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
    steps = np.where(active, rng.normal(0, 0.002, len(dates)), 0.0)
    return 100 * np.cumprod(1 + steps)


def date_figure(title: str) -> figure:
    """Return a figure with Bokeh's own date axis."""
    return figure(
        title=title,
        x_axis_type="datetime",
        height=230,
        sizing_mode="stretch_width",
        tools=TOOLS,
    )


def busday_figure(title: str) -> figure:
    """Return a figure with a linear axis, for x values in business time."""
    return figure(title=title, height=230, sizing_mode="stretch_width", tools=TOOLS)


def add_line(
    p: figure,
    x: object,
    dates: pd.DatetimeIndex,
    y: np.ndarray,
    *,
    markers: bool = False,
) -> None:
    """Draw the price line at *x*; the hover shows the real date."""
    source = ColumnDataSource({"x": x, "date": dates, "price": y})
    p.line("x", "price", source=source, color=COLOUR, line_width=1.3)
    if markers:
        p.scatter("x", "price", source=source, color=COLOUR, size=4)
    p.add_tools(
        HoverTool(
            tooltips=[("date", "@date{%a %d %b %H:%M}"), ("price", "@price{0.00}")],
            formatters={"@date": "datetime"},
            mode="vline",
        )
    )


def off_time(
    dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap
) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Return the runs of *dates* that *busday_map* collapses (no business time)."""
    flat = np.append(np.diff(busday_map.to_busday(dates)) == 0, False)
    runs, start = [], None
    for i, is_flat in enumerate(flat):
        if is_flat and start is None:
            start = dates[i]
        if not is_flat and start is not None:
            runs.append((start, dates[i]))
            start = None
    return runs


def shade(p: figure, runs: list[tuple[pd.Timestamp, pd.Timestamp]]) -> None:
    """Shade each ``(start, end)`` run on a Bokeh date axis."""
    for start, end in runs:
        p.add_layout(
            BoxAnnotation(left=start, right=end, fill_color="grey", fill_alpha=0.15)
        )


def shade_off_time(
    p: figure, dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap
) -> None:
    """Shade the time *busday_map* leaves out, on a Bokeh date axis."""
    shade(p, off_time(dates, busday_map))


def halt_data(seed: int) -> tuple[pd.DatetimeIndex, np.ndarray]:
    """Return prices with gaps in the data: nights, a weekend and a halt.

    Every 30 minutes from 09:00 to 13:00, every hour from 13:00 to 17:00,
    Monday 6 to Tuesday 14 January 2025, with no data on Thursday 9 January.
    """
    rng = np.random.default_rng(seed)
    stamps = pd.date_range("2025-01-06", "2025-01-14", freq="30min")
    morning = (stamps.hour >= 9) & (stamps.hour < 13)
    afternoon = (stamps.hour >= 13) & (stamps.hour < 17) & (stamps.minute == 0)
    keep = (stamps.weekday < 5) & (stamps.day != 9) & (morning | afternoon)
    dates = stamps[keep]
    y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))
    return dates, y


def data_gaps(dates: pd.DatetimeIndex) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Return the gaps in *dates*: steps longer than 1.5 typical steps.

    The typical step is the upper quartile of the steps, as in data mode.
    """
    steps = np.diff(dates.asi8)
    typical = np.quantile(steps, 0.75, method="lower")
    return [(dates[i], dates[i + 1]) for i in np.nonzero(steps > 1.5 * typical)[0]]


def save(figures: list, name: str) -> Path:
    """Write *figures*, one per row, to ``docs/assets/libraries/bokeh/<name>.html``.

    BokehJS comes from the CDN.
    """
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.html"
    layout = column(*figures, sizing_mode="stretch_width")
    bokeh_save(layout, filename=path, resources=CDN, title=name)
    return path
