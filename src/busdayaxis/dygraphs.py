# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Busday x axis for dygraphs, as JavaScript strings; imports no dygraphs.

For x values from ``BusdayMap.to_busday(dates)``: ``axis`` gives a ticker that
follows zoom and a legend that shows the real date.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import numpy as np

from busdayaxis._core import (
    HOURLY,
    BusdayMap,
    _from_numbers,
    _title,
    format_ticks,
    parse_freq,
    to_datetime64,
)

if TYPE_CHECKING:
    from numpy.typing import ArrayLike

__all__ = ["axis"]

# Tick frequencies to choose from when the view changes, coarse to fine.
ZOOM_FREQS = ("YS", "QS", "MS", "W", "D", "4h", "2h", "h", "30min", "15min", "5min")

# Walk the levels from coarse to fine; keep the finest one whose ticks in the
# view fit the axis width (pixels / pixelsPerLabel), else the coarsest.
_TICKER = """function(min, max, pixels, opts) {
  var levels = %s;
  var most = Math.max(1, Math.floor(pixels / opts('pixelsPerLabel')));
  var best = null;
  for (var i = 0; i < levels.length; i++) {
    var v = levels[i][0], l = levels[i][1], ticks = [];
    for (var j = 0; j < v.length; j++) {
      if (v[j] >= min && v[j] <= max) ticks.push({v: v[j], label: l[j]});
    }
    if (best !== null && ticks.length > most) break;
    best = ticks;
  }
  return best;
}"""

# The label of the data point at x: by row if dygraphs gives it, else the
# nearest position (binary search; positions are sorted).
_VALUE_FORMATTER = """function(x, opts, series, g, row) {
  var v = %s, l = %s;
  if (row !== undefined && v[row] === x) return l[row];
  var lo = 0, hi = v.length - 1;
  while (hi - lo > 1) {
    var m = (lo + hi) >> 1;
    if (v[m] <= x) lo = m; else hi = m;
  }
  return Math.abs(v[hi] - x) < Math.abs(v[lo] - x) ? l[hi] : l[lo];
}"""


def axis(
    busday_map: BusdayMap,
    dates: ArrayLike,
    *,
    freq: str | None = None,
    fmt: str | None = None,
    value_fmt: str = "%Y-%m-%d %H:%M",
    zoom: bool = True,
    limit: int = 1000,
    title: str | None = None,
) -> dict:
    """Return keyword arguments for ``Dygraph.axis("x", ...)``.

    For a chart whose x values are ``busday_map.to_busday(dates)``:
    ``chart.axis("x", **axis(busday_map, dates))``.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    dates : array_like of datetime-like
        Sorted x values of the data, as dates. The ticks cover their range,
        and the legend shows them.
    freq : str or None, optional
        Tick frequency, as for `BusdayMap.ticks`. If given, the ticks do not
        change on zoom.
    fmt : str or None, optional
        strftime format for every label. If None, concise labels.
    value_fmt : str, optional
        strftime format for the date in the legend.
    zoom : bool, optional
        If True and *freq* is None, the ticker chooses the ticks for the
        visible range: of the ticks precomputed at the frequencies in
        `ZOOM_FREQS`, the finest that fit the axis width. If False, the
        ticks of the full range only.
    limit : int, optional
        Most ticks of one tick frequency over the range. Finer
        frequencies are left out, which limits the size of the page.
    title : str or None, optional
        Axis title. If None, the offset text of the whole range: the year or
        date that the labels leave out. If given, the title, then the offset
        text after a comma.

    Returns
    -------
    dict
        Keyword arguments for ``Dygraph.axis``: a ``ticker`` with the ticks
        of `BusdayMap.ticks`, a ``value_formatter`` that shows the real date
        in the legend and, if the tick labels leave out a part of the date,
        a ``label`` with the offset text.

    Raises
    ------
    TypeError
        If *dates* holds numbers, not dates.
    ValueError
        If *dates* holds no valid date.

    Examples
    --------

    .. code-block:: python

        from dygraphs import Dygraph

        import busdayaxis
        from busdayaxis import dygraphs as bdygraphs

        bmap = busdayaxis.BusdayMap(bushours=(9, 17))
        chart = Dygraph({"x": bmap.to_busday(dates).tolist(), "price": prices})
        chart.axis("x", **bdygraphs.axis(bmap, dates))
    """
    # Refuse numbers (numpy reads them as microseconds); an empty list reads
    # as floats, but it is no number and raises below.
    if np.size(dates):
        _from_numbers(dates, None)
    d = to_datetime64(dates).ravel()
    valid = d[~np.isnat(d)]
    if len(valid) == 0:
        raise ValueError("dates must not be empty")
    lo, hi = valid.min(), valid.max()
    view = busday_map.ticks(lo, hi, freq=freq, fmt=fmt)
    levels = [[view.positions.tolist(), view.labels]]
    if zoom and freq is None:
        levels = []
        counts = busday_map._counts(lo, hi)
        for f in ZOOM_FREQS:
            unit, interval = parse_freq(f)
            # Skip a level with far too many ticks before computing it: a
            # minute level over years would take minutes and gigabytes.
            if counts[unit] / interval > 2 * limit:
                continue
            ticks = busday_map.ticks(lo, hi, freq=f, fmt=fmt)
            if not 0 < len(ticks.labels) <= limit:
                continue
            labels = ticks.labels
            if fmt is None and parse_freq(f)[0] > HOURLY:
                # Minute levels span several days here, not one as in a view
                # the core would label them for: label day starts with the
                # day, not "00:00".
                labels = format_ticks(ticks.dates, level=HOURLY)[0]
            levels.append([ticks.positions.tolist(), labels])
        if not levels:
            levels = [[view.positions.tolist(), view.labels]]

    positions = np.full(len(d), np.nan)
    positions[~np.isnat(d)] = busday_map.to_busday(valid)
    positions = positions.tolist()
    labels = [
        "" if t is None else t.strftime(value_fmt)
        for t in d.astype("datetime64[us]").astype(object)
    ]
    settings: dict = {
        "ticker": _TICKER % json.dumps(levels),
        "value_formatter": _VALUE_FORMATTER
        % (json.dumps(positions), json.dumps(labels)),
    }
    text = _title(title, view.offset)
    if text:
        settings["label"] = text
    return settings
