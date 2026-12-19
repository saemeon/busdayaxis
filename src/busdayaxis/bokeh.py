# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Busday ticks for Bokeh, HoloViews and hvPlot axes of business-time positions.

``fixed_ticker`` and ``xticks`` give fixed ticks as plain values. ``zoom_ticker``
gives ticks that follow pan and zoom; it imports Bokeh.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from busdayaxis._core import (
    _MAXTICKS,
    _PER_DAY,
    BusdayMap,
    _range,
    _title,
    _zoom_levels,
)

if TYPE_CHECKING:
    from numpy.typing import ArrayLike

__all__ = ["fixed_ticker", "xticks", "zoom_ticker"]


# Shared by the ticker and the formatter: first index i with p[i] >= x.
_FIRST_JS = """
function first(p, x) {
  let a = 0, b = p.length;
  while (a < b) { const m = (a + b) >> 1; if (p[m] < x) a = m + 1; else b = m; }
  return a;
}
const eps = 1e-9;
"""

# Choose a level as BusdayMap.ticks chooses a frequency: the coarsest unit
# with at least minticks units in view, then its smallest interval with at
# most maxticks ticks in view. Levels are sorted by unit, then interval.
# Years, months and days are counted in ticks, so the choice can differ
# from BusdayMap.ticks near the threshold.
_TICKER_JS = (
    _FIRST_JS
    + """
const lo = Math.min(cb_data.start, cb_data.end);
const hi = Math.max(cb_data.start, cb_data.end);
const span = (i) => [first(positions[i], lo - eps), first(positions[i], hi + eps)];
let chosen = positions.length - 1;
for (let u = 0; u < 6; u++) {
  const idx = [];
  for (let i = 0; i < units.length; i++) if (units[i] == u) idx.push(i);
  if (idx.length == 0) continue;
  const [a0, b0] = span(idx[0]);
  // The span in units: exact for hours and finer (one position is a day).
  const num = perday[u] ? (hi - lo) * perday[u] : (b0 - a0 - 1) * intervals[idx[0]];
  if (num < minticks) continue;
  chosen = idx[idx.length - 1];
  for (const i of idx) {
    const [a, b] = span(i);
    if (b - a <= maxticks[u]) { chosen = i; break; }
  }
  break;
}
if (chosen < 0) return [];
const [a, b] = span(chosen);
return positions[chosen].slice(a, b);
"""
)

# Find the level the ticks come from (the first level, in the ticker's
# order, that holds them as a run), once per call; then look up the label.
_FORMATTER_JS = (
    _FIRST_JS
    + """
if (this.level === undefined) {
  this.level = -1;
  for (let i = 0; i < positions.length && this.level < 0; i++) {
    const p = positions[i];
    const a = first(p, ticks[0] - eps);
    let ok = a + ticks.length <= p.length;
    for (let k = 0; ok && k < ticks.length; k++) {
      ok = Math.abs(p[a + k] - ticks[k]) <= eps;
    }
    if (ok) { this.level = i; this.start = a; }
  }
}
return this.level < 0 ? "" : labels[this.level][this.start + index];
"""
)


def fixed_ticker(
    busday_map: BusdayMap,
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
    *,
    freq: str | None = None,
    fmt: str | None = None,
    minticks: int = 5,
    maxticks: int | None = None,
    title: str | None = None,
) -> dict:
    """Return Bokeh axis settings for the ticks of `BusdayMap.ticks`.

    For x values from ``busday_map.to_busday(dates)`` on a linear axis:
    ``p.xaxis.update(**fixed_ticker(...))``. The ticks are fixed: they do
    not change on pan or zoom (see `zoom_ticker`). The labels are the
    concise labels that busdayaxis gives Matplotlib. The offset text (the
    year or date that the labels leave out) is the axis label. Imports no
    Bokeh: Bokeh makes a ``FixedTicker`` from the list of positions.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like, array of datetimes or None, optional
        Range to label, in either order. If *start* is an array of dates and
        *end* is None, the first and last date. If both are None, the first
        and last data point in data mode.
    freq, fmt : str or None, optional
        Tick frequency and label format, as for `BusdayMap.ticks`.
    minticks, maxticks : int or None, optional
        Fewest and most ticks for the automatic frequency, as for
        `BusdayMap.ticks`.
    title : str or None, optional
        Axis title. If None, the offset text: the year or date that the
        labels leave out. If given, the title, then the offset text after a
        comma.

    Returns
    -------
    dict
        Keyword arguments for ``p.xaxis.update``: ``ticker``,
        ``major_label_overrides`` and ``axis_label``.

    Raises
    ------
    ValueError
        If no range is given, or as for `BusdayMap.ticks`.
    TypeError
        If *start* or *end* holds numbers, not dates.

    Examples
    --------

    .. code-block:: python

        import busdayaxis
        from busdayaxis import bokeh as bbokeh

        bmap = busdayaxis.BusdayMap(bushours=(9, 17))
        p.line(bmap.to_busday(dates), prices)
        p.xaxis.update(**bbokeh.fixed_ticker(bmap, dates))
    """
    lo, hi = _range(busday_map, start, end)
    ticks = busday_map.ticks(
        lo, hi, freq=freq, fmt=fmt, minticks=minticks, maxticks=maxticks
    )
    positions = ticks.positions.tolist()
    settings = {
        "ticker": positions,
        "major_label_overrides": dict(zip(positions, ticks.labels, strict=True)),
        "axis_label": _title(title, ticks.offset),
    }
    return settings


