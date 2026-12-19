# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Tick locators and the tick formatter for the ``"busday"`` scale."""

from __future__ import annotations

import datetime as dt
import warnings
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import matplotlib.dates as mdates
import matplotlib.ticker as mticker
import numpy as np

from busdayaxis._core import (
    BusdayMap,
    Ticks,
    _TooManyTicksError,
    _weekday_from_days,
    business_mask,
    format_ticks,
)
from busdayaxis._dates import datetime64_to_num, num_to_datetime64

if TYPE_CHECKING:
    from matplotlib.axis import Axis
    from matplotlib.projections.polar import _AxisWrapper
    from matplotlib.ticker import _DummyAxis
    from numpy.typing import NDArray

    AxisLike = Axis | _DummyAxis | _AxisWrapper | None

_DEFAULT_BUSHOURS: dict[int, list[tuple[float, float]]] = {
    i: [(0.0, 24.0)] for i in range(7)
}


def _require_bushours(axis: AxisLike) -> dict[int, list[tuple[float, float]]]:
    """Return the ``_bushours`` dict of *axis*.

    Raise if *axis* is a real axis without the busday scale. Matplotlib's
    ``_DummyAxis`` (used before a locator has an axis) has no ``get_scale``,
    so it gets the default. A real ``Axis`` without ``_bushours`` has
    another scale.
    """
    is_real_axis = axis is not None and hasattr(axis, "get_scale")
    if is_real_axis and not hasattr(axis, "_bushours"):
        raise ValueError(
            "BusdayLocator requires a 'busday' scale axis. "
            "Call ax.set_xscale('busday', ...) before setting the locator."
        )
    return getattr(axis, "_bushours", _DEFAULT_BUSHOURS)


def _legacy_keep_midnight_ticks(
    args: tuple, keep_midnight_ticks: bool | None
) -> tuple[tuple, bool | None]:
    """Accept the call form ``HourLocator(True)`` of v0.2.1 and earlier.

    No Matplotlib locator takes a bool as its first argument, so a leading
    bool is read as ``keep_midnight_ticks``, with a deprecation warning.
    Other arguments go to the Matplotlib locator.
    """
    if not args or not isinstance(args[0], (bool, np.bool_)):
        return args, keep_midnight_ticks
    if keep_midnight_ticks is not None:
        raise TypeError("keep_midnight_ticks given both positionally and by keyword")
    warnings.warn(
        "Passing keep_midnight_ticks positionally is deprecated; "
        f"use keep_midnight_ticks={bool(args[0])} instead.",
        DeprecationWarning,
        stacklevel=3,
    )
    return args[1:], bool(args[0])


