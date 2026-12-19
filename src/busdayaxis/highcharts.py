# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Highcharts ``xAxis.breaks`` and ticks for a datetime axis, as plain dicts.

Fits any route that takes a Highcharts options dict (highcharts-core,
highcharts-stock, NiceGUI, a page). Imports no Highcharts.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from busdayaxis._core import (
    RANGE_ERROR,
    BusdayMap,
    _cut_out,
    _range,
    _title,
    _view,
    to_datetime64,
)

if TYPE_CHECKING:
    from numpy.typing import ArrayLike

__all__ = ["breaks", "tick_positions", "to_ms"]

_DAY_MS = 86_400_000
_WEEK_MS = 7 * _DAY_MS
# A Monday (1970-01-05), the anchor of the weekly pattern.
_MONDAY_MS = 4 * _DAY_MS


def to_ms(dates: ArrayLike) -> list[int | None]:
    """Return *dates* as Highcharts timestamps (milliseconds since 1970, UTC).

    Naive dates are wall-clock time. Highcharts shows them in UTC, its
    default ``time.timezone``. A missing date (NaT) is None, which JSON
    writes as ``null``.

    Parameters
    ----------
    dates : datetime-like or array_like of datetime-like
        Dates to convert.

    Returns
    -------
    list of int or None
        Milliseconds since 1970-01-01, one per date; None for NaT.
    """
    d = to_datetime64(dates).ravel().astype("datetime64[ms]")
    ms = d.astype(np.int64).tolist()
    result = [None if nat else m for m, nat in zip(ms, np.isnat(d), strict=True)]
    return result


def _weekly_cuts(busday_map: BusdayMap) -> list[tuple[int, int]]:
    """Return the time the schedule cuts out of one week, in milliseconds.

    Disjoint ``(from, to)`` intervals that start in the week of the anchor
    Monday; the interval across the week end (Friday close to Monday open)
    is one interval.
    """
    weekmask = busday_map.weekmask
    bushours = busday_map.bushours
    sessions = [
        (
            _MONDAY_MS + day * _DAY_MS + round(s * 3_600_000),
            _MONDAY_MS + day * _DAY_MS + round(e * 3_600_000),
        )
        for day in range(7)
        if weekmask[day]
        for s, e in bushours[day]
    ]
    cuts = []
    edge = _MONDAY_MS
    for s, e in sessions:
        if s > edge:
            cuts.append((edge, s))
        edge = max(edge, e)
    if edge < _MONDAY_MS + _WEEK_MS:
        cuts.append((edge, _MONDAY_MS + _WEEK_MS))
    if (
        len(cuts) > 1
        and cuts[0][0] == _MONDAY_MS
        and cuts[-1][1] == (_MONDAY_MS + _WEEK_MS)
    ):
        # The cut at the week start continues the cut at the week end.
        first = cuts.pop(0)
        cuts[-1] = (cuts[-1][0], first[1] + _WEEK_MS)
    return cuts


def _pattern(busday_map: BusdayMap) -> list[dict]:
    """Return repeating breaks: daily if every day looks the same, else weekly."""
    cuts = _weekly_cuts(busday_map)
    if cuts == [(_MONDAY_MS, _MONDAY_MS + _WEEK_MS)]:
        raise ValueError("The schedule has no business time in a week.")
    shapes = {((a - _MONDAY_MS) % _DAY_MS, b - a) for a, b in cuts}
    if len(cuts) == 7 * len(shapes) and all(length < _DAY_MS for _, length in shapes):
        daily = sorted(cuts)[: len(shapes)]
        return [
            {"from": a, "to": b, "breakSize": 0, "repeat": _DAY_MS} for a, b in daily
        ]
    return [{"from": a, "to": b, "breakSize": 0, "repeat": _WEEK_MS} for a, b in cuts]


def _occurrences(pattern: list[dict], lo: int, hi: int) -> list[tuple[int, int]]:
    """Return each repetition of *pattern* that overlaps ``[lo, hi]``, sorted."""
    out = []
    for brk in pattern:
        step = brk["repeat"]
        a = brk["from"] + (lo - brk["from"]) // step * step - step
        while a <= hi:
            out.append((a, a + brk["to"] - brk["from"]))
            a += step
    return sorted(out)


def _subtract(
    cuts: list[tuple[int, int]], minus: list[tuple[int, int]]
) -> list[tuple[int, int]]:
    """Return the parts of the sorted, disjoint *cuts* outside *minus*."""
    out = []
    for a, b in cuts:
        for c, d in minus:
            if d <= a or c >= b:
                continue
            if c > a:
                out.append((a, c))
            a = max(a, d)
            if a >= b:
                break
        if a < b:
            out.append((a, b))
    return out


