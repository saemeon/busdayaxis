# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""bqplot adapter: a busday axis from a `busdayaxis.BusdayMap`.

Plot ``BusdayMap.to_busday(dates)`` on a ``bqplot.LinearScale`` and label the
axis with the ticks of `BusdayMap.ticks`. ``axis`` gives fixed ticks as
plain values; ``link_zoom`` recomputes them when the scale's range changes
(pan and zoom), in a live kernel only. Imports no bqplot.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np

from busdayaxis._core import BusdayMap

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
    start: ArrayLike,
    end: ArrayLike,
    *,
    freq: str | None = None,
    fmt: str | None = None,
) -> dict[str, Any]:
    """Return ``bqplot.Axis`` settings for the ticks of `BusdayMap.ticks`.

    For x values from ``busday_map.to_busday(dates)`` on a ``LinearScale``:
    ``bqplot.Axis(scale=x_scale, **axis(...))``. The result has
    ``tick_values`` (the tick positions), ``tick_labels`` (a dictionary from
    position to label) and ``label`` (the offset text: the year or date the
    labels leave out). The ticks are fixed: they do not change when the user
    pans or zooms (see `link_zoom`).

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule.
    start, end : datetime-like
        The range to label.
    freq, fmt : str or None, optional
        As for `BusdayMap.ticks`.

    Examples
    --------
    ```python
    import bqplot as bq

    import busdayaxis
    from busdayaxis import bqplot as bbqplot

    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    x_scale = bq.LinearScale()
    line = bq.Lines(x=bmap.to_busday(dates), y=prices,
                    scales={"x": x_scale, "y": bq.LinearScale()})
    x_axis = bq.Axis(scale=x_scale, **bbqplot.axis(bmap, dates[0], dates[-1]))
    ```
    """
    ticks = busday_map.ticks(start, end, freq=freq, fmt=fmt)
    positions = ticks.positions.astype(float)
    settings = {
        "tick_values": positions,
        "tick_labels": {
            _js_key(p): label
            for p, label in zip(positions.tolist(), ticks.labels, strict=True)
        },
        "label": ticks.offset,
    }
    return settings


def link_zoom(
    axis: Any,
    busday_map: BusdayMap,
    start: ArrayLike,
    end: ArrayLike,
    *,
    freq: str | None = None,
    fmt: str | None = None,
) -> Callable[[], None]:
    """Set the ticks of *axis* and recompute them when its scale's range changes.

    Observes ``axis.scale.min`` and ``axis.scale.max``, which bqplot's
    ``PanZoom`` interaction sets, and sets the settings of the function
    `axis` for the range in view. A bound that is None (the scale fits the
    data) counts as *start* or *end*. This runs in Python: it works in a
    live kernel (Jupyter, Voilà), not in a page saved as static HTML, where
    the ticks stay as they were when the page was saved.

    Parameters
    ----------
    axis : bqplot.Axis
        The axis of business-time positions, on a ``LinearScale``.
    busday_map : BusdayMap
        The schedule.
    start, end : datetime-like
        The full range: the ticks to start with, and the range of a bound
        that is None.
    freq, fmt : str or None, optional
        As for `BusdayMap.ticks`.

    Returns
    -------
    callable
        Call it to stop following the scale.

    Examples
    --------
    ```python
    x_axis = bq.Axis(scale=x_scale)
    bbqplot.link_zoom(x_axis, bmap, dates[0], dates[-1])
    fig = bq.Figure(marks=[line], axes=[x_axis, y_axis],
                    interaction=bq.interacts.PanZoom(scales={"x": [x_scale]}))
    ```
    """
    scale = axis.scale
    # One at a time: a list of a string and a time-zone-aware date fails.
    full = [float(busday_map.to_busday(start)), float(busday_map.to_busday(end))]

    def update(_change: object = None) -> None:
        lo = full[0] if scale.min is None else scale.min
        hi = full[1] if scale.max is None else scale.max
        view = busday_map.from_busday(np.array([lo, hi], dtype=float))
        settings = _axis_settings(busday_map, view[0], view[1], freq=freq, fmt=fmt)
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
