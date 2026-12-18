# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""The Matplotlib scale ``"busday"`` and its transforms."""

from __future__ import annotations

import datetime as dt
import functools
import warnings
from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, Protocol, cast

import matplotlib.axis as maxis
import matplotlib.dates as mdates
import matplotlib.scale as mscale
import matplotlib.transforms as mtransforms
import numpy as np

if TYPE_CHECKING:
    from matplotlib.axis import Axis
    from numpy.typing import ArrayLike

from busdayaxis import _data
from busdayaxis._core import (  # noqa: F401  (re-exported for the tests)
    TZ_WARNING,
    WEEKDAYS,
    WEEKDAYS_MAP,
    BusdayMap,
    HourValue,
    WeekdayKey,
    _build_weighted_calendar,
    _busday_float_to_datetime,
    _coerce_intervals,
    _datetime_to_busday_float,
    _is_single_interval,
    _normalize_bushours,
    _normalize_holidays,
    _to_hour_float,
    _total_durations,
    _weekday_from_days,
    split_busdaycal,
)
from busdayaxis._dates import datetime64_to_num, num_to_datetime64
from busdayaxis._locator import (
    BusdayAutoLocator,
    BusdayConciseFormatter,
    BusdayLocator,
)


def _accept_legacy_axis(init: Callable[..., None]) -> Callable[..., None]:
    """Let a scale ``__init__`` without an *axis* parameter accept one.

    Matplotlib >= 3.11 reads the constructor signature and calls the scale
    without *axis* if the parameter is absent; it emits a
    ``PendingDeprecationWarning`` if it is present. Older Matplotlib always
    passes *axis* positionally. The wrapper drops a leading ``Axis`` (or
    ``None``) argument, so both conventions work, and so do direct calls
    such as ``BusdayScale(ax.xaxis, ...)``. ``functools.wraps`` makes
    ``inspect.signature`` report the wrapped signature, without *axis*.
    """

    @functools.wraps(init)
    def wrapper(self: Any, *args: Any, **kwargs: Any) -> None:
        if args and (args[0] is None or isinstance(args[0], maxis.Axis)):
            args = args[1:]
        init(self, *args, **kwargs)

    return wrapper


#####################################################################
# Classes
#####################################################################


class _BusdayTransformBase(mtransforms.Transform):
    """Base of the forward and the inverse business-day transform."""

    input_dims = 1
    output_dims = 1
    is_separable = True

    def __init__(self, busday_map: BusdayMap) -> None:
        self._map = busday_map
        super().__init__()


class BusdayTransform(_BusdayTransformBase):
    """Transform from Matplotlib date numbers to business-time positions.

    A position is the business time since 1970-01-01 in units of 24
    business hours: with ``bushours=(9, 17)``, a business day is 1/3 wide.
    In data mode, gaps in the data shrink too.
    """

    def transform_non_affine(self, values: ArrayLike) -> ArrayLike:
        values = np.asarray(values, dtype=float)
        return self._map.to_busday(num_to_datetime64(values))

    def inverted(self) -> InvertedBusdayTransform:
        return InvertedBusdayTransform(self._map)


class InvertedBusdayTransform(_BusdayTransformBase):
    """Transform from business-time positions to Matplotlib date numbers.

    The forward transform maps times outside business hours to a session
    boundary, so the inverse returns that boundary, not the original time.
    """

    def transform_non_affine(self, values: ArrayLike) -> ArrayLike:
        return datetime64_to_num(self._map.from_busday(values))

    def inverted(self) -> BusdayTransform:
        return BusdayTransform(self._map)


PANDAS_PERIOD_WARNING = (
    "busdayaxis: pandas plotted this axis as periods, not dates, so the busday "
    "axis shows the wrong dates. Plot with x_compat=True, for example "
    "df.plot(x_compat=True)."
)