class BusdayLocator(mdates.DateLocator):
    """Tick locator that drops ticks outside business days and hours.

    Wrap a Matplotlib date locator and drop its ticks on non-business days
    and outside *bushours*. A session close (17:00 for ``(9, 17)``) shares
    its axis position with the next open, so it gets a tick only at the
    right edge of the view, where no open follows. In data mode, ticks
    inside a data gap are dropped or move to the next data point. The
    locator reads *bushours* and the business days from the scale.

    The scale's default locator is `BusdayAutoLocator`; set a
    `BusdayLocator` to choose the ticks yourself. The axis must use the
    ``"busday"`` scale; otherwise the locator raises a ValueError when it
    makes ticks.

    Parameters
    ----------
    base_locator : matplotlib.dates.DateLocator or None, optional
        Locator that proposes the ticks. If None, a
        `matplotlib.dates.AutoDateLocator`. Its time zone is set to UTC,
        because the busday scale reads datetimes as naive wall-clock time;
        ``rcParams["timezone"]``, a ``tz=`` argument of *base_locator* and
        `set_tzinfo` have no effect.
    *args : bool or None
        Deprecated: *keep_midnight_ticks* by position, as in v0.2.1. A
        `DeprecationWarning` is issued.
    keep_midnight_ticks : bool or None, optional
        If True, keep ticks at 00:00 on business days, also outside
        *bushours*. If None, keep them for locators that step in days or
        longer, so that day labels stay aligned, and drop them for finer
        locators.

    Examples
    --------
    Hourly ticks during business hours (9–17):

    .. code-block:: python

        ax.set_xscale("busday", bushours=(9, 17))
        ax.xaxis.set_major_locator(
            BusdayLocator(mdates.HourLocator())
        )

    Daily ticks on business days only:

    .. code-block:: python

        ax.xaxis.set_major_locator(BusdayLocator(mdates.DayLocator()))
    """

    def __init__(
        self,
        base_locator: mdates.DateLocator | None = None,
        *args: bool | None,
        keep_midnight_ticks: bool | None = None,
    ) -> None:
        if args:
            # v0.2.1 accepted BusdayLocator(base_locator, keep_midnight_ticks).
            if len(args) > 1 or keep_midnight_ticks is not None:
                raise TypeError(
                    "BusdayLocator takes base_locator and keep_midnight_ticks only"
                )
            warnings.warn(
                "Passing keep_midnight_ticks positionally is deprecated; "
                f"use keep_midnight_ticks={args[0]} instead.",
                DeprecationWarning,
                stacklevel=2,
            )
            keep_midnight_ticks = args[0]
        self.base_locator = base_locator or mdates.AutoDateLocator()
        # The busday scale treats datetimes as naive wall-clock time (stored by
        # Matplotlib as UTC), so candidates must be generated in UTC rather
        # than in rcParams["timezone"].
        self.base_locator.set_tzinfo(dt.timezone.utc)
        self._keep_midnight_ticks = keep_midnight_ticks

    def set_axis(self, axis: AxisLike) -> None:
        super().set_axis(axis)
        self.base_locator.set_axis(axis)

    def _filter_ticks(
        self, ticks: NDArray[np.float64] | Sequence[float], vmax: float | None = None
    ) -> Sequence[float]:
        ticks_arr = np.asarray(ticks, dtype=float)
        if len(ticks_arr) == 0:
            return []

        dts = num_to_datetime64(ticks_arr)
        busday_kwargs = getattr(self.axis, "_busday_kwargs", {})
        bushours_dict = _require_bushours(self.axis)
        if self._keep_midnight_ticks is None:
            # allow midnight ticks through so daily-granularity ticks (placed at 00:00
            # by AutoDateLocator) are not filtered by the business-hours check
            keep_midnight_ticks = self.base_locator._get_unit() >= 1
        else:
            keep_midnight_ticks = self._keep_midnight_ticks

        mask = business_mask(
            dts, bushours_dict, busday_kwargs, keep_midnight=keep_midnight_ticks
        )
        kept = dts[mask]
        busday_map = _scale_map(self.axis)
        if busday_map is not None and vmax is not None:
            kept = _add_close_at_edge(
                busday_map, dts[~mask], kept, vmax, bushours_dict, busday_kwargs
            )
        # Data mode of the scale: no ticks inside a data gap.
        if busday_map is not None:
            kept = busday_map._snap_to_data(kept, day_level=keep_midnight_ticks)
        return datetime64_to_num(kept).tolist()

    def __call__(self) -> Sequence[float]:
        vmax = None if self.axis is None else max(self.axis.get_view_interval())
        return self._filter_ticks(self.base_locator(), vmax)

    def set_tzinfo(self, tz: dt.tzinfo | None) -> None:
        """Keep the locator in wall-clock time; a time zone has no effect.

        The busday scale reads datetimes as naive wall-clock time, so the
        base locator makes its ticks in UTC. A time zone here would shift
        the ticks away from the business hours on the axis.

        Parameters
        ----------
        tz : datetime.tzinfo or None
            Ignored. If not None or UTC, a `UserWarning` is issued.
        """
        if tz is not None and tz is not dt.timezone.utc and str(tz) != "UTC":
            warnings.warn(
                "set_tzinfo has no effect on a busday locator: the busday scale "
                "reads dates as wall-clock time. For local business hours, "
                "convert the dates to the market's time zone and remove the "
                "time zone before you plot (tz_convert(...).tz_localize(None)).",
                UserWarning,
                stacklevel=2,
            )
        self.base_locator.set_tzinfo(dt.timezone.utc)

    def datalim_to_dt(self) -> tuple[dt.datetime, dt.datetime]:
        return self.base_locator.datalim_to_dt()

    def viewlim_to_dt(self) -> tuple[dt.datetime, dt.datetime]:
        return self.base_locator.viewlim_to_dt()

    def _get_unit(self) -> float:
        return self.base_locator._get_unit()

    def _get_interval(self) -> int:
        return self.base_locator._get_interval()

    def nonsingular(self, vmin: float, vmax: float) -> tuple[float, float]:
        return self.base_locator.nonsingular(vmin, vmax)

    def tick_values(self, vmin: float, vmax: float) -> Sequence[float]:
        return self._filter_ticks(
            self.base_locator.tick_values(vmin, vmax), max(vmin, vmax)
        )


