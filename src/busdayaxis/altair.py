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

from busdayaxis._core import BusdayMap, _range, _title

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
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
    *,
    freq: str | None = None,
    fmt: str | None = None,
    minticks: int = 5,
    maxticks: int | None = None,
    title: str | None = None,
) -> dict:
    """Return Vega-Lite axis properties for the ticks of `BusdayMap.ticks`.

    For a quantitative axis of ``busday_map.to_busday(dates)``:
    ``alt.X("pos:Q", axis=alt.Axis(**axis(...)))``. ``labelExpr`` gives
    each tick its concise label, as on the Matplotlib axis. The offset text
    (the year or date that the labels leave out) is in the axis title;
    without a title or an offset text, the axis has no title.

    The ticks are fixed. On pan or zoom (for example with
    ``chart.interactive()``), the ticks move with the data and ticks outside
    the view disappear, but no new ticks appear: zoomed in far, the axis can
    show one tick or none. Compute the ticks for the range that the reader
    looks at.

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
        The Vega-Lite axis properties ``values``, ``tickCount``,
        ``labelExpr`` and ``title``.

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
    values = ticks.positions.tolist()
    properties = {
        "values": values,
        # Without it, a layer with a plain quantitative x (a rule, a text)
        # makes Vega thin the values to its own tick count.
        "tickCount": len(values),
        "labelExpr": _label_expr(values, ticks.labels),
        "title": _title(title, ticks.offset) or None,
    }
    return properties


def scale(
    busday_map: BusdayMap,
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
) -> dict:
    """Return Vega-Lite scale properties for the range *start* to *end*.

    The domain is the range in axis positions. ``zero`` is off: by default,
    a quantitative scale starts at zero, which is far from any business-day
    position. ``nice`` is off, so the axis ends at *start* and *end*.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like, array of datetimes or None, optional
        Range to show, in either order. If *start* is an array of dates and
        *end* is None, the first and last date. If both are None, the first
        and last data point in data mode.

    Returns
    -------
    dict
        The Vega-Lite scale properties ``domain``, ``zero`` and ``nice``.

    Raises
    ------
    ValueError
        If no range is given.
    TypeError
        If *start* or *end* holds numbers, not dates.
    """
    lo, hi = busday_map.to_busday(np.array(_range(busday_map, start, end)))
    properties = {"domain": [float(lo), float(hi)], "zero": False, "nice": False}
    return properties


def x(
    busday_map: BusdayMap,
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
    *,
    field: str,
    freq: str | None = None,
    fmt: str | None = None,
    minticks: int = 5,
    maxticks: int | None = None,
    title: str | None = None,
) -> alt.X:
    """Return an ``alt.X`` channel for a busday axis.

    *field* holds ``busday_map.to_busday(dates)``. The channel is
    quantitative, with `axis` and `scale` for *start* to *end*. Keep the
    dates in another column for tooltips. As with `axis`, the ticks do not
    change on zoom. Imports Altair.

    A chained ``.title(...)`` replaces the offset text. A chained
    ``.axis(...)`` or ``.scale(...)`` replaces the whole axis or scale, and
    the busday ticks or domain are lost: add properties to the dicts of
    `axis` and `scale` instead, as in
    ``alt.X("pos:Q", axis=alt.Axis(**axis(...), labelAngle=-45))``.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like, array of datetimes or None, optional
        Range to show and label, in either order. If *start* is an array of
        dates and *end* is None, the first and last date. If both are None, the first
        and last data point in data mode.
    field : str
        Name of the column with the axis positions.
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
    altair.X
        Quantitative x channel.

    Raises
    ------
    ValueError
        If no range is given, or as for `BusdayMap.ticks`.
    TypeError
        If *start* or *end* holds numbers, not dates.

    Examples
    --------

    .. code-block:: python

        import altair as alt
        import busdayaxis
        from busdayaxis import altair as baltair

        bmap = busdayaxis.BusdayMap(bushours=(9, 17))
        df["pos"] = bmap.to_busday(df["date"])
        alt.Chart(df).mark_line().encode(
            x=baltair.x(bmap, df["date"], field="pos"),
            y="price:Q",
            tooltip=["date:T", "price:Q"],
        ).interactive()
    """
    import altair as alt

    lo, hi = _range(busday_map, start, end)
    axis_properties = axis(
        busday_map,
        lo,
        hi,
        freq=freq,
        fmt=fmt,
        minticks=minticks,
        maxticks=maxticks,
        title=title,
    )
    channel_title = axis_properties.pop("title")
    # On the channel, not the axis (where it would win): then a chained
    # ``.title(...)`` replaces it.
    channel = alt.X(
        field,
        type="quantitative",
        title=channel_title,
        axis=alt.Axis(**axis_properties),
        scale=alt.Scale(**scale(busday_map, lo, hi)),
    )
    return channel
