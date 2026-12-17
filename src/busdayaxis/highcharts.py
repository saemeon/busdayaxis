# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Highcharts adapter: ``xAxis.breaks`` from a `busdayaxis.BusdayMap`.

Highcharts cuts time out of a datetime axis with ``xAxis.breaks``; a
``repeat`` covers nights and weekends. `breaks` gives that pattern, plus one
break per holiday and data gap, which ``repeat`` cannot express. Needs no
Highcharts import: the results are plain dicts for any route that takes a
Highcharts options dict (highcharts-core, highcharts-stock, NiceGUI, a page).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from busdayaxis._core import BusdayMap, to_datetime64
from busdayaxis.plotly import _cut_out, _view

if TYPE_CHECKING:
    from numpy.typing import ArrayLike

__all__ = ["breaks", "tick_positions", "to_ms"]

_DAY_MS = 86_400_000
_WEEK_MS = 7 * _DAY_MS
# A Monday (1970-01-05), the anchor of the weekly pattern.
_MONDAY_MS = 4 * _DAY_MS


def to_ms(dates: ArrayLike) -> list[int]:
    """Return *dates* as Highcharts timestamps (milliseconds since 1970, UTC).

    Naive dates are wall-clock time; Highcharts shows them as UTC, its
    default ``time.timezone``.

    Parameters
    ----------
    dates : datetime-like or array-like of datetime-like
        The dates.
    """
    ms = to_datetime64(dates).ravel().astype("datetime64[ms]").astype(np.int64)
    return ms.tolist()


def _weekly_cuts(busday_map: BusdayMap) -> list[tuple[int, int]]:
    """Return the time the schedule cuts out of one week, in milliseconds.

    Disjoint ``(from, to)`` intervals that start in the week of the anchor
    Monday; the interval across the week end (Friday close to Monday open)
    is one interval.
    """
    weekmask = busday_map._weekmask()
    sessions = [
        (
            _MONDAY_MS + day * _DAY_MS + round(s * 3_600_000),
            _MONDAY_MS + day * _DAY_MS + round(e * 3_600_000),
        )
        for day in range(7)
        if weekmask[day]
        for s, e in busday_map._bushours[day]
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
    if busday_map.knots is not None:
        return True
    cal = busday_map._busday_kwargs.get("busdaycal")
    holidays = (
        busday_map._busday_kwargs.get("holidays", ()) if cal is None else cal.holidays
    )
    return len(holidays) > 0


def breaks(
    busday_map: BusdayMap,
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
) -> list[dict]:
    """Return Highcharts ``xAxis.breaks`` that cut out the time *busday_map* collapses.

    For a datetime x axis with x values from `to_ms`:
    ``{"xAxis": {"type": "datetime", "breaks": breaks(...)}}``. Each break is
    ``{"from": ms, "to": ms, "breakSize": 0}``. The weekly schedule (off-days
    and off-hours) comes as breaks with ``repeat``, daily if every day is the
    same, else weekly; they cover any range. Holidays and data gaps come as
    one break each. No two breaks overlap; adjacent breaks touch.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule, and in data mode the data gaps.
    start, end : datetime-like or None, optional
        Range to cover with the holiday and data-gap breaks. Needed if the
        map has holidays; in data mode it defaults to the first and last
        data point. Not needed for a weekly schedule alone.

    Raises
    ------
    ValueError
        If *busday_map* uses ``spacing="equal"`` (breaks keep time
        proportional), a range is needed and not given, or the schedule has
        no business time.

    Examples
    --------
    ```python
    import busdayaxis
    from busdayaxis import highcharts as bhighcharts

    bmap = busdayaxis.BusdayMap(bushours=(9, 17), holidays=["2025-01-01"])
    options = {
        "xAxis": {"type": "datetime", "breaks": bhighcharts.breaks(bmap, start, end)},
        "series": [{"data": list(zip(bhighcharts.to_ms(dates), values))}],
    }
    ```
    """
    if busday_map._spacing == "equal":
        raise ValueError(
            "breaks keep time proportional and cannot give spacing='equal'; "
            "plot busday_map.to_busday(dates) on a linear axis instead."
        )
    pattern = _pattern(busday_map)
    if not _has_extras(busday_map):
        return pattern
    view = _view(busday_map, start, end)
    if view is None:
        raise ValueError(
            "Holidays need explicit breaks: pass start and end (the range of the data)."
        )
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
    start: ArrayLike,
    end: ArrayLike,
    *,
    freq: str | None = None,
    fmt: str | None = None,
) -> dict:
    """Return Highcharts ``xAxis`` settings for the ticks of `BusdayMap.ticks`.

    ``{"xAxis": {**tick_positions(...), "breaks": ...}}``: ``tickPositions``
    in milliseconds, and the labels in ``labels.format`` as a lookup by
    tick position. A tick at a day start lies in a break, where Highcharts
    drops it; it is drawn at the session open instead. The ticks are fixed:
    they do not follow zoom.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule.
    start, end : datetime-like
        The range to label.
    freq, fmt : str or None, optional
        As for `BusdayMap.ticks`.
    """
    ticks = busday_map.ticks(start, end, freq=freq, fmt=fmt)
    positions = to_ms(busday_map.from_busday(ticks.positions))
    settings: dict = {
        "tickPositions": positions,
        "labels": {"format": _lookup(positions, ticks.labels)},
    }
    if ticks.offset:
        settings["title"] = {"text": ticks.offset}
    return settings


def _lookup(positions: list[int], labels: list[str]) -> str:
    """Return a Highcharts format string that picks the label of each tick.

    Highcharts format strings have ``{#if}`` blocks and ``{#eq}`` helpers
    (Highcharts 11.1 and later); a chain of them maps a tick to its label.
    """
    parts = []
    for pos, label in zip(positions, labels, strict=True):
        text = label.replace("{", "&#123;").replace("}", "&#125;").replace("\n", "<br>")
        parts.append(f"{{#eq value {pos}}}{text}{{/eq}}")
    return "".join(parts)
