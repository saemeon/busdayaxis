# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""plotly adapter: a busday axis from a `busdayaxis.BusdayMap`, as plain dicts.

Two routes. ``rangebreaks`` keeps plotly's date axis and cuts out the time
the map collapses (plotly's own way). The numeric route plots
``BusdayMap.to_busday(dates)`` on a linear axis, labelled by ``tickvals``;
it also gives equal spacing and works with ``scattergl``. Needs no plotly
import: the results are dicts for ``fig.update_xaxes(...)``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import numpy as np

from busdayaxis._core import BusdayMap, to_datetime64

if TYPE_CHECKING:
    from numpy.typing import ArrayLike, NDArray

__all__ = ["rangebreaks", "tickvals"]

_ONE_DAY = np.timedelta64(1, "D")


def _date_strings(dates: NDArray[np.datetime64]) -> list[str]:
    """Return plotly date strings ("2025-01-06 09:00:00.000000")."""
    return [s.replace("T", " ") for s in np.datetime_as_string(dates, unit="us")]


def _view(
    busday_map: BusdayMap, start: ArrayLike | None, end: ArrayLike | None
) -> tuple[np.datetime64, np.datetime64] | None:
    knots = busday_map.knots
    if start is None and knots is not None:
        start = knots.x[0]
    if end is None and knots is not None:
        end = knots.x[-1]
    if start is None or end is None:
        return None
    lo = cast("np.datetime64", to_datetime64(start)[()])
    hi = cast("np.datetime64", to_datetime64(end)[()])
    return (lo, hi) if lo <= hi else (hi, lo)


def _pattern_breaks(busday_map: BusdayMap) -> list[dict] | None:
    """Return pattern rangebreaks if one kind of break covers the schedule.

    Only weekly off-days, or only daily off-hours: then no two breaks
    overlap. plotly.js before 4.3.1 hides the plot when one break overlaps
    two others (plotly.js issue 7270), as weekends and nights do.
    """
    kwargs = busday_map._busday_kwargs
    if busday_map.knots is not None or "busdaycal" in kwargs:
        return None
    if len(kwargs.get("holidays", ())) > 0:
        return None
    weekmask = np.asarray(np.busdaycalendar(weekmask=kwargs["weekmask"]).weekmask)
    on = [busday_map._bushours[i] for i in range(7) if weekmask[i]]
    full_day = [(0.0, 24.0)]
    if all(weekmask):
        if on and all(day == full_day for day in on):
            return []  # Nothing to cut out.
        if not on or any(day != on[0] for day in on):
            return None
        intervals = on[0]
        # Off-hours between the sessions and overnight; [e, s] wraps midnight.
        pairs = [
            (intervals[i][1], intervals[i + 1][0]) for i in range(len(intervals) - 1)
        ]
        if not (intervals[-1][1] == 24 and intervals[0][0] == 0):
            pairs.append((intervals[-1][1], intervals[0][0]))
        return [{"pattern": "hour", "bounds": [e, s]} for e, s in pairs if e != s]
    if any(day != full_day for day in on):
        return None
    # Runs of off-days; plotly counts days from Sunday = 0, ours from Monday.
    breaks = []
    for i in range(7):
        if not weekmask[i] and weekmask[i - 1]:
            j = i
            while not weekmask[j % 7]:
                j += 1
            breaks.append(
                {"pattern": "day of week", "bounds": [(i + 1) % 7, (j + 1) % 7]}
            )
    return breaks


def _cut_out(
    busday_map: BusdayMap, lo: np.datetime64, hi: np.datetime64
) -> NDArray[np.datetime64]:
    """Return the time the map collapses between *lo* and *hi*.

    An ``(n, 2)`` array of disjoint, sorted ``[start, end]`` intervals:
    off-days, off-hours and, in data mode, the cut-out part of each gap.
    """
    days = np.arange(
        lo.astype("datetime64[D]") - _ONE_DAY,
        hi.astype("datetime64[D]") + 2 * _ONE_DAY,
        dtype="datetime64[D]",
    )
    on_day = np.is_busday(days, **busday_map._busday_kwargs)
    weekday = (days.astype(np.int64) + 3) % 7
    sessions = []
    for day, is_on, wd in zip(days, on_day, weekday, strict=True):
        if not is_on:
            continue
        start = day.astype("datetime64[us]")
        for s, e in busday_map._bushours[int(wd)]:
            sessions.append((start + _hours(s), start + _hours(e)))
    # The complement of the sessions, within the padded days.
    edges = [days[0].astype("datetime64[us]")]
    cuts = []
    for s, e in sessions:
        if s > edges[-1]:
            cuts.append((edges[-1], s))
        edges.append(max(edges[-1], e))
    end_all = days[-1].astype("datetime64[us]") + _ONE_DAY
    if end_all > edges[-1]:
        cuts.append((edges[-1], end_all))

    knots = busday_map.knots
    if knots is not None:
        k = np.nonzero(knots.gap)[0]
        edge = (knots.v[k + 1] - knots.v[k]) / 2
        a = busday_map._from_busday(knots.u[k] + edge)
        b = busday_map._from_busday(knots.u[k + 1] - edge)
        cuts.extend(zip(a, b, strict=True))

    merged: list[list[np.datetime64]] = []
    for s, e in sorted(cuts):
        if merged and s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    out = np.array(merged, dtype="datetime64[us]").reshape(-1, 2)
    out = out[(out[:, 1] > lo) & (out[:, 0] < hi)]
    return out[out[:, 1] > out[:, 0]]


def _hours(h: float) -> np.timedelta64:
    return np.timedelta64(round(h * 3_600_000_000), "us")


def rangebreaks(
    busday_map: BusdayMap,
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
) -> list[dict]:
    """Return plotly ``rangebreaks`` that cut out the time *busday_map* collapses.

    For a plotly date axis: ``fig.update_xaxes(rangebreaks=rangebreaks(...))``.
    Times stay proportional; plotly cuts collapsed time out completely, and a
    data gap keeps one typical step, as with ``spacing="time"``.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule, and in data mode the data gaps.
    start, end : datetime-like or None, optional
        Range to cover. Only weekly off-days, or only daily off-hours, give
        plotly patterns that cover any range. Other schedules (both, per-day
        hours, holidays, data gaps) give one break per collapsed interval, and
        need a range; in data mode it defaults to the first and last data
        point. Breaks never overlap: plotly.js before 4.3.1 hides the plot
        when one break overlaps two others.

    Raises
    ------
    ValueError
        If *busday_map* uses ``spacing="equal"`` (rangebreaks cannot give
        every entry the same width; use the numeric route), or a range is
        needed and not given.

    Examples
    --------
    ```python
    import busdayaxis
    from busdayaxis import plotly as bplotly

    bmap = busdayaxis.BusdayMap(bushours=(9, 17), holidays=["2025-01-01"])
    fig.update_xaxes(rangebreaks=bplotly.rangebreaks(bmap, dates[0], dates[-1]))
    ```
    """
    if busday_map._spacing == "equal":
        raise ValueError(
            "rangebreaks keep time proportional and cannot give spacing='equal'; "
            "plot busday_map.to_busday(dates) on a linear axis with tickvals()."
        )
    patterns = _pattern_breaks(busday_map)
    if patterns is not None:
        return patterns
    view = _view(busday_map, start, end)
    if view is None:
        raise ValueError(
            "This schedule needs explicit breaks: pass start and end (the range "
            "of the data)."
        )
    cuts = _cut_out(busday_map, *view)
    return [{"bounds": _date_strings(c)} for c in cuts]


def tickvals(
    busday_map: BusdayMap,
    start: ArrayLike,
    end: ArrayLike,
    *,
    numeric: bool = False,
    freq: str | None = None,
    fmt: str | None = None,
) -> dict:
    """Return plotly axis settings for the ticks of `BusdayMap.ticks`.

    ``fig.update_xaxes(**tickvals(...))``. The labels are the concise labels
    that busdayaxis gives Matplotlib; the offset text (the year or date the
    labels leave out) becomes the axis title.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule.
    start, end : datetime-like
        The range to label.
    numeric : bool, optional
        If True, tick values are axis positions, for x values from
        ``busday_map.to_busday(dates)``; the result also sets the axis type
        and range. If False, tick values are dates, for a date axis.
    freq, fmt : str or None, optional
        As for `BusdayMap.ticks`.
    """
    ticks = busday_map.ticks(start, end, freq=freq, fmt=fmt)
    settings: dict = {"tickmode": "array", "ticktext": ticks.labels}
    if numeric:
        settings["tickvals"] = ticks.positions.tolist()
        settings["type"] = "linear"
        lo, hi = busday_map.to_busday(
            np.concatenate([to_datetime64(start).ravel(), to_datetime64(end).ravel()])
        )
        settings["range"] = [float(lo), float(hi)]
    else:
        # A day start (00:00) lies in cut-out time, where plotly hides ticks;
        # draw it where its position is, at the session open.
        settings["tickvals"] = _date_strings(busday_map.from_busday(ticks.positions))
    if ticks.offset:
        settings["title"] = {"text": ticks.offset}
    return settings
