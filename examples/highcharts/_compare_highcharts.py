"""Helpers shared by the Highcharts examples: data, options, one page of charts."""

import json
from dataclasses import dataclass

import numpy as np
import pandas as pd

import busdayaxis
from busdayaxis import highcharts as bhighcharts

COLOUR = "#1f77b4"
SHADE = "rgba(128,128,128,0.15)"
# Highcharts Stock from jsDelivr (the npm package): code.highcharts.com
# refuses requests without a Referer, as from a page opened from disk.
SCRIPT = "https://cdn.jsdelivr.net/npm/highcharts@13/highstock.js"


def prices(
    dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap, seed: int
) -> np.ndarray:
    """Return a random walk that moves only in business time (flat elsewhere)."""
    rng = np.random.default_rng(seed)
    active = np.diff(busday_map.to_busday(dates), prepend=np.nan) > 0
    steps = np.where(active, rng.normal(0, 0.002, len(dates)), 0.0)
    return 100 * np.cumprod(1 + steps)


def series(dates: pd.DatetimeIndex, y: np.ndarray, **options: object) -> dict:
    """Return a line series of (timestamp, value) pairs."""
    stamps = bhighcharts.to_ms(dates)
    data = [[t, round(float(v), 4)] for t, v in zip(stamps, y, strict=True)]
    return {"type": "line", "name": "price", "color": COLOUR, "data": data, **options}


def bands(starts: list, ends: list) -> list[dict]:
    """Return x-axis plot bands that shade each interval."""
    return [
        {"from": a, "to": b, "color": SHADE}
        for a, b in zip(bhighcharts.to_ms(starts), bhighcharts.to_ms(ends), strict=True)
    ]


def off_time_bands(
    dates: pd.DatetimeIndex, busday_map: busdayaxis.BusdayMap
) -> list[dict]:
    """Return plot bands over the time *busday_map* leaves out."""
    flat = np.r_[np.diff(busday_map.to_busday(dates)) == 0, False]
    edges = np.flatnonzero(np.diff(np.r_[False, flat].astype(int)))
    return bands(list(dates[edges[::2]]), list(dates[edges[1::2]]))


def gap_bands(dates: pd.DatetimeIndex) -> list[dict]:
    """Return plot bands over each step longer than the usual step."""
    steps = np.diff(dates.asi8)
    i = np.flatnonzero(steps > np.median(steps))
    return bands(list(dates[i]), list(dates[i + 1]))


@dataclass
class HTMLPage:
    """A standalone HTML page; the docs embed it like a chart."""

    html: str


def page(charts: list[tuple[str, dict]], height: int = 240) -> HTMLPage:
    """Return titled charts on one page, each from a Highcharts options dict.

    An options dict with ``"stock": True`` becomes a Highcharts Stock chart
    (ordinal x axis); the others are plain charts.
    """
    defaults = {
        "chart": {"zooming": {"type": "x"}, "animation": False},
        "plotOptions": {"series": {"animation": False}},
        "title": {"text": None},
        "legend": {"enabled": False},
        "accessibility": {"enabled": False},
        "yAxis": {"title": {"text": None}},
        "tooltip": {"xDateFormat": "%a %e %b %H:%M"},
    }
    bodies = []
    for i, (title, options) in enumerate(charts):
        options = {**defaults, **options}
        stock = options.pop("stock", False)
        if stock:
            for part in ("navigator", "scrollbar", "rangeSelector"):
                options[part] = {"enabled": False}
        make = "stockChart" if stock else "chart"
        spec = json.dumps(options).replace("</", "<\\/")
        bodies.append(
            f"<h4>{title}</h4>\n<div id='chart{i}' style='height:{height}px'></div>\n"
            f"<script>Highcharts.{make}('chart{i}', {spec});</script>"
        )
    style = (
        "body{font-family:sans-serif;margin:8px 16px}"
        "h4{margin:12px 0 4px;font-weight:normal}"
    )
    html = (
        f"<!DOCTYPE html>\n<html><head><meta charset='utf-8'>"
        f"<script src='{SCRIPT}'></script><style>{style}</style></head>"
        # Highcharts follows the system's dark mode unless told otherwise.
        "<body class='highcharts-light'>\n" + "\n".join(bodies) + "\n</body></html>\n"
    )
    return HTMLPage(html)
