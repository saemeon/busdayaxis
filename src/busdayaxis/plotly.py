# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Busday axes for plotly, as dicts for ``fig.update_xaxes``; imports no plotly.

``rangebreaks`` cuts time out of a date axis. ``tickvals`` labels a date axis, or a
linear axis of ``BusdayMap.to_busday(dates)`` (equal spacing, ``scattergl``).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from busdayaxis._core import RANGE_ERROR, BusdayMap, _cut_out, _range, _title, _view

if TYPE_CHECKING:
    from numpy.typing import ArrayLike, NDArray

__all__ = ["rangebreaks", "tickvals"]


# plotly hides [start, end) of a break, so a point stamped at the close would
# be hidden: each break starts 1 ms after the close.
_AFTER_CLOSE = np.timedelta64(1, "ms")
_AFTER_CLOSE_H = 1 / 3_600_000


def _date_strings(dates: NDArray[np.datetime64]) -> list[str]:
    """Return plotly date strings ("2025-01-06 09:00:00.000000")."""
    return [s.replace("T", " ") for s in np.datetime_as_string(dates, unit="us")]


def _pattern_breaks(busday_map: BusdayMap) -> list[dict] | None:
    """Return pattern rangebreaks if one kind of break covers the schedule.

    Only weekly off-days, or only daily off-hours: then no two breaks
    overlap. plotly.js before 4.3.1 hides the plot when one break overlaps
    two others (plotly.js issue 7270), as weekends and nights do.
    """
    kwargs = busday_map._busday_kwargs
    if busday_map._knots is not None:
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
        return [
            {"pattern": "hour", "bounds": [e + _AFTER_CLOSE_H, s]}
            for e, s in pairs
            if e != s
        ]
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


def rangebreaks(
    busday_map: BusdayMap,
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
) -> list[dict]:
    """Return plotly ``rangebreaks`` that cut out the time *busday_map* collapses.

    For a plotly date axis: ``fig.update_xaxes(rangebreaks=rangebreaks(...))``.
    Times stay proportional. plotly cuts collapsed time out completely; a
    data gap keeps one typical step, as with ``spacing="time"``.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like, array of datetimes or None, optional
        Range to cover, in either order. If *start* is an array of dates and
        *end* is None, the first and last date. If both are None, the first
        and last data point in data mode. Only weekly off-days, or only daily
        off-hours, give plotly patterns, which cover any range. Other
        schedules (both, per-day hours, holidays, data gaps) give one break
        per collapsed interval and need a range.

    Returns
    -------
    list of dict
        The rangebreaks. No two breaks overlap: plotly.js before 4.3.1 hides
        the plot when one break overlaps two others.

    Raises
    ------
    ValueError
        If *busday_map* uses ``spacing="equal"``, which rangebreaks cannot
        give (use ``tickvals(..., numeric=True)``), or if a range is needed
        and not given.

    Notes
    -----
    Each break starts 1 ms after the close, so that a point stamped at the
    close stays visible: plotly hides the start of a break, not its end.
    WebGL traces (``scattergl``) ignore rangebreaks; plotly express uses
    WebGL for ``px.line`` and ``px.scatter`` with more than 1000 rows unless
    ``render_mode="svg"``.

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
        raise ValueError("This schedule needs explicit breaks. " + RANGE_ERROR)
    cuts = _cut_out(busday_map, *view)
    cuts[:, 0] += _AFTER_CLOSE
    cuts = cuts[cuts[:, 1] > cuts[:, 0]]
    return [{"bounds": _date_strings(c)} for c in cuts]


def tickvals(
    busday_map: BusdayMap,
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
    *,
    numeric: bool = False,
    freq: str | None = None,
    fmt: str | None = None,
    minticks: int = 5,
    maxticks: int | None = None,
    title: str | None = None,
) -> dict:
    """Return plotly axis settings for the ticks of `BusdayMap.ticks`.

    For ``fig.update_xaxes(**tickvals(...))``. The labels are the concise
    labels that busdayaxis gives Matplotlib. The offset text (the year or
    date that the labels leave out) is the axis title.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like, array of datetimes or None, optional
        Range to label, in either order. If *start* is an array of dates and
        *end* is None, the first and last date. If both are None, the first
        and last data point in data mode.
    numeric : bool, optional
        If True, the tick values are axis positions, for x values from
        ``busday_map.to_busday(dates)``, and the result also sets the axis
        type and range. If False, the tick values are dates, for a date axis.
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
        Keyword arguments for ``fig.update_xaxes``.
    """
    lo, hi = _range(busday_map, start, end)
    ticks = busday_map.ticks(
        lo, hi, freq=freq, fmt=fmt, minticks=minticks, maxticks=maxticks
    )
    settings: dict = {"tickmode": "array", "ticktext": ticks.labels}
    if numeric:
        settings["tickvals"] = ticks.positions.tolist()
        settings["type"] = "linear"
        pos_lo, pos_hi = busday_map.to_busday(np.array([lo, hi]))
        settings["range"] = [float(pos_lo), float(pos_hi)]
    else:
        # A day start (00:00) lies in cut-out time, where plotly hides ticks;
        # draw it where its position is, at the session open.
        settings["tickvals"] = _date_strings(busday_map.from_busday(ticks.positions))
    text = _title(title, ticks.offset)
    if text:
        settings["title"] = {"text": text}
    return settings