class AutoDateLocator(BusdayLocator):
    """Business-day-aware `matplotlib.dates.AutoDateLocator`.

    Drop the ticks of `matplotlib.dates.AutoDateLocator` that fall
    outside business days or business hours. Ticks a week or more apart
    (days 1, 8, 15, 22; month starts) at 00:00 on an off-day move to the
    next business day instead.

    Parameters
    ----------
    *args, **kwargs
        Passed to `matplotlib.dates.AutoDateLocator`.
    keep_midnight_ticks : bool or None, optional
        If True, keep ticks at 00:00 on business days, also outside
        *bushours*. If None, keep them for locators that step in days or
        longer, so that day labels stay aligned, and drop them for finer
        locators.
    """

    def __init__(
        self,
        *args: Any,
        keep_midnight_ticks: bool | None = None,
        **kwargs: Any,
    ) -> None:
        args, keep_midnight_ticks = _legacy_keep_midnight_ticks(
            args, keep_midnight_ticks
        )
        super().__init__(
            mdates.AutoDateLocator(*args, **kwargs),
            keep_midnight_ticks=keep_midnight_ticks,
        )

    def _filter_ticks(
        self, ticks: NDArray[np.float64] | Sequence[float], vmax: float | None = None
    ) -> Sequence[float]:
        # vmax is not passed on: this locator picks its own hours, so it
        # adds no close at the edge (only locators with named hours do).
        ticks_arr = np.asarray(ticks, dtype=float)
        # Ticks a week or more apart (days 1, 8, 15, 22; month starts) that
        # fall on an off-day move to the next business day: dropped, they
        # can leave whole months without a tick.
        if len(ticks_arr) > 1 and np.median(np.diff(ticks_arr)) >= 7:
            ticks_arr = self._roll_to_busday(ticks_arr)
        return super()._filter_ticks(ticks_arr)

    def _roll_to_busday(self, ticks: NDArray[np.float64]) -> NDArray[np.float64]:
        dts = num_to_datetime64(ticks)
        days = dts.astype("datetime64[D]")
        busday_kwargs = getattr(self.axis, "_busday_kwargs", {})
        rolled = np.busday_offset(days, 0, roll="forward", **busday_kwargs)
        at_midnight = dts == days.astype(dts.dtype)
        dts = np.where(at_midnight, rolled.astype(dts.dtype), dts)
        return np.unique(datetime64_to_num(dts))


