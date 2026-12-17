# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

from __future__ import annotations

import datetime as dt
import warnings
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import matplotlib.dates as mdates
import matplotlib.ticker as mticker
import numpy as np

from busdayaxis._core import BusdayMap, Ticks, business_mask, format_ticks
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
    """Return the ``_bushours`` dict from *axis*.

    Raise if *axis* is a real axis without a busday scale.

    Matplotlib's ``_DummyAxis`` (used internally before a locator is attached)
    does not have ``get_scale``, so it passes through silently with the default.
    A real ``Axis`` that lacks ``_bushours`` has a non-busday scale — raise.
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
    """Accept the v0.2.1 call form ``HourLocator(True)``.

    Up to v0.2.1 the wrappers took ``keep_midnight_ticks`` as their first
    positional argument. No Matplotlib locator takes a bool there, so a leading
    bool is still read as ``keep_midnight_ticks`` (with a deprecation warning)
    and anything else is forwarded to the Matplotlib locator.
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
    """Tick locator that filters out ticks outside business hours and business days.

    Wraps any Matplotlib date locator and discards ticks that fall on
    non-business days or outside the active session defined by ``bushours``.

    The locator reads the business-hours and weekmask configuration from the
    axis automatically (set by ``BusdayScale``), so it stays in sync with the
    scale without any extra configuration.

    The ``"busday"`` scale is registered automatically on ``import busdayaxis``.
    ``BusdayLocator`` is set automatically when you call ``ax.set_xscale("busday")``.

    Parameters
    ----------
    base_locator : matplotlib.dates.DateLocator, optional
        The underlying datetime locator that proposes tick candidates.
        If None, falls back to ``AutoDateLocator``. Its timezone is set to UTC
        because the busday scale treats datetimes as naive wall-clock time;
        ``rcParams["timezone"]`` and a ``tz=`` argument have no effect.
    keep_midnight_ticks : bool or None, optional
        Controls whether ticks at midnight (00:00) on business days are kept
        even when they fall outside ``bushours``. When ``None`` (default), this
        is determined automatically: midnight ticks are kept for
        daily-granularity locators (e.g. ``DayLocator``) so that day labels
        remain properly aligned, and suppressed for finer locators (e.g.
        ``HourLocator``) where they would appear outside the visible session.

    Examples
    --------
    Hourly ticks during business hours (9–17)::

        ax.set_xscale("busday", bushours=(9, 17))
        ax.xaxis.set_major_locator(
            BusdayLocator(mdates.HourLocator())
        )

    Daily ticks on business days only::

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
        self, ticks: NDArray[np.float64] | Sequence[float]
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
        # Data mode of the scale: no ticks inside a data gap.
        busday_map = getattr(getattr(self.axis, "_scale", None), "_map", None)
        if busday_map is not None:
            kept = busday_map.snap_to_data(kept, day_level=keep_midnight_ticks)
        return datetime64_to_num(kept).tolist()

    def __call__(self) -> Sequence[float]:
        return self._filter_ticks(self.base_locator())

    def set_tzinfo(self, tz: dt.tzinfo | None) -> None:
        self.base_locator.set_tzinfo(tz)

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
        return self._filter_ticks(self.base_locator.tick_values(vmin, vmax))


class AutoDateLocator(BusdayLocator):
    def __init__(
        self,
        *args: Any,
        keep_midnight_ticks: bool | None = None,
        **kwargs: Any,
    ) -> None:
        """Business-day-aware wrapper around `matplotlib.dates.AutoDateLocator`.

        All other arguments are forwarded to `~matplotlib.dates.AutoDateLocator`.
        """
        args, keep_midnight_ticks = _legacy_keep_midnight_ticks(
            args, keep_midnight_ticks
        )
        super().__init__(
            mdates.AutoDateLocator(*args, **kwargs),
            keep_midnight_ticks=keep_midnight_ticks,
        )

    def _filter_ticks(
        self, ticks: NDArray[np.float64] | Sequence[float]
    ) -> Sequence[float]:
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
    def __init__(
        self,
        *args: Any,
        keep_midnight_ticks: bool | None = None,
        **kwargs: Any,
    ) -> None:
        """Business-day-aware wrapper around `matplotlib.dates.WeekdayLocator`.

        Places ticks on specified weekdays, then discards any that fall on
        non-business days (e.g. public holidays). Midnight ticks are always kept
        because weekday ticks are placed at day boundaries.

        All other arguments are forwarded to `~matplotlib.dates.WeekdayLocator`.
        """
        args, keep_midnight_ticks = _legacy_keep_midnight_ticks(
            args, keep_midnight_ticks
        )
        super().__init__(
            mdates.WeekdayLocator(*args, **kwargs),
            keep_midnight_ticks=keep_midnight_ticks,
        )


class DayLocator(BusdayLocator):
    def __init__(
        self,
        *args: Any,
        keep_midnight_ticks: bool | None = None,
        **kwargs: Any,
    ) -> None:
        """Business-day-aware wrapper around `matplotlib.dates.DayLocator`.

        Places one tick per day (or every *interval* days), then discards any that
        fall on non-business days. Midnight ticks are always kept because daily
        ticks are placed at day boundaries.

        All other arguments are forwarded to `~matplotlib.dates.DayLocator`.
        """
        args, keep_midnight_ticks = _legacy_keep_midnight_ticks(
            args, keep_midnight_ticks
        )
        super().__init__(
            mdates.DayLocator(*args, **kwargs), keep_midnight_ticks=keep_midnight_ticks
        )


class HourLocator(BusdayLocator):
    def __init__(
        self,
        *args: Any,
        keep_midnight_ticks: bool | None = None,
        **kwargs: Any,
    ) -> None:
        """Business-day-aware wrapper around `matplotlib.dates.HourLocator`.

        Places ticks at the specified hours, then discards any that fall outside
        business days or business hours. Midnight ticks are not kept by default
        because hourly ticks are sub-daily.

        All other arguments are forwarded to `~matplotlib.dates.HourLocator`.
        """
        args, keep_midnight_ticks = _legacy_keep_midnight_ticks(
            args, keep_midnight_ticks
        )
        super().__init__(
            mdates.HourLocator(*args, **kwargs), keep_midnight_ticks=keep_midnight_ticks
        )


class MinuteLocator(BusdayLocator):
    def __init__(
        self,
        *args: Any,
        keep_midnight_ticks: bool | None = None,
        **kwargs: Any,
    ) -> None:
        """Business-day-aware wrapper around `matplotlib.dates.MinuteLocator`.

        Places ticks at the specified minutes, then discards any that fall outside
        business days or business hours. Midnight ticks are not kept by default
        because minute-level ticks are sub-daily.

        All other arguments are forwarded to `~matplotlib.dates.MinuteLocator`.
        """
        args, keep_midnight_ticks = _legacy_keep_midnight_ticks(
            args, keep_midnight_ticks
        )
        super().__init__(
            mdates.MinuteLocator(*args, **kwargs),
            keep_midnight_ticks=keep_midnight_ticks,
        )


class SecondLocator(BusdayLocator):
    def __init__(
        self,
        *args: Any,
        keep_midnight_ticks: bool | None = None,
        **kwargs: Any,
    ) -> None:
        """Business-day-aware wrapper around `matplotlib.dates.SecondLocator`.

        Places ticks at the specified seconds, then discards any that fall outside
        business days or business hours. Midnight ticks are not kept by default
        because second-level ticks are sub-daily.

        All other arguments are forwarded to `~matplotlib.dates.SecondLocator`.
        """
        args, keep_midnight_ticks = _legacy_keep_midnight_ticks(
            args, keep_midnight_ticks
        )
        super().__init__(
            mdates.SecondLocator(*args, **kwargs),
            keep_midnight_ticks=keep_midnight_ticks,
        )


class MicrosecondLocator(BusdayLocator):
    def __init__(
        self,
        *args: Any,
        keep_midnight_ticks: bool | None = None,
        **kwargs: Any,
    ) -> None:
        """Business-day-aware wrapper around `matplotlib.dates.MicrosecondLocator`.

        Places ticks at the specified microseconds, then discards any that fall
        outside business days or business hours. Midnight ticks are not kept by
        default because microsecond-level ticks are sub-daily.

        All other arguments are forwarded to `~matplotlib.dates.MicrosecondLocator`.
        """
        args, keep_midnight_ticks = _legacy_keep_midnight_ticks(
            args, keep_midnight_ticks
        )
        super().__init__(
            mdates.MicrosecondLocator(*args, **kwargs),
            keep_midnight_ticks=keep_midnight_ticks,
        )


class MidBusdayLocator(mdates.DateLocator):
    """Places one tick at the midpoint of the business hours for each business day.

    Useful for centering day labels within each session, even when business
    hours vary by weekday or differ from the standard 9–17 window.

    Examples
    --------
    Center day labels as minor ticks::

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
        weekday = (busdays.view("int64") + 3) % 7  # epoch (1970-01-01) was Thursday = 3

        # Midpoint between the first interval's start and the last interval's end
        _starts = np.array(
            [bushours_dict[i][0][0] if bushours_dict[i] else 12.0 for i in range(7)]
        )
        _ends = np.array(
            [bushours_dict[i][-1][1] if bushours_dict[i] else 12.0 for i in range(7)]
        )
        mid_fracs = (_starts[weekday] + _ends[weekday]) / 2 / 24

        busday_nums = datetime64_to_num(busdays)

        return np.asarray(busday_nums + mid_fracs, dtype=float).tolist()


