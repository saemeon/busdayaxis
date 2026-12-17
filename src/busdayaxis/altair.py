# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Busday axes for Altair (Vega-Lite), on a quantitative axis of business time.

``axis`` and ``scale`` return the Vega-Lite ``axis`` and ``scale`` properties as
dicts. ``x`` returns an ``alt.X``; it imports Altair.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import numpy as np

from busdayaxis._core import BusdayMap, to_datetime64

if TYPE_CHECKING:
    import altair as alt
    from numpy.typing import ArrayLike

__all__ = ["axis", "scale", "x"]


def _label_expr(values: list[float], labels: list[str]) -> str:
    """Return a Vega expression that maps each tick value to its label.

    The tick values come back as ``datum.value`` unchanged (JSON keeps a
    float exact), so ``indexof`` finds them. Any other value gets no label.
    """
    vals = json.dumps(values)
    texts = json.dumps(labels)
    return (
        f"indexof({vals}, datum.value) < 0 ? '' : {texts}[indexof({vals}, datum.value)]"
    )


def axis(
    busday_map: BusdayMap,
    start: ArrayLike,
    end: ArrayLike,
    *,
    freq: str | None = None,
    fmt: str | None = None,
) -> dict:
    """Return Vega-Lite axis properties for the ticks of `BusdayMap.ticks`.

    For a quantitative axis of ``busday_map.to_busday(dates)``:
    ``alt.X("pos:Q", axis=alt.Axis(**axis(...)))``. The tick values are the
    tick positions. ``labelExpr`` gives each tick its concise label, as on
    the Matplotlib axis. The offset text (the year or date that the labels
    leave out) is the axis title; without an offset text, the axis has no
    title.

    The ticks are fixed. On pan or zoom (for example with
    ``chart.interactive()``), the ticks move with the data and ticks outside
    the view disappear, but no new ticks appear: zoomed in far, the axis can
    show one tick or none. Compute the ticks for the range that the reader
    looks at.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like
        Range to label.
    freq, fmt : str or None, optional
        Tick frequency and label format, as for `BusdayMap.ticks`.

    Returns
    -------
    dict
        The Vega-Lite axis properties ``values``, ``labelExpr`` and ``title``.
    """
    ticks = busday_map.ticks(start, end, freq=freq, fmt=fmt)
    values = ticks.positions.tolist()
    properties = {
        "values": values,
        "labelExpr": _label_expr(values, ticks.labels),
        "title": ticks.offset or None,
    }
    return properties


def scale(busday_map: BusdayMap, start: ArrayLike, end: ArrayLike) -> dict:
    """Return Vega-Lite scale properties for the range *start* to *end*.

    The domain is the range in axis positions. ``zero`` is off: by default,
    a quantitative scale starts at zero, which is far from any business-day
    position. ``nice`` is off, so the axis ends at *start* and *end*.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like
        Range to show.

    Returns
    -------
    dict
        The Vega-Lite scale properties ``domain``, ``zero`` and ``nice``.
    """
    lo, hi = busday_map.to_busday(
        np.concatenate([to_datetime64(start).ravel(), to_datetime64(end).ravel()])
    )
    properties = {"domain": [float(lo), float(hi)], "zero": False, "nice": False}
    return properties


def x(
    busday_map: BusdayMap,
    field: str,
    start: ArrayLike,
    end: ArrayLike,
    *,
    freq: str | None = None,
    fmt: str | None = None,
    title: str | None = None,
) -> alt.X:
    """Return an ``alt.X`` channel for a busday axis.

    *field* holds ``busday_map.to_busday(dates)``. The channel is
    quantitative, with `axis` and `scale` for *start* to *end*. Keep the
    dates in another column for tooltips. As with `axis`, the ticks do not
    change on zoom. Imports Altair.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    field : str
        Name of the column with the axis positions.
    start, end : datetime-like
        Range to show and label.
    freq, fmt : str or None, optional
        Tick frequency and label format, as for `BusdayMap.ticks`.
    title : str or None, optional
        Axis title. If None, the offset text, as in `axis`.

    Returns
    -------
    altair.X
        Quantitative x channel.

    Examples
    --------
    ```python
    import altair as alt
    import busdayaxis
    from busdayaxis import altair as baltair

    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    df["pos"] = bmap.to_busday(df["date"])
    alt.Chart(df).mark_line().encode(
        x=baltair.x(bmap, "pos", df["date"].min(), df["date"].max()),
        y="price:Q",
        tooltip=["date:T", "price:Q"],
    ).interactive()
    ```
    """
    import altair as alt

    axis_properties = axis(busday_map, start, end, freq=freq, fmt=fmt)
    if title is not None:
        # On the axis, not the channel: the axis title wins in Vega-Lite.
        axis_properties["title"] = title
    channel = alt.X(
        field,
        type="quantitative",
        axis=alt.Axis(**axis_properties),
        scale=alt.Scale(**scale(busday_map, start, end)),
    )
    return channel
