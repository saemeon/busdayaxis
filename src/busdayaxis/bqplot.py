# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Busday ticks for a bqplot axis on a ``LinearScale``; imports no bqplot.

Plot ``BusdayMap.to_busday(dates)``. ``axis`` gives fixed ticks as plain values;
``link_zoom`` recomputes them on pan and zoom, in a live kernel only.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np

from busdayaxis._core import _FIRST_DAY, _LAST_DAY, BusdayMap, _range, _title

if TYPE_CHECKING:
    from collections.abc import Callable

    from numpy.typing import ArrayLike

__all__ = ["axis", "link_zoom"]


def _js_key(value: float) -> str:
    """Return *value* as JavaScript writes a number.

    bqplot looks up a tick label by the tick value, which JavaScript turns
    into a string: ``3`` for 3.0, where Python writes ``3.0``.
    """
    if float(value).is_integer() and abs(value) < 1e21:
        return str(int(value))
    return repr(value)


def axis(
    busday_map: BusdayMap,
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
    *,
    freq: str | None = None,
    fmt: str | None = None,
    minticks: int = 5,
    maxticks: int | None = None,
    title: str | None = None,
) -> dict[str, Any]:
    """Return ``bqplot.Axis`` settings for the ticks of `BusdayMap.ticks`.

    For x values from ``busday_map.to_busday(dates)`` on a ``LinearScale``:
    ``bqplot.Axis(scale=x_scale, **axis(...))``. The ticks are fixed: they
    do not change on pan or zoom (see `link_zoom`).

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
        Keyword arguments for ``bqplot.Axis``: ``tick_values`` (the tick
        positions), ``tick_labels`` (a dict from position to label) and
        ``label`` (the axis title, see *title*).

    Raises
    ------
    ValueError
        If no range is given, or as for `BusdayMap.ticks`.
    TypeError
        If *start* or *end* holds numbers, not dates.

    Examples
    --------

    .. code-block:: python

        import bqplot as bq

        import busdayaxis
        from busdayaxis import bqplot as bbqplot

        bmap = busdayaxis.BusdayMap(bushours=(9, 17))
        x_scale = bq.LinearScale()
        line = bq.Lines(x=bmap.to_busday(dates), y=prices,
                        scales={"x": x_scale, "y": bq.LinearScale()})
        x_axis = bq.Axis(scale=x_scale, **bbqplot.axis(bmap, dates))
    """
    lo, hi = _range(busday_map, start, end)
    ticks = busday_map.ticks(
        lo, hi, freq=freq, fmt=fmt, minticks=minticks, maxticks=maxticks
    )
    positions = ticks.positions.astype(float)
    settings = {
        "tick_values": positions,
        "tick_labels": {
            _js_key(p): label
            for p, label in zip(positions.tolist(), ticks.labels, strict=True)
        },
        "label": _title(title, ticks.offset),
    }
    return settings


def link_zoom(
    axis: Any,
    busday_map: BusdayMap,
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
    *,
    freq: str | None = None,
    fmt: str | None = None,
    minticks: int = 5,
    maxticks: int | None = None,
    title: str | None = None,
) -> Callable[[], None]:
    """Set the ticks of *axis* and recompute them when its scale's range changes.

    Observes ``axis.scale.min`` and ``axis.scale.max``, which bqplot's
    ``PanZoom`` interaction sets, and applies the settings of `axis` for
    the range in view. A bound that is None (the scale fits the data)
    counts as *start* or *end*. A view beyond the years 1678 to 2261 is cut
    to them. The update runs in Python, so it needs a live kernel (Jupyter,
    Voilà). In a page saved as static HTML, the ticks stay as they were when
    the page was saved.

    Parameters
    ----------
    axis : bqplot.Axis
        Axis of business-time positions, on a ``LinearScale``.
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like, array of datetimes or None, optional
        Full range, in either order: the range of the first ticks, and the
        value of a bound that is None. If *start* is an array of dates and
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
    callable
        Function that stops following the scale.

    Raises
    ------
    TypeError
        If the scale of *axis* is not a ``LinearScale`` (for example the
        ``DateScale`` of ``bqplot.pyplot.plot(dates, y)``), or if *start* or
        *end* holds numbers, not dates.
    ValueError
        If no range is given, or as for `BusdayMap.ticks`.

    Examples
    --------

    .. code-block:: python

        x_axis = bq.Axis(scale=x_scale)
        bbqplot.link_zoom(x_axis, bmap, dates)
        fig = bq.Figure(marks=[line], axes=[x_axis, y_axis],
                        interaction=bq.interacts.PanZoom(scales={"x": [x_scale]}))
    """
    scale = axis.scale
    if type(scale).__name__ != "LinearScale":
        raise TypeError(
            "link_zoom needs an axis on a bqplot LinearScale of "
            f"busday_map.to_busday(dates), not a {type(scale).__name__}. "
            "bqplot.pyplot.plot(dates, y) makes a DateScale: plot "
            "busday_map.to_busday(dates) instead."
        )
    full = busday_map.to_busday(np.array(_range(busday_map, start, end))).tolist()
    limits = busday_map.to_busday(np.array([_FIRST_DAY, _LAST_DAY]))

    def update(_change: object = None) -> None:
        lo = full[0] if scale.min is None else scale.min
        hi = full[1] if scale.max is None else scale.max
        if not (np.isfinite(lo) and np.isfinite(hi)):
            return
        lo, hi = np.clip(sorted((lo, hi)), *limits)
        view = busday_map.from_busday(np.array([lo, hi], dtype=float))
        settings = _axis_settings(
            busday_map,
            view[0],
            view[1],
            freq=freq,
            fmt=fmt,
            minticks=minticks,
            maxticks=maxticks,
            title=title,
        )
        with axis.hold_sync():
            for name, value in settings.items():
                setattr(axis, name, value)

    update()
    scale.observe(update, names=["min", "max"])

    def unlink() -> None:
        scale.unobserve(update, names=["min", "max"])

    return unlink


# link_zoom's parameter *axis* shadows the function `axis`.
_axis_settings = axis