def _busday_map(axis: AxisLike) -> BusdayMap:
    """Return the `BusdayMap` of the busday scale on *axis*."""
    busday_map = getattr(getattr(axis, "_scale", None), "_map", None)
    if busday_map is None:
        raise ValueError(
            "BusdayAutoLocator requires a 'busday' scale axis. "
            "Call ax.set_xscale('busday', ...) before drawing."
        )
    return busday_map


class BusdayAutoLocator(mticker.Locator):
    """Tick locator from the neutral core: `BusdayMap.ticks`.

    Works as Matplotlib's ``AutoDateLocator`` does, but measures the view in
    business time and places ticks on business time only, so that plotly and
    other libraries can get the same ticks from the same `BusdayMap`. Pair
    it with `BusdayConciseFormatter`.

    Parameters
    ----------
    freq : str or None, optional
        Tick frequency, for example ``"2h"``, ``"D"`` or ``"MS"``; see
        `BusdayMap.ticks`. ``None``: chosen from the view.
    minticks : int, optional
        Fewest ticks for the automatic frequency.
    maxticks : int or None, optional
        Most ticks for the automatic interval.

    Examples
    --------
    ```python
    ax.set_xscale("busday", bushours=(9, 17))
    ax.xaxis.set_major_locator(busdayaxis.BusdayAutoLocator())
    ax.xaxis.set_major_formatter(busdayaxis.BusdayConciseFormatter())
    ```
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
        ticks = _busday_map(self.axis).ticks(
            lo,
            hi,
            freq=self._freq,
            minticks=self._minticks,
            maxticks=self._maxticks,
        )
        self.last_ticks = ticks
        return datetime64_to_num(ticks.dates).tolist()


class BusdayConciseFormatter(mticker.Formatter):
    """Tick labels from the neutral core: concise, or one strftime format.

    Concise labels show only what changes over the ticks, with an offset text
    for the rest, as Matplotlib's ``ConciseDateFormatter`` does; on a busday
    axis the first tick of a new day or month names it. Labels are the same
    as those `BusdayMap.ticks` gives other libraries.

    Parameters
    ----------
    fmt : str or None, optional
        strftime format for every label. ``None``: concise labels.
    """

    def __init__(self, fmt: str | None = None) -> None:
        self._fmt = fmt
        self._offset = ""

    def __call__(self, x: float, pos: int | None = None) -> str:
        date = num_to_datetime64([x])
        return format_ticks(date, self._fmt or "%Y-%m-%d %H:%M")[0][0]

    def format_ticks(self, values: Sequence[float]) -> list[str]:
        dates = num_to_datetime64(values)
        get_locator = getattr(self.axis, "get_major_locator", None)
        last = getattr(get_locator(), "last_ticks", None) if get_locator else None
        # The locator's own labels know which ticks open a day or month.
        if self._fmt is None and last is not None and np.array_equal(last.dates, dates):
            self._offset = last.offset
            return list(last.labels)
        labels, self._offset = format_ticks(dates, self._fmt)
        return labels

    def get_offset(self) -> str:
        return self._offset

    def format_data_short(self, value: float) -> str:
        return format_ticks(num_to_datetime64([value]), "%Y-%m-%d %H:%M:%S")[0][0]
