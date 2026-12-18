# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Busday axis for pyqtgraph, with ticks that follow pan and zoom.

Plot ``BusdayMap.to_busday(dates)`` as x and give the plot a `BusdayAxisItem`.
Importing this module imports pyqtgraph.
"""

from __future__ import annotations

import datetime as dt
from typing import Any, cast

import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt import QtCore, QtGui

from busdayaxis._core import (
    _FIRST_DAY,
    _LAST_DAY,
    FREQ_UNIT,
    BusdayMap,
    _title,
    _TooManyTicksError,
    format_ticks,
)

__all__ = ["BusdayAxisItem"]

# A label that is empty but keeps its row (HTML no-break space).
_EMPTY = "&nbsp;"
# A step much shorter than a second, in axis units (days).
_STEP = 1e-9


class BusdayAxisItem(pg.AxisItem):
    """Axis with the ticks of a `busdayaxis.BusdayMap`, for pyqtgraph.

    For x values from ``busday_map.to_busday(dates)``. On every redraw the
    axis asks `BusdayMap.ticks` for the ticks of the visible range, so the
    ticks follow pan and zoom. The labels are the concise labels that
    busdayaxis gives Matplotlib.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps. Use the map that gave
        the x values.
    orientation : {"bottom", "top", "left", "right"}, optional
        Side of the plot.
    freq : str or None, optional
        Tick frequency, as for `BusdayMap.ticks`. If None, chosen for the
        visible range and the axis length.
    fmt : str or None, optional
        strftime format for every label. If None, concise labels.
    label_spacing : float, optional
        Space per tick label, in pixels. The axis length divided by it is the
        maximum number of ticks. Not used if *freq* is given.
    show_offset : bool, optional
        If True, the axis label shows the offset text: the year or date that
        the tick labels leave out. The label row stays when there is no
        offset text, so that the plot does not move. If False, the axis label
        is left as it is.
    title : str or None, optional
        Axis title. If None, the offset text: the year or date that the
        labels leave out. If given, the title, then the offset text after a
        comma. Not used if *show_offset* is False.
    **kwargs
        Passed to ``pyqtgraph.AxisItem``.

    Raises
    ------
    ValueError
        If *label_spacing* is not positive.

    Examples
    --------

    .. code-block:: python

        import pyqtgraph as pg

        import busdayaxis
        from busdayaxis.pyqtgraph import BusdayAxisItem

        bmap = busdayaxis.BusdayMap(bushours=(9, 17))
        plot = pg.PlotWidget(axisItems={"bottom": BusdayAxisItem(bmap)})
        plot.plot(bmap.to_busday(dates), prices)
    """

    def __init__(
        self,
        busday_map: BusdayMap,
        orientation: str = "bottom",
        *,
        freq: str | None = None,
        fmt: str | None = None,
        label_spacing: float = 80.0,
        show_offset: bool = True,
        title: str | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(orientation, **kwargs)
        if label_spacing <= 0:
            raise ValueError(f"label_spacing must be positive, got {label_spacing!r}")
        self.busday_map = busday_map
        self.freq = freq
        self.fmt = fmt
        self.label_spacing = label_spacing
        self.show_offset = show_offset
        self.title = title
        #: The offset text of the last ticks; empty if the labels say it all.
        self.offset = ""
        self._labels: dict[float, str] = {}
        self._limits = busday_map.to_busday(np.array([_FIRST_DAY, _LAST_DAY]))
        if show_offset:
            # Keep the label row from the start: the offset is set during
            # paint, so a row that appears then would overlap the tick labels
            # in the first frame, and the plot would jump when it comes and
            # goes.
            self.setLabel(_title(title, "") or _EMPTY)

    def tickValues(  # noqa: N802
        self,
        minVal: float,  # noqa: N803 (pyqtgraph's names)
        maxVal: float,  # noqa: N803
        size: float,
    ) -> list[tuple[float, list[float]]]:
        """Return the ticks of the visible range, as one tick level.

        Parameters
        ----------
        minVal, maxVal : float
            Visible range, in axis positions (business days).
        size : float
            Length of the axis, in pixels.

        Returns
        -------
        list of tuple of (float, list of float)
            One ``(spacing, positions)`` tick level, or an empty list.
        """
        lo, hi = sorted((minVal, maxVal))
        lo, hi = max(lo, self._limits[0]), min(hi, self._limits[1])
        self._labels = {}
        if not hi > lo:
            return []
        most = max(2, int(size // self.label_spacing))
        start = self.busday_map.from_busday(np.array([lo]))[0]
        # A session close and the next open share a position: read the end
        # as the close, so that a view to Wed 17:00 is not one to Thu 09:00.
        end = self.busday_map.from_busday(np.array([hi - _STEP]))[0]
        minticks = min(5, most)
        try:
            ticks = self.busday_map.ticks(
                start,
                end,
                freq=self.freq,
                fmt=self.fmt,
                minticks=minticks,
                maxticks=most,
            )
        except _TooManyTicksError:
            # Zoomed out too far for the user's freq: choose the frequency as
            # by default, rather than stop the redraw.
            ticks = self.busday_map.ticks(
                start, end, fmt=self.fmt, minticks=minticks, maxticks=most
            )
        positions = ticks.positions.tolist()
        labels, offset = ticks.labels, ticks.offset
        if self.fmt is None and len(positions) > 2:
            # pyqtgraph leaves out a label that crosses the end of the axis.
            # An edge label can carry the year or the day of all ticks: label
            # the other ticks as if it were absent, at the same frequency, so
            # that the context moves to the next label or to the offset.
            cut_first = self._dropped(positions[0], labels[0], minVal, maxVal, size)
            cut_last = self._dropped(positions[-1], labels[-1], minVal, maxVal, size)
            inner = ticks.dates[int(cut_first) : len(positions) - int(cut_last)]
            if (cut_first or cut_last) and len(inner) > 0:
                unit, interval = self.busday_map._freq(
                    start, end, self.freq, minticks, most
                )
                again = self.busday_map.ticks(
                    inner[0], inner[-1], freq=f"{interval}{FREQ_UNIT[unit]}", fmt=None
                )
                relabel = dict(zip(again.positions.tolist(), again.labels, strict=True))
                labels = [
                    relabel.get(p, label)
                    for p, label in zip(positions, labels, strict=True)
                ]
                offset = again.offset
        self._labels = dict(zip(positions, labels, strict=True))
        self._set_offset(offset)
        if not positions:
            return []
        spacing = (
            float(np.median(np.diff(positions))) if len(positions) > 1 else hi - lo
        )
        return [(spacing, positions)]

    def _dropped(
        self, pos: float, label: str, lo: float, hi: float, size: float
    ) -> bool:
        """Return True if pyqtgraph leaves out *label* at *pos*.

        As in ``AxisItem.generateDrawSpecs``: the label box is centred on the
        tick, and a box that crosses the axis box is not drawn.
        """
        style = cast("dict[str, Any]", self.style)  # pyqtgraph's dict, not QStyle
        font: QtGui.QFont = style["tickFont"] or self.font()
        box = QtGui.QFontMetricsF(font).boundingRect(
            QtCore.QRectF(0, 0, 100, 100), QtCore.Qt.AlignmentFlag.AlignCenter, label
        )
        bounds = self.mapRectFromParent(self.geometry())
        outer = self.boundingRect()
        if self.orientation in ("top", "bottom"):
            half = box.width() / 2
            slack_lo = bounds.left() - outer.left()
            slack_hi = outer.right() - bounds.right()
        else:
            half = box.height() / 2
            slack_lo = outer.bottom() - bounds.bottom()
            slack_hi = bounds.top() - outer.top()
        from_lo = (pos - min(lo, hi)) / abs(hi - lo) * size
        dropped = from_lo + slack_lo < half or size - from_lo + slack_hi < half
        return dropped

    def tickStrings(  # noqa: N802
        self, values: list[float], scale: float, spacing: float
    ) -> list[str]:
        """Return the labels of the ticks at *values*.

        Parameters
        ----------
        values : list of float
            Tick positions, as `tickValues` returned them.
        scale, spacing : float
            Unused; part of the pyqtgraph signature.

        Returns
        -------
        list of str
            One label per tick.
        """
        if all(v in self._labels for v in values):
            return [self._labels[v] for v in values]
        # Ticks not from tickValues (set with setTicks, say): label the dates.
        dates = self.busday_map.from_busday(np.asarray(values, dtype=float))
        return format_ticks(dates, self.fmt)[0]

    def datetime_at(self, x: float) -> dt.datetime | None:
        """Return the datetime at axis position *x*, for crosshair readouts.

        Parameters
        ----------
        x : float
            Axis position, for example the x of a mouse point mapped to the
            view (``plot.plotItem.vb.mapSceneToView(pos).x()``).

        Returns
        -------
        datetime.datetime or None
            Datetime at *x*, or None for a position outside the calendar.
        """
        value = self.busday_map.from_busday(np.array([x]))[0]
        # NaT becomes None.
        result = value.astype("datetime64[us]").astype(object)
        return result

    def _set_offset(self, offset: str) -> None:
        """Show *offset* as the axis label, if it changed."""
        if offset == self.offset:
            return
        self.offset = offset
        if self.show_offset:
            self.setLabel(_title(self.title, offset) or _EMPTY)