class WeekdayLocator(BusdayLocator):
    """Business-day-aware `matplotlib.dates.WeekdayLocator`.

    Place ticks on the given weekdays, then drop those on non-business
    days (for example public holidays). If *keep_midnight_ticks* is None,
    ticks at 00:00 stay, because weekday ticks fall on day boundaries.

    Parameters
    ----------
    *args, **kwargs
        Passed to `matplotlib.dates.WeekdayLocator`.
    keep_midnight_ticks : bool or None, optional
        If True, keep ticks at 00:00 on business days, also outside
        *bushours*. If None, keep them for locators that step in days or
        longer, so that day labels stay aligned, and drop them for finer
        locators.
    """

    def __init__(
        self,
        *args: Any,
        keep_midnight_ticks: bool | None = None,
        **kwargs: Any,
    ) -> None:
        args, keep_midnight_ticks = _legacy_keep_midnight_ticks(
            args, keep_midnight_ticks
        )
        super().__init__(
            mdates.WeekdayLocator(*args, **kwargs),
            keep_midnight_ticks=keep_midnight_ticks,
        )


class DayLocator(BusdayLocator):
    """Business-day-aware `matplotlib.dates.DayLocator`.

    Place one tick per day (or every *interval* days), then drop those
    on non-business days. If *keep_midnight_ticks* is None, ticks at 00:00
    stay, because daily ticks fall on day boundaries.

    Parameters
    ----------
    *args, **kwargs
        Passed to `matplotlib.dates.DayLocator`.
    keep_midnight_ticks : bool or None, optional
        If True, keep ticks at 00:00 on business days, also outside
        *bushours*. If None, keep them for locators that step in days or
        longer, so that day labels stay aligned, and drop them for finer
        locators.
    """

    def __init__(
        self,
        *args: Any,
        keep_midnight_ticks: bool | None = None,
        **kwargs: Any,
    ) -> None:
        args, keep_midnight_ticks = _legacy_keep_midnight_ticks(
            args, keep_midnight_ticks
        )
        super().__init__(
            mdates.DayLocator(*args, **kwargs), keep_midnight_ticks=keep_midnight_ticks
        )


class HourLocator(BusdayLocator):
    """Business-day-aware `matplotlib.dates.HourLocator`.

    Place ticks at the given hours, then drop those outside business
    days or business hours. If *keep_midnight_ticks* is None, ticks at
    00:00 are dropped, because the ticks step in less than a day.

    Parameters
    ----------
    *args, **kwargs
        Passed to `matplotlib.dates.HourLocator`.
    keep_midnight_ticks : bool or None, optional
        If True, keep ticks at 00:00 on business days, also outside
        *bushours*. If None, keep them for locators that step in days or
        longer, so that day labels stay aligned, and drop them for finer
        locators.
    """

    def __init__(
        self,
        *args: Any,
        keep_midnight_ticks: bool | None = None,
        **kwargs: Any,
    ) -> None:
        args, keep_midnight_ticks = _legacy_keep_midnight_ticks(
            args, keep_midnight_ticks
        )
        super().__init__(
            mdates.HourLocator(*args, **kwargs), keep_midnight_ticks=keep_midnight_ticks
        )


class MinuteLocator(BusdayLocator):
    """Business-day-aware `matplotlib.dates.MinuteLocator`.

    Place ticks at the given minutes, then drop those outside business
    days or business hours. If *keep_midnight_ticks* is None, ticks at
    00:00 are dropped, because the ticks step in less than a day.

    Parameters
    ----------
    *args, **kwargs
        Passed to `matplotlib.dates.MinuteLocator`.
    keep_midnight_ticks : bool or None, optional
        If True, keep ticks at 00:00 on business days, also outside
        *bushours*. If None, keep them for locators that step in days or
        longer, so that day labels stay aligned, and drop them for finer
        locators.
    """

    def __init__(
        self,
        *args: Any,
        keep_midnight_ticks: bool | None = None,
        **kwargs: Any,
    ) -> None:
        args, keep_midnight_ticks = _legacy_keep_midnight_ticks(
            args, keep_midnight_ticks
        )
        super().__init__(
            mdates.MinuteLocator(*args, **kwargs),
            keep_midnight_ticks=keep_midnight_ticks,
        )