def _has_extras(busday_map: BusdayMap) -> bool:
    """Return True if the map cuts out time the weekly pattern does not."""
    if busday_map.data is not None:
        return True
    return len(busday_map.holidays) > 0


def breaks(
    busday_map: BusdayMap,
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
) -> list[dict]:
    """Return Highcharts ``xAxis.breaks`` that cut out the time *busday_map* collapses.

    For a datetime x axis with x values from `to_ms`:
    ``{"xAxis": {"type": "datetime", "breaks": breaks(...)}}``. The weekly
    schedule (off-days and off-hours) gives breaks with ``repeat``: daily
    if every day is the same, else weekly. These cover any range. Holidays
    and data gaps give one break each.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like, array of datetimes or None, optional
        Range to cover with the holiday and data-gap breaks, in either order.
        Needed if the map has holidays; not needed for a weekly schedule
        alone. If *start* is an array of dates and *end* is None, the first
        and last date. If both are None, the first and last data point in
        data mode. Numbers are epoch milliseconds, as from `to_ms`.

    Returns
    -------
    list of dict
        Breaks ``{"from": ms, "to": ms, "breakSize": 0}``, with ``repeat``
        for the weekly schedule. No two breaks overlap; adjacent breaks
        touch.

    Raises
    ------
    ValueError
        If *busday_map* uses ``spacing="equal"``, which breaks cannot give,
        if a range is needed and not given, or if the schedule has no
        business time.

    Examples
    --------

    .. code-block:: python

        import busdayaxis
        from busdayaxis import highcharts as bhighcharts

        bmap = busdayaxis.BusdayMap(bushours=(9, 17), holidays=["2025-01-01"])
        options = {
            "xAxis": {
                "type": "datetime",
                "breaks": bhighcharts.breaks(bmap, start, end),
            },
            "series": [{"data": list(zip(bhighcharts.to_ms(dates), values))}],
        }
    """
    if busday_map.spacing == "equal":
        raise ValueError(
            "breaks keep time proportional and cannot give spacing='equal'; "
            "plot busday_map.to_busday(dates) on a linear axis instead."
        )
    pattern = _pattern(busday_map)
    if not _has_extras(busday_map):
        return pattern
    view = _view(busday_map, start, end, "ms")
    if view is None:
        raise ValueError("Holidays need explicit breaks. " + RANGE_ERROR)
    cuts = _cut_out(busday_map, *view)
    ms = cuts.astype("datetime64[ms]").astype(np.int64)
    ms_cuts = [(int(a), int(b)) for a, b in ms]
    if not ms_cuts:
        return pattern
    lo, hi = ms_cuts[0][0], ms_cuts[-1][1]
    extras = _subtract(ms_cuts, _occurrences(pattern, lo, hi))
    return pattern + [{"from": a, "to": b, "breakSize": 0} for a, b in extras]


def tick_positions(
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
    """Return Highcharts ``xAxis`` settings for the ticks of `BusdayMap.ticks`.

    For ``{"xAxis": {**tick_positions(...), "breaks": ...}}``. A tick at a
    day start lies in a break, where Highcharts drops it, so it is drawn at
    the session open. The ticks are fixed: they do not follow zoom.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like, array of datetimes or None, optional
        Range to label, in either order. If *start* is an array of dates and
        *end* is None, the first and last date. If both are None, the first
        and last data point in data mode. Numbers are epoch milliseconds, as
        from `to_ms`.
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
        ``tickPositions`` in milliseconds, the labels in ``labels.format``
        as a lookup by tick position and, if there is an offset text, the
        axis ``title``.

    Raises
    ------
    ValueError
        If no range is given, or as for `BusdayMap.ticks`.
    """
    lo, hi = _range(busday_map, start, end, "ms")
    ticks = busday_map.ticks(
        lo, hi, freq=freq, fmt=fmt, minticks=minticks, maxticks=maxticks
    )
    dates = busday_map.from_busday(ticks.positions).astype("datetime64[ms]")
    positions = dates.astype(np.int64).tolist()
    settings: dict = {
        "tickPositions": positions,
        "labels": {"format": _lookup(positions, ticks.labels)},
    }
    text = _title(title, ticks.offset)
    if text:
        settings["title"] = {"text": text}
    return settings


def _lookup(positions: list[int], labels: list[str]) -> str:
    """Return a Highcharts format string that picks the label of each tick.

    Highcharts format strings have block helpers such as ``{#eq}`` (checked
    with Highcharts 13.1); a chain of them maps a tick to its label.
    """
    parts = []
    for pos, label in zip(positions, labels, strict=True):
        text = label.replace("{", "&#123;").replace("}", "&#125;").replace("\n", "<br>")
        parts.append(f"{{#eq value {pos}}}{text}{{/eq}}")
    return "".join(parts)
