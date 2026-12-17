# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Busday axis for pyqtgraph, with ticks that follow pan and zoom.

Plot ``BusdayMap.to_busday(dates)`` as x and give the plot a `BusdayAxisItem`.
Importing this module imports pyqtgraph.
"""

from __future__ import annotations

import datetime as dt
from typing import Any

import numpy as np
import pyqtgraph as pg

from busdayaxis._core import BusdayMap, format_ticks

__all__ = ["BusdayAxisItem"]

# The calendar of BusdayMap covers 1678 to 2261; a view beyond is clipped.
_FIRST_DAY = np.datetime64("1678-01-02", "us")
_LAST_DAY = np.datetime64("2261-12-31", "us")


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
        strftime format for every tick label. If None, concise labels.
    label_spacing : float, optional
        Space per tick label, in pixels. The axis length divided by it is the
        maximum number of ticks. Not used if *freq* is given.
    show_offset : bool, optional
        If True, the axis label shows the offset text: the year or date that
        the tick labels leave out. If False, the axis label is left as it is.
    **kwargs
        Passed to ``pyqtgraph.AxisItem``.

    Raises
    ------
    ValueError
        If *label_spacing* is not positive.

    Examples
    --------
    ```python
    import pyqtgraph as pg

    import busdayaxis
    from busdayaxis.pyqtgraph import BusdayAxisItem

    bmap = busdayaxis.BusdayMap(bushours=(9, 17))
    plot = pg.PlotWidget(axisItems={"bottom": BusdayAxisItem(bmap)})
    plot.plot(bmap.to_busday(dates), prices)
    ```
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
        #: The offset text of the last ticks; empty if the labels say it all.
        self.offset = ""
        self._labels: dict[float, str] = {}
        self._limits = busday_map.to_busday(np.array([_FIRST_DAY, _LAST_DAY]))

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
        start, end = self.busday_map.from_busday(np.array([lo, hi]))
        most = max(2, int(size // self.label_spacing))
        ticks = self.busday_map.ticks(
            start,
            end,
            freq=self.freq,
            fmt=self.fmt,
            minticks=min(5, most),
            maxticks=most,
        )
        positions = ticks.positions.tolist()
        self._labels = dict(zip(positions, ticks.labels, strict=True))
        self._set_offset(ticks.offset)
        if not positions:
            return []
        spacing = (
            float(np.median(np.diff(positions))) if len(positions) > 1 else hi - lo
        )
        return [(spacing, positions)]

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
            if offset:
                self.setLabel(offset)
            else:
                self.showLabel(False)