class BusdayScale(mscale.ScaleBase):
    """Matplotlib scale that collapses off-hours and non-business days.

    Map datetimes to business time. Days and hours outside the schedule
    take no space on the axis.

    ``import busdayaxis`` registers the scale as ``"busday"``. Pass the
    parameters below to ``ax.set_xscale("busday", ...)``. A leading
    ``matplotlib.axis.Axis`` argument, as in ``BusdayScale(ax.xaxis, ...)``,
    is accepted and ignored.

    Parameters
    ----------
    bushours : tuple, list of tuple or dict, optional
        Business hours: one ``(start, end)`` interval or a list of intervals
        for every day, or a dict from weekday to intervals. Gaps between
        intervals (for example a lunch break) take no space on the axis, as
        nights and weekends do.

        A start or end is an int or float (hours since midnight, ``9.5`` is
        09:30), an ISO time string such as ``"09:30"``, or a
        ``datetime.time``. A weekday key is an int ``0..6`` or a name
        ``"Mon"`` to ``"Sun"``.

        Two forms:

        - ``(start, end)`` or ``[(start, end), ...]``:
            The same sessions on every day. ``(start, end)`` is short for a
            list with one interval. Intervals must not overlap; their order
            does not matter. The weekmask still applies, so off-days
            (Saturday and Sunday by default) take no space.

            Example:

            .. code-block:: python

                bushours=(9, 17)                    # numeric hours
                bushours=("09:00", "17:00")         # ISO time strings
                bushours=(dt.time(9), dt.time(17))  # datetime.time objects

            Several intervals, to collapse a lunch break:

            .. code-block:: python

                bushours=[(9, 12), (13, 17)]

            To include weekends:

            .. code-block:: python

                bushours=(9, 17), weekmask="1111111"  # Mon–Sun

        - ``{weekday: (start, end) | [(start, end), ...]}``:
            One schedule per weekday. Each value is one ``(start, end)``
            tuple or a list of tuples. Weekdays not in the dict get:

            ====  ===  ===============
            Day   Key  Hours
            ====  ===  ===============
            Mon   0    ``[(0, 24)]``
            Tue   1    ``[(0, 24)]``
            Wed   2    ``[(0, 24)]``
            Thu   3    ``[(0, 24)]``
            Fri   4    ``[(0, 24)]``
            Sat   5    ``[]``
            Sun   6    ``[]``
            ====  ===  ===============

            If *weekmask* is None, the days with at least one interval are
            the business days. So ``{"Sun": (10, 18)}`` includes Sundays
            without a *weekmask*.

            Example:

            .. code-block:: python

                bushours={"Sun": (10, 18)}  # Sundays with custom hours, weekdays 00-24

            Lunch break on Monday, early Friday close:

            .. code-block:: python

                bushours={"Mon": [(9, 12), (13, 17)], "Fri": (9, 13)}

            FX trading hours:

            .. code-block:: python

                bushours={
                    "Sun": (22, 24),
                    # Monday - Thursday 00:00-24:00
                    "Fri": (0, 22),
                }

    weekmask : str, array-like or None, optional
        Which weekdays are business days, as for `numpy.is_busday`
        (``"1"`` on, ``"0"`` off). If None:

        - dict *bushours*: the days with at least one interval.
        - data mode: Monday to Friday, plus Saturday or Sunday if the data
          has points on it.
        - otherwise: ``"1111100"`` (Monday to Friday).

        A string of 7 characters (Monday first), three-letter day names
        separated by spaces, or any other form that `numpy.is_busday`
        accepts:

        .. code-block:: python

            weekmask="1111100"              # Mon–Fri
            weekmask="Mon Tue Wed Thu Fri"  # the same
            weekmask="Sun Mon Tue Wed Thu"  # Middle-Eastern work week
            weekmask="1111111"              # every day is a business day

    holidays : array-like or None, optional
        Dates that are not business days, whatever the *weekmask*. They
        take no space on the axis, as weekends do. ISO strings,
        ``datetime.date``, ``numpy.datetime64`` or ``pandas.Timestamp``.

        .. code-block:: python

            holidays=["2025-01-01", "2025-12-25"]

    busdaycal : numpy.busdaycalendar or None, optional
        Calendar of business days. If given, *weekmask* and *holidays* are
        ignored. Use it to share one calendar between several axes.

        *busdaycal* sets which days are business days only; *bushours* sets
        the hours. The two are independent.

        .. code-block:: python

            cal = np.busdaycalendar(weekmask="Mon Tue Wed Thu Fri",
                                    holidays=["2025-01-01"])
            ax.set_xscale("busday", busdaycal=cal)

    data : array-like, "auto" or None, optional
        Data mode: the data whose gaps the axis leaves out. A step between
        two neighbouring data points that is longer than *maxgap* is a gap.
        The axis shrinks a gap to the width of one typical step (the upper
        quartile of the steps). Ticks inside a gap are dropped or move to
        the next data point. Half a typical step next to each data point
        stays to scale, so a bar centred on a point keeps its shape. If
        None, no data mode.

        - Array-like of datetimes or Matplotlib date numbers: the data.
        - ``"auto"``: the x values of the artists on the Axes, and on Axes
          that share this axis, when the scale is set: lines, scatter
          points, filled areas, line collections and bars (by their centre).
          Set the scale after you plot. Data plotted later does not change
          the axis; set the scale again to update it.

        *bushours*, *weekmask*, *holidays* and *busdaycal* collapse their
        off-times first; the data mode then shrinks the gaps that remain.

        .. code-block:: python

            ax.plot(dates, values)
            ax.set_xscale("busday", data="auto")
            ax.set_xscale("busday", data=dates, spacing="equal")

    spacing : {"time", "equal"}, optional
        Width of a step between two data points in data mode.

        - ``"time"``: proportional to business time; a gap gets the width
          of one typical step.
        - ``"equal"``: the same width for every step, gaps included: one
          entry after the other, as on a discontinuous time axis.

    maxgap : float, datetime.timedelta, numpy.timedelta64 or None, optional
        Steps longer than *maxgap* are gaps in data mode. A float is in
        days. Measured in business time, after *bushours*, *weekmask*,
        *holidays* and *busdaycal* collapsed their off-times. If None, 1.5
        times the typical step (the upper quartile of the steps); if the
        steps are irregular (trades at random times), the limit is higher,
        so that their longer steps are not gaps.

    Raises
    ------
    ValueError
        If *bushours* has an interval outside 0 to 24, intervals that
        overlap, a weekday twice or no business hours in the whole week, if
        *data* is a string other than ``"auto"``, if *spacing*
        is not ``"time"`` or ``"equal"``, or if *maxgap* is not positive.

    Notes
    -----
    - **Clipping:** a time outside *bushours* maps to the position of the
      session boundary. With ``bushours=(9, 17)``, 08:30 and 09:00 map to
      the same position (the session open). With several intervals, a time
      in a gap (for example a lunch break) maps to the end of the interval
      before it. So the transform is not fully invertible: the inverse
      returns a time on a session boundary or inside a session.
    - **Time zones:** the scale reads naive datetimes as wall-clock time. It
      reads time-zone-aware datetimes in UTC, with a warning. For local
      business hours, convert to the market's time zone and remove the
      time zone before you plot:

      .. code-block:: python

          dates = dates_utc.tz_convert("America/New_York").tz_localize(None)

      ``rcParams["timezone"]`` does not change the scale or the busdayaxis
      locators. The default formatter labels in wall-clock time too; if you
      set your own date formatter, pass ``tz="UTC"`` so that the labels do
      not shift.
    - **Ticks and labels:** as on Matplotlib's own scales, ``set_xscale``
      sets the scale's default locator and formatter. Set your own after
      ``set_xscale``; a formatter set before it is replaced, except a
      ``DateFormatter`` or a ``BusdayConciseFormatter``. A busday locator
      set before it is kept.
    - **Missing values:** ``NaN`` and ``NaT`` x values become ``NaN`` (a gap
      in the line), as on any other Matplotlib scale. Dates outside
      1678–2262 become ``NaN`` too.

    Examples
    --------
    Collapse weekends only (Monday to Friday):

    .. code-block:: python

        ax.set_xscale("busday")

    Collapse nights and weekends:

    .. code-block:: python

        ax.set_xscale("busday", bushours=(9, 17))

    Collapse a lunch break (12:00–13:00), nights and weekends:

    .. code-block:: python

        ax.set_xscale("busday", bushours=[(9, 12), (13, 17)])

    Hours per weekday: early close on Friday, lunch break on Monday:

    .. code-block:: python

        ax.set_xscale("busday", bushours={"Mon": [(9, 12), (13, 17)], "Fri": (9, 13)})

    Sundays with their own hours; the weekmask follows *bushours*
    (Saturday off):

    .. code-block:: python

        ax.set_xscale("busday", bushours={"Sun": (10, 18)})

    FX session: opens Sunday 22:00, closes Friday 22:00, full days between:

    .. code-block:: python

        ax.set_xscale("busday", bushours={"Sun": (22, 24), "Fri": (0, 22)})

    Middle-Eastern work week (Sunday to Thursday) with a holiday:

    .. code-block:: python

        ax.set_xscale("busday", weekmask="Sun Mon Tue Wed Thu",
                      holidays=["2025-01-01"])

    A `numpy.busdaycalendar`:

    .. code-block:: python

        cal = np.busdaycalendar(weekmask="1111100", holidays=["2025-12-25"])
        ax.set_xscale("busday", busdaycal=cal)

    Ticks of your choice with `BusdayLocator`:

    .. code-block:: python

        import matplotlib.dates as mdates
        ax.set_xscale("busday", bushours=(9, 17))
        ax.xaxis.set_major_locator(
            BusdayLocator(mdates.HourLocator(byhour=range(9, 18)))
        )
    """

    name = "busday"

    @_accept_legacy_axis
    def __init__(
        self,
        bushours: tuple[HourValue, HourValue]
        | Sequence[tuple[HourValue, HourValue]]
        | Mapping[
            WeekdayKey,
            tuple[HourValue, HourValue] | Sequence[tuple[HourValue, HourValue]],
        ] = (0, 24),
        weekmask: ArrayLike | None = None,
        holidays: ArrayLike | Sequence[str | dt.date | np.datetime64] | None = None,
        busdaycal: np.busdaycalendar | None = None,
        *,
        data: ArrayLike | str | None = None,
        spacing: str = "time",
        maxgap: float | dt.timedelta | np.timedelta64 | None = None,
    ) -> None:
        if isinstance(data, str) and data != "auto":
            raise ValueError(f"data must be array-like, 'auto' or None, got {data!r}")
        self._data_auto = isinstance(data, str)
        if self._data_auto:
            data = None
        elif data is not None and np.asarray(data).dtype.kind in "fiu":
            data = num_to_datetime64(np.asarray(data, dtype=float).ravel())
        # Kept for data="auto": the map is built again once the data is known,
        # so that the data-mode defaults (the weekmask) follow the data.
        if busdaycal is not None:
            # Keep no numpy.busdaycalendar, so that the scale can be pickled.
            cal = split_busdaycal(busdaycal)
            weekmask, holidays, busdaycal = cal["weekmask"], cal.get("holidays"), None
        self._map_args = (bushours, weekmask, holidays, busdaycal)
        self._spacing = spacing
        self._maxgap = maxgap
        self._map = self._new_map(cast("ArrayLike | None", data))

        # ScaleBase ignores *axis*; pass None so this works on all versions.
        super().__init__(None)

    def _new_map(self, data: ArrayLike | None) -> BusdayMap:
        return BusdayMap(
            *self._map_args, data=data, spacing=self._spacing, maxgap=self._maxgap
        )

    @property
    def busday_map(self) -> BusdayMap:
        """`BusdayMap` behind this scale."""
        return self._map

    @property
    def _bushours_dict(self) -> dict[int, list[tuple[float, float]]]:
        return self._map._bushours

    @property
    def _busday_kwargs(self) -> dict:
        return self._map._busday_kwargs

    def get_transform(self) -> BusdayTransform:
        return BusdayTransform(self._map)

    def set_default_locators_and_formatters(self, axis: Axis) -> None:
        class _AxisBusdayState(Protocol):
            _busday_kwargs: dict[str, object]
            _bushours: dict[int, list[tuple[float, float]]]

        if self._data_auto:
            # Matplotlib calls get_transform() only after this method, so the
            # snapshot is in place for the axis transform.
            values = _data.collect_values(axis)
            if len(np.unique(values)) < 2:
                warnings.warn(
                    "busday data mode: fewer than two distinct data points; "
                    "no gaps are left out. Set the scale after you plot.",
                    UserWarning,
                    stacklevel=4,
                )
            else:
                self._map = self._new_map(num_to_datetime64(values))

        # Matplotlib converts time-zone-aware dates to UTC numbers before the
        # scale sees them, so the core's warning cannot fire; the axis units
        # still hold the time zone.
        if isinstance(axis.get_units(), dt.tzinfo):
            warnings.warn(TZ_WARNING, UserWarning, stacklevel=4)
        # pandas plots an index of regular dates (with or without freq) as
        # period numbers, which the scale would read as days since 1970.
        converter = getattr(axis, "get_converter", lambda: axis.converter)()
        if type(converter).__name__ == "PeriodConverter":
            warnings.warn(PANDAS_PERIOD_WARNING, UserWarning, stacklevel=4)

        axis_state = cast(_AxisBusdayState, axis)
        axis_state._busday_kwargs = self._busday_kwargs.copy()
        axis_state._bushours = self._bushours_dict.copy()

        # When datetime data is plotted *after* set_xscale, Matplotlib's date
        # converter would replace the default locator with a plain
        # mdates.AutoDateLocator (weekend ticks). Registering the date
        # converter now makes that later unit update a no-op.
        get_converter = getattr(axis, "get_converter", None)  # mpl >= 3.10
        converter = get_converter() if get_converter else axis.converter
        if converter is None:
            axis.update_units(dt.datetime(1970, 1, 1))

        # Default ticks: BusdayMap.ticks, which measure the view in business
        # time. A busday locator set before keeps its place.
        current_locator = axis.get_major_locator()
        if not isinstance(current_locator, BusdayLocator | BusdayAutoLocator):
            majloc = BusdayAutoLocator()
            majloc.set_axis(axis)
            axis.set_major_locator(majloc)
            current_locator = majloc

        formatter = axis.get_major_formatter()
        if not isinstance(formatter, mdates.DateFormatter | BusdayConciseFormatter):
            if isinstance(current_locator, BusdayLocator):
                # Datetimes are naive wall-clock time: label them in UTC, not
                # in rcParams["timezone"], so labels match the plotted values.
                majfmt = mdates.AutoDateFormatter(
                    current_locator.base_locator, tz=dt.timezone.utc
                )
            else:
                majfmt = BusdayConciseFormatter()
            axis.set_major_formatter(majfmt)

    def limit_range_for_scale(
        self, vmin: float, vmax: float, minpos: float
    ) -> tuple[float, float]:
        return vmin, vmax


def register_scale() -> None:
    """Register the ``"busday"`` scale with Matplotlib.

    ``import busdayaxis`` calls this function, so you need not call it. A
    second call has no effect.

    After registration, ``ax.set_xscale("busday", ...)`` is available for the
    rest of the Python session. ``set_xscale`` passes its keyword arguments
    to `busdayaxis.BusdayScale`.

    Examples
    --------

    .. code-block:: python

        import busdayaxis          # registers the scale
        import matplotlib.pyplot as plt
        import pandas as pd

        dates = pd.date_range("2025-01-01", periods=10, freq="D")
        values = range(10)

        fig, ax = plt.subplots()
        ax.plot(dates, values)
        ax.set_xscale("busday", bushours=(9, 17))  # keywords go to BusdayScale
        plt.show()
    """
    mscale.register_scale(BusdayScale)