class SecondLocator(BusdayLocator):
    """Business-day-aware `matplotlib.dates.SecondLocator`.

    Place ticks at the given seconds, then drop those outside business
    days or business hours. If *keep_midnight_ticks* is None, ticks at
    00:00 are dropped, because the ticks step in less than a day.

    Parameters
    ----------
    *args, **kwargs
        Passed to `matplotlib.dates.SecondLocator`.
    keep_midnight_ticks : bool or None, optional
        If True, keep ticks at 00:00 on business days, also outside
        *bushours*. If None, keep them for locators that step in days or
        longer, so that day labels stay aligned, and drop them for finer
        locators.
    """

    def __init__(
        self,
        *args: Any,
        keep_midnight_ticks: bool | None = None,
        **kwargs: Any,
    ) -> None:
        args, keep_midnight_ticks = _legacy_keep_midnight_ticks(
            args, keep_midnight_ticks
        )
        super().__init__(
            mdates.SecondLocator(*args, **kwargs),
            keep_midnight_ticks=keep_midnight_ticks,
        )


class MicrosecondLocator(BusdayLocator):
    """Business-day-aware `matplotlib.dates.MicrosecondLocator`.

    Place ticks at the given microseconds, then drop those outside business
    days or business hours. If *keep_midnight_ticks* is None, ticks at
    00:00 are dropped, because the ticks step in less than a day.

    Parameters
    ----------
    *args, **kwargs
        Passed to `matplotlib.dates.MicrosecondLocator`.
    keep_midnight_ticks : bool or None, optional
        If True, keep ticks at 00:00 on business days, also outside
        *bushours*. If None, keep them for locators that step in days or
        longer, so that day labels stay aligned, and drop them for finer
        locators.
    """

    def __init__(
        self,
        *args: Any,
        keep_midnight_ticks: bool | None = None,
        **kwargs: Any,
    ) -> None:
        args, keep_midnight_ticks = _legacy_keep_midnight_ticks(
            args, keep_midnight_ticks
        )
        super().__init__(
            mdates.MicrosecondLocator(*args, **kwargs),
            keep_midnight_ticks=keep_midnight_ticks,
        )


class MidBusdayLocator(mdates.DateLocator):
    """Tick locator with one tick in the middle of each business day.

    The tick halves the day's width on the axis: it lies after half of the
    day's business hours, so a lunch break does not move it off centre. Use
    it to centre day labels in their session, also if the hours differ
    between weekdays. In data mode, a day without data gets no tick.

    Parameters
    ----------
    tz : str, datetime.tzinfo or None, optional
        Ignored. The parameter comes from `matplotlib.dates.DateLocator`;
        the busday scale reads datetimes as naive wall-clock time.

    Examples
    --------
    Centre day labels as minor ticks:

    .. code-block:: python

        ax.set_xscale("busday", bushours=(9, 17))
        ax.xaxis.set_minor_locator(busdayaxis.MidBusdayLocator())
        ax.xaxis.set_minor_formatter(mdates.DateFormatter("%a"))
    """

    def __call__(self) -> Sequence[float]:
        if self.axis is None:
            return []
        vmin, vmax = self.axis.get_view_interval()
        return self.tick_values(vmin, vmax)

    def tick_values(self, vmin: float, vmax: float) -> Sequence[float]:
        day_min, day_max = num_to_datetime64([vmin, vmax]).astype("datetime64[D]")

        days = np.arange(
            day_min, day_max + np.timedelta64(1, "D"), dtype="datetime64[D]"
        )

        busday_kwargs = getattr(self.axis, "_busday_kwargs", {})
        busdays = days[np.is_busday(days, **busday_kwargs)]

        if len(busdays) == 0:
            return []

        bushours_dict = _require_bushours(self.axis)
        busday_map = _scale_map(self.axis)
        if busday_map is None:  # no axis yet (Matplotlib's _DummyAxis)
            # dict[int, list] fits the Mapping[str | int, ...] parameter at run time.
            busday_map = BusdayMap(bushours=cast(Any, bushours_dict), **busday_kwargs)
        data = busday_map.data
        if data is not None:
            busdays = busdays[np.isin(busdays, data.astype("datetime64[D]"))]
        weekday = _weekday_from_days(busdays)
        # A closed weekday has no interval; np.is_busday has dropped it already.
        opens = np.array([d[0][0] if d else 0.0 for d in bushours_dict.values()])
        closes = np.array([d[-1][1] if d else 0.0 for d in bushours_dict.values()])
        hour = np.timedelta64(3_600_000_000, "us")
        start = busdays + (opens[weekday] * hour).astype("timedelta64[us]")
        end = busdays + (closes[weekday] * hour).astype("timedelta64[us]")
        middle = busday_map.from_busday(
            (busday_map.to_busday(start) + busday_map.to_busday(end)) / 2
        )
        # to the nearest second: float noise must not turn 13:00 into 12:59:59
        middle = (middle + np.timedelta64(500, "ms")).astype("datetime64[s]")
        return np.asarray(datetime64_to_num(middle), dtype=float).tolist()


