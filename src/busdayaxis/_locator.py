# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

from __future__ import annotations

import datetime as dt
import warnings
from collections.abc import Sequence
from typing import TYPE_CHECKING

import matplotlib.dates as mdates
import numpy as np

from busdayaxis._dates import datetime64_to_num, intraday_fraction, num_to_datetime64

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
    """Return the ``_bushours`` dict from *axis*, raising if it is a real axis
    without a busday scale.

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

        days = dts.astype("datetime64[D]")

        busday_kwargs = getattr(self.axis, "_busday_kwargs", {})
        busday_mask = np.is_busday(days, **busday_kwargs)

        weekday = (days.view("int64") + 3) % 7  # epoch (1970-01-01) was Thursday = 3
        frac = intraday_fraction(dts)

        bushours_dict = _require_bushours(self.axis)

        within_hours = np.zeros(len(ticks_arr), dtype=bool)
        for wd in range(7):
            wd_mask = weekday == wd
            if not np.any(wd_mask):
                continue
            for s, e in bushours_dict[wd]:
                s_f, e_f = s / 24.0, e / 24.0
                within_hours[wd_mask] |= (frac[wd_mask] >= s_f) & (frac[wd_mask] < e_f)
        if self._keep_midnight_ticks is None:
            # allow midnight ticks through so daily-granularity ticks (placed at 00:00
            # by AutoDateLocator) are not filtered by the business-hours check
            keep_midnight_ticks = self.base_locator._get_unit() >= 1
        else:
            keep_midnight_ticks = self._keep_midnight_ticks

        if keep_midnight_ticks:
            day_start = frac < 1e-9
            bushour_mask = within_hours | day_start
        else:
            bushour_mask = within_hours

        kept = ticks_arr[busday_mask & bushour_mask]
        # Data mode of the scale: no ticks inside a data gap.
        snap = getattr(getattr(self.axis, "_scale", None), "_snap_to_data", None)
        if snap is not None:
            kept = snap(kept, keep_day_ticks=keep_midnight_ticks)
        return kept.tolist()

    def __call__(self) -> Sequence[float]:
        return self._filter_ticks(self.base_locator())

    def set_tzinfo(self, tz: dt.tzinfo | None) -> None:
        self.base_locator.set_tzinfo(tz)

    def datalim_to_dt(self) -> tuple[dt.datetime, dt.datetime]:
        return self.base_locator.datalim_to_dt()

    def viewlim_to_dt(self) -> tuple[dt.datetime, dt.datetime]:
        return self.base_locator.viewlim_to_dt()

    def _get_unit(self):
        return self.base_locator._get_unit()

    def _get_interval(self):
        return self.base_locator._get_interval()

    def nonsingular(self, vmin, vmax):
        return self.base_locator.nonsingular(vmin, vmax)

    def tick_values(self, vmin: float, vmax: float) -> Sequence[float]:
        return self._filter_ticks(self.base_locator.tick_values(vmin, vmax))


class AutoDateLocator(BusdayLocator):
    def __init__(
        self, *args, keep_midnight_ticks: bool | None = None, **kwargs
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


class WeekdayLocator(BusdayLocator):
    def __init__(
        self, *args, keep_midnight_ticks: bool | None = None, **kwargs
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
        self, *args, keep_midnight_ticks: bool | None = None, **kwargs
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
        self, *args, keep_midnight_ticks: bool | None = None, **kwargs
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
        self, *args, keep_midnight_ticks: bool | None = None, **kwargs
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
        self, *args, keep_midnight_ticks: bool | None = None, **kwargs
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
        self, *args, keep_midnight_ticks: bool | None = None, **kwargs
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
