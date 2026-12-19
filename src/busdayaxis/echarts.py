# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Axis breaks and ticks for an ECharts 6 time axis, as option dicts.

``breaks`` gives ``xAxis.breaks``; ``axis`` adds hidden break marks and the ticks
of `BusdayMap.ticks`. Imports no ECharts or pyecharts.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal
from urllib.parse import quote

import numpy as np

from busdayaxis._core import BusdayMap, _cut_out, _range, _title

if TYPE_CHECKING:
    from collections.abc import Callable

    from numpy.typing import ArrayLike, NDArray

__all__ = ["axis", "breaks"]

# Look up the label of a tick value. ECharts passes the value as epoch
# milliseconds; a date string is parsed in the browser's local time zone,
# so its key is the local date and time, written as the strings are. The
# labels are percent-encoded: the source then has no double quote or
# backslash, which hosts such as pyecharts escape when they embed it.
_FORMATTER_LOCAL = """function (value) {
  var labels = {%s};
  var d = new Date(value), p = function (n) { return (n < 10 ? '0' : '') + n; };
  var key = d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate())
    + ' ' + p(d.getHours()) + ':' + p(d.getMinutes()) + ':' + p(d.getSeconds());
  return labels.hasOwnProperty(key) ? decodeURIComponent(labels[key]) : '';
}"""

_FORMATTER_MS = """function (value) {
  var labels = {%s};
  return labels.hasOwnProperty(value) ? decodeURIComponent(labels[value]) : '';
}"""


def _values(
    dates: NDArray[np.datetime64], *, epoch_ms: bool, unit: Literal["s", "ms"] = "s"
) -> list:
    """Return ECharts time values: epoch milliseconds or local date strings.

    With *unit* ``"ms"``, a string keeps a fraction of a second, if any.
    """
    if epoch_ms:
        return dates.astype("datetime64[ms]").astype(np.int64).tolist()
    text = np.datetime_as_string(dates, unit=unit)
    return [s.replace("T", " ").removesuffix(".000") for s in text]