def xticks(
    busday_map: BusdayMap,
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
    *,
    freq: str | None = None,
    fmt: str | None = None,
    minticks: int = 5,
    maxticks: int | None = None,
) -> list[tuple[float, str]]:
    """Return ``(position, label)`` pairs for the HoloViews ``xticks`` option.

    For x values from ``busday_map.to_busday(dates)`` in HoloViews or hvPlot:
    ``.opts(xticks=xticks(...))``. The result has no offset text; for
    ``xlabel``, take it from ``busday_map.ticks(start, end).offset``.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like, array of datetimes or None, optional
        Range to label, in either order. If *start* is an array of dates and
        *end* is None, the first and last date. If both are None, the first
        and last data point in data mode.
    freq, fmt : str or None, optional
        Tick frequency and label format, as for `BusdayMap.ticks`.
    minticks, maxticks : int or None, optional
        Fewest and most ticks for the automatic frequency, as for
        `BusdayMap.ticks`.

    Returns
    -------
    list of tuple of (float, str)
        Tick position and label of each tick.

    Raises
    ------
    ValueError
        If no range is given, or as for `BusdayMap.ticks`.
    TypeError
        If *start* or *end* holds numbers, not dates.
    """
    lo, hi = _range(busday_map, start, end)
    ticks = busday_map.ticks(
        lo, hi, freq=freq, fmt=fmt, minticks=minticks, maxticks=maxticks
    )
    pairs = list(zip(ticks.positions.tolist(), ticks.labels, strict=True))
    return pairs


def _levels(
    busday_map: BusdayMap, lo: np.datetime64, hi: np.datetime64, limit: int
) -> list[tuple[int, int, list[float], list[str]]]:
    """Return ``(unit, interval, positions, labels)`` for each tick frequency.

    Every frequency `BusdayMap.ticks` can choose, over the whole range,
    sorted by unit (years first), then interval. A frequency with no ticks,
    or with an estimated count above *limit*, is left out.
    """
    levels = [
        (unit, interval, ticks.positions.tolist(), list(ticks.labels))
        for unit, interval, ticks in _zoom_levels(busday_map, lo, hi, limit)
        if len(ticks.dates)
    ]
    return levels


def zoom_ticker(
    busday_map: BusdayMap,
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
    *,
    minticks: int = 5,
    limit: int = 2000,
    title: str | None = None,
) -> dict:
    """Return Bokeh axis settings with ticks that follow pan and zoom.

    For x values from ``busday_map.to_busday(dates)`` on a linear axis:
    ``p.xaxis.update(**zoom_ticker(...))``. Python computes the ticks and
    labels of `BusdayMap.ticks` for each tick frequency over the range
    (every business day, every 2 hours, ...). In the browser, a
    ``CustomJSTicker`` picks the frequency for the visible range, as
    `BusdayMap.ticks` does, and a ``CustomJSTickFormatter`` looks up the
    labels. The axis label is the offset text of the whole range.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like, array of datetimes or None, optional
        Range that the ticks cover, in either order. Outside it, the axis has
        no ticks. If *start* is an array of dates and *end* is None, the first
        and last date. If both are None, the first and last data point in
        data mode.
    minticks : int, optional
        Fewest ticks for a tick frequency, as for `BusdayMap.ticks`.
    limit : int, optional
        Most ticks of one tick frequency over the range, as estimated from
        the business time. Finer frequencies are left out, which limits the
        size of the page. Zoomed in further, the ticks stay at the finest
        frequency kept.
    title : str or None, optional
        Axis title. If None, the offset text of the whole range: the year or
        date that the labels leave out. If given, the title, then the offset
        text after a comma.

    Returns
    -------
    dict
        Keyword arguments for ``p.xaxis.update``: ``ticker``, ``formatter``
        and ``axis_label``.

    Raises
    ------
    ValueError
        If no range is given.
    TypeError
        If *start* or *end* holds numbers, not dates.

    Notes
    -----
    Imports Bokeh. The labels of a view are those of the whole range: where
    a tick opens the view, its label can differ from `BusdayMap.ticks` for
    the view alone. For HoloViews and hvPlot, use the result in a hook:

    .. code-block:: python

        def busday_axis(plot, element):
            plot.state.xaxis.update(**zoom_ticker(bmap, dates))
    """
    from bokeh.models import CustomJSTicker, CustomJSTickFormatter

    lo, hi = _range(busday_map, start, end)
    levels = _levels(busday_map, lo, hi, limit)
    units, intervals, positions, labels = (
        [list(col) for col in zip(*levels, strict=True)] if levels else [[]] * 4
    )
    ticker = CustomJSTicker(
        args={
            "positions": positions,
            "units": units,
            "intervals": intervals,
            "minticks": minticks,
            "maxticks": [_MAXTICKS[u] for u in range(7)],
            "perday": [0, 0, 0, *(_PER_DAY[u] for u in (3, 4, 5, 6))],
        },
        major_code=_TICKER_JS,
    )
    formatter = CustomJSTickFormatter(
        args={"positions": positions, "labels": labels}, code=_FORMATTER_JS
    )
    settings = {
        "ticker": ticker,
        "formatter": formatter,
        "axis_label": _title(title, busday_map.ticks(lo, hi).offset),
    }
    return settings