def _add_close_at_edge(
    busday_map: BusdayMap,
    dropped: NDArray[np.datetime64],
    kept: NDArray[np.datetime64],
    vmax: float,
    bushours: dict[int, list[tuple[float, float]]],
    busday_kwargs: dict,
) -> NDArray[np.datetime64]:
    """Return *kept* plus the dropped session closes at the right edge of the view.

    A close shares its axis position with the next open, so it gets no tick
    where the next open is in view. At the right edge no open follows, so a
    tick there marks the end of the session. A close counts only if no kept
    tick has its position.
    """
    days = dropped.astype("datetime64[D]")
    on_busday = np.is_busday(days, **busday_kwargs)
    hours = (dropped - days) / np.timedelta64(1, "h")
    weekday = _weekday_from_days(days)
    is_close = np.array(
        [
            busday and any(abs(h - end) < 1e-9 and end < 24 for _, end in bushours[wd])
            for busday, h, wd in zip(on_busday, hours, weekday, strict=True)
        ],
        dtype=bool,
    )
    closes = dropped[is_close]
    if len(closes) == 0:
        return kept
    edge = busday_map.to_busday(num_to_datetime64([vmax]))[0]
    pos = busday_map.to_busday(closes)
    taken = busday_map.to_busday(kept) if len(kept) else np.array([])
    at_edge = pos >= edge - 1e-9
    free = ~np.isclose(pos[:, None], taken[None, :], rtol=0, atol=1e-9).any(axis=1)
    return np.sort(np.concatenate([kept, closes[at_edge & free]]))


def _scale_map(axis: AxisLike) -> BusdayMap | None:
    """Return the `BusdayMap` of the busday scale on *axis*, or None."""
    return getattr(getattr(axis, "_scale", None), "busday_map", None)


def _busday_map(axis: AxisLike) -> BusdayMap:
    """Return the `BusdayMap` of the busday scale on *axis*."""
    busday_map = _scale_map(axis)
    if busday_map is None:
        raise ValueError(
            "BusdayAutoLocator requires a 'busday' scale axis. "
            "Call ax.set_xscale('busday', ...) before drawing."
        )
    return busday_map