def breaks(
    busday_map: BusdayMap,
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
    *,
    epoch_ms: bool = False,
) -> list[dict]:
    """Return ECharts axis breaks that cut out the time *busday_map* collapses.

    For the ``breaks`` option of an ECharts 6 ``time`` axis. Times stay
    proportional; a data gap keeps one typical step, as with
    ``spacing="time"``.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like, array of datetimes or None, optional
        Range to cover, in either order. If *start* is an array of dates and
        *end* is None, the first and last date. If both are None, the first
        and last data point in data mode. With *epoch_ms*, numbers are epoch
        milliseconds.
    epoch_ms : bool, optional
        If True, the break bounds are epoch milliseconds (UTC), for data
        given as numbers; set ``useUTC: true`` so that ECharts labels them in
        UTC. If False, the bounds are strings ``"YYYY-MM-DD HH:MM:SS"``
        (with ``.sss`` if a bound falls within a second), which ECharts
        reads in the browser's local time zone, as it reads date strings in
        the data.

    Returns
    -------
    list of dict
        One break with ``gap: 0`` per collapsed interval (off-days,
        off-hours, holidays and, in data mode, the cut-out part of each data
        gap). The breaks are sorted and do not overlap.

    Raises
    ------
    ValueError
        If *busday_map* uses ``spacing="equal"``, which breaks cannot give,
        or if no range is given.
    TypeError
        If *start* or *end* holds numbers and *epoch_ms* is False.

    Examples
    --------

    .. code-block:: python

        import busdayaxis
        from busdayaxis import echarts as becharts

        bmap = busdayaxis.BusdayMap(bushours=(9, 17), holidays=["2025-01-01"])
        option["xAxis"] = {"type": "time", "breaks": becharts.breaks(bmap, lo, hi)}
    """
    if busday_map.spacing == "equal":
        raise ValueError(
            "Axis breaks keep time proportional and cannot give "
            "spacing='equal'; plot busday_map.to_busday(dates) on a value axis."
        )
    numbers = "ms" if epoch_ms else None
    cuts = _cut_out(busday_map, *_range(busday_map, start, end, numbers))
    # Milliseconds: a session edge or data point can fall within a second.
    starts = _values(cuts[:, 0], epoch_ms=epoch_ms, unit="ms")
    ends = _values(cuts[:, 1], epoch_ms=epoch_ms, unit="ms")
    return [{"start": s, "end": e, "gap": 0} for s, e in zip(starts, ends, strict=True)]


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
    epoch_ms: bool = False,
    js_code: Callable[[str], Any] | None = None,
) -> dict:
    """Return ECharts ``xAxis`` options: breaks, hidden break marks and ticks.

    ECharts labels both edges of every break and, with many breaks, nothing
    else. These options hide the break marks and label the ticks of
    `BusdayMap.ticks` instead (``axisTick.customValues`` and
    ``axisLabel.customValues``, with a JavaScript ``formatter`` that returns
    the busdayaxis labels). The offset text (the year or date that the
    labels leave out) is the axis name. The ticks are fixed: they do not
    follow dataZoom. Needs ECharts 6.1 or later: on 6.0.0, a formatter with
    ``customValues`` stops the chart from drawing.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like, array of datetimes or None, optional
        Range to cover and label, in either order. If *start* is an array of
        dates and *end* is None, the first and last date. If both are None,
        the first and last data point in data mode. With *epoch_ms*, numbers
        are epoch milliseconds.
    freq, fmt : str or None, optional
        Tick frequency and label format, as for `BusdayMap.ticks`.
    minticks, maxticks : int or None, optional
        Fewest and most ticks for the automatic frequency, as for
        `BusdayMap.ticks`.
    title : str or None, optional
        Axis title. If None, the offset text: the year or date that the
        labels leave out. If given, the title, then the offset text after a
        comma.
    epoch_ms : bool, optional
        If True, the break bounds and tick values are epoch milliseconds
        (UTC). If False, they are local date strings. See `breaks`.
    js_code : callable or None, optional
        Wrapper for the JavaScript formatter, for example
        ``pyecharts.commons.utils.JsCode``. If None, the formatter is a
        string of JavaScript source.

    Returns
    -------
    dict
        ECharts ``xAxis`` options.

    Raises
    ------
    ValueError
        If no range is given, or as for `BusdayMap.ticks`.
    TypeError
        If *start* or *end* holds numbers and *epoch_ms* is False.

    Examples
    --------

    .. code-block:: python

        from pyecharts import options as opts
        from pyecharts.charts import Line
        from pyecharts.commons.utils import JsCode

        import busdayaxis
        from busdayaxis import echarts as becharts

        bmap = busdayaxis.BusdayMap(bushours=(9, 17))
        chart = Line().add_xaxis(dates).add_yaxis("price", prices)
        chart.set_global_opts(
            xaxis_opts=becharts.axis(bmap, dates, js_code=JsCode)
        )
    """
    lo, hi = _range(busday_map, start, end, "ms" if epoch_ms else None)
    ticks = busday_map.ticks(
        lo, hi, freq=freq, fmt=fmt, minticks=minticks, maxticks=maxticks
    )
    # A day tick lies at 00:00, in cut-out time: put it where its position
    # is, at the session open.
    values = _values(busday_map.from_busday(ticks.positions), epoch_ms=epoch_ms)
    template = _FORMATTER_MS if epoch_ms else _FORMATTER_LOCAL
    labels = ", ".join(
        f"'{v}': '{quote(label)}'"
        for v, label in zip(values, ticks.labels, strict=True)
    )
    formatter = template % labels
    settings: dict = {
        "type": "time",
        "breaks": breaks(busday_map, lo, hi, epoch_ms=epoch_ms),
        "breakArea": {"show": False},
        "axisTick": {"customValues": values},
        "axisLabel": {
            "customValues": values,
            "formatter": formatter if js_code is None else js_code(formatter),
        },
    }
    text = _title(title, ticks.offset)
    if text:
        settings.update(name=text, nameLocation="middle", nameGap=30)
    return settings
