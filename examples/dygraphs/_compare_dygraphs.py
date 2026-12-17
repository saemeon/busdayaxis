"""Helpers shared by the dygraphs examples: data, charts, one page of several charts."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from dygraphs import Dygraph

import busdayaxis

COLOUR = "#1f77b4"


def prices(
    dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap, seed: int
) -> np.ndarray:
    """Return a random walk that moves only in business time (flat elsewhere)."""
    rng = np.random.default_rng(seed)
    active = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
    steps = np.where(active, rng.normal(0, 0.002, len(dates)), 0.0)
    return 100 * np.cumprod(1 + steps)


def date_chart(dates: pd.DatetimeIndex, y: np.ndarray, **options: object) -> Dygraph:
    """Return y on dygraphs' own date axis, with the dates shown in UTC."""
    # A naive index and labelsUTC: a UTC index makes the dygraphs package
    # add a ticker that calls a function dygraph.js 2.2.1 does not have.
    frame = pd.DataFrame({"price": y}, index=dates)
    return Dygraph(frame).options(colors=[COLOUR], labels_utc=True, **options)


def shade_off_time(
    chart: Dygraph, dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap
) -> None:
    """Shade the time *busday_map* leaves out, on dygraphs' date axis."""
    flat = np.diff(busday_map.to_busday(dates)) == 0
    start = None
    for i, is_flat in enumerate(flat):
        if is_flat and start is None:
            start = dates[i]
        if not is_flat and start is not None:
            chart.shading(start, dates[i], color="rgba(128,128,128,0.15)")
            start = None
    if start is not None:
        chart.shading(start, dates[-1], color="rgba(128,128,128,0.15)")


def shade_gaps(chart: Dygraph, dates: pd.DatetimeIndex) -> None:
    """Shade each step between data points that is longer than the usual step."""
    steps = np.diff(dates.asi8)
    usual = np.median(steps)
    for i in np.nonzero(steps > usual)[0]:
        chart.shading(dates[i], dates[i + 1], color="rgba(128,128,128,0.15)")


@dataclass
class HTMLPage:
    """A standalone HTML page; the docs embed it like a chart."""

    html: str


def page(charts: list[tuple[str, Dygraph]], height: int = 230) -> HTMLPage:
    """Return titled *charts* on one page.

    ``Dygraph.to_html`` writes one chart per page, in a div with the id
    "chart". Take the largest head (dygraphs from the CDN, and moment.js for a
    date axis) and give each chart's div its own id.
    """
    heads, bodies = [], []
    for i, (title, chart) in enumerate(charts):
        head, body = chart.to_html(height=height).split("</head><body>")
        heads.append(head)
        body = body.replace('id="chart"', f'id="chart{i}"').replace(
            "getElementById('chart')", f"getElementById('chart{i}')"
        )
        bodies.append(f"<h4>{title}</h4>\n" + body.replace("</body></html>", ""))
    style = (
        "<style>body{font-family:sans-serif;margin:8px 16px}"
        "h4{margin:12px 0 4px;font-weight:normal}</style>"
    )
    html = f"{max(heads, key=len)}\n{style}</head><body>\n" + "\n".join(bodies)
    return HTMLPage(html + "\n</body></html>\n")