class BusdayAutoLocator(mticker.Locator):
    """Tick locator of the busday scale, from `BusdayMap.ticks`.

    Work as `matplotlib.dates.AutoDateLocator` does, but measure the view in
    business time and place ticks on business time only. Other plotting
    libraries get the same ticks from the same `BusdayMap`. It is the
    default locator of the busday scale; use it with `BusdayConciseFormatter`.

    Parameters
    ----------
    freq : str or None, optional
        Tick frequency, for example ``"2h"``, ``"D"`` or ``"MS"``; see
        `BusdayMap.ticks`. If None, chosen from the view, as
        `matplotlib.dates.AutoDateLocator` does.
    minticks : int, optional
        Fewest ticks for the automatic frequency. If above *maxticks*,
        *maxticks*.
    maxticks : int or None, optional
        Most ticks for the automatic frequency. If None, the most that
        `matplotlib.dates.AutoDateLocator` allows for each frequency (11 or
        12).

    Examples
    --------

    .. code-block:: python

        ax.set_xscale("busday", bushours=(9, 17))
        ax.xaxis.set_major_locator(busdayaxis.BusdayAutoLocator())
        ax.xaxis.set_major_formatter(busdayaxis.BusdayConciseFormatter())
    """

    def __init__(
        self, freq: str | None = None, minticks: int = 5, maxticks: int | None = None
    ) -> None:
        self._freq = freq
        self._minticks = minticks
        self._maxticks = maxticks
        self.last_ticks: Ticks | None = None

    def __call__(self) -> Sequence[float]:
        if self.axis is None:
            return []
        vmin, vmax = self.axis.get_view_interval()
        return self.tick_values(vmin, vmax)

    def tick_values(self, vmin: float, vmax: float) -> Sequence[float]:
        lo, hi = num_to_datetime64([vmin, vmax])
        if np.isnat(lo) or np.isnat(hi):
            return []
        busday_map = _busday_map(self.axis)
        try:
            ticks = busday_map.ticks(
                lo,
                hi,
                freq=self._freq,
                minticks=self._minticks,
                maxticks=self._maxticks,
            )
        except _TooManyTicksError:
            # Zoomed out too far for the user's freq: an error here would stop
            # the figure from drawing, so choose the frequency as by default.
            ticks = busday_map.ticks(
                lo, hi, minticks=self._minticks, maxticks=self._maxticks
            )
        self.last_ticks = ticks
        return datetime64_to_num(ticks.dates).tolist()


class BusdayConciseFormatter(mticker.Formatter):
    """Tick formatter of the busday scale: concise labels or one format.

    Concise labels show only the parts that change over the ticks, with an
    offset text for the rest, as `matplotlib.dates.ConciseDateFormatter`
    does. A month name stands only on a tick that opens the month (the first
    business day); another first tick of a month shows month and day.
    The labels are those that `BusdayMap.ticks` gives other libraries.

    Parameters
    ----------
    fmt : str or None, optional
        strftime format for every label. If None, concise labels, as
        `matplotlib.dates.ConciseDateFormatter` makes them.
    """

    def __init__(self, fmt: str | None = None) -> None:
        self._fmt = fmt
        self._offset = ""

    def __call__(self, x: float, pos: int | None = None) -> str:
        return _format_one(x, self._fmt or "%Y-%m-%d %H:%M")

    def format_ticks(self, values: Sequence[float]) -> list[str]:
        dates = num_to_datetime64(values)
        get_locator = getattr(self.axis, "get_major_locator", None)
        last = getattr(get_locator(), "last_ticks", None) if get_locator else None
        # The locator's own labels know which ticks open a day or month.
        if self._fmt is None and last is not None and np.array_equal(last.dates, dates):
            self._offset = last.offset
            return list(last.labels)
        # A NaN position (or one out of the datetime64 range) gets no label.
        valid = ~np.isnat(dates)
        if not valid.any():
            self._offset = ""
            return [""] * len(dates)
        labels, self._offset = format_ticks(dates[valid], self._fmt)
        if valid.all():
            return labels
        all_labels = np.full(len(dates), "", dtype=object)
        all_labels[valid] = labels
        return all_labels.tolist()

    def get_offset(self) -> str:
        return self._offset

    def format_data_short(self, value: float) -> str:
        return _format_one(value, "%Y-%m-%d %H:%M:%S")


def _format_one(x: float, fmt: str) -> str:
    """Return the label of position *x* in *fmt*, or "" if *x* is no date."""
    date = num_to_datetime64([x])
    if np.isnat(date[0]):
        return ""
    return format_ticks(date, fmt)[0][0]
