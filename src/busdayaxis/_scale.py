# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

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
)
from busdayaxis._dates import datetime64_to_num, num_to_datetime64
from busdayaxis._locator import (
    BusdayAutoLocator,
    BusdayConciseFormatter,
    BusdayLocator,
)


def _accept_legacy_axis(init: Callable[..., None]) -> Callable[..., None]:
    """Let a scale ``__init__`` without an *axis* parameter accept one anyway.

    Matplotlib >= 3.11 inspects the constructor signature and calls the scale
    without *axis* when the parameter is absent; it emits a
    ``PendingDeprecationWarning`` when it is present. Older Matplotlib always
    passes *axis* positionally. This wrapper drops a leading ``Axis`` (or
    ``None``) argument so both conventions, and direct calls such as
    ``BusdayScale(ax.xaxis, ...)``, keep working. ``functools.wraps`` makes
    ``inspect.signature`` report the wrapped, axis-free signature.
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
    """Shared base for forward and inverse business-day transforms."""

    input_dims = 1
    output_dims = 1
    is_separable = True

    def __init__(self, busday_map: BusdayMap) -> None:
        self._map = busday_map
        super().__init__()


class BusdayTransform(_BusdayTransformBase):
    """Forward transform: matplotlib date numbers -> business-day floats.

    Maps each matplotlib date number (float, days since epoch) to a
    weighted business-day float: integer part corresponds to the
    cumulative weighted business-day index, while the fractional
    part represents the normalised position within the active session.
    In data mode, gaps in the data shrink as well.
    """

    def transform_non_affine(self, values: ArrayLike) -> ArrayLike:
        values = np.asarray(values, dtype=float)
        return self._map.to_busday(num_to_datetime64(values))

    def inverted(self) -> InvertedBusdayTransform:
        return InvertedBusdayTransform(self._map)


class InvertedBusdayTransform(_BusdayTransformBase):
    """Inverse transform: business-day floats -> matplotlib date numbers.

    Not perfectly invertible: timestamps outside business hours were
    clipped to session boundaries during the forward transform.
    """

    def transform_non_affine(self, values: ArrayLike) -> ArrayLike:
        return datetime64_to_num(self._map.from_busday(values))

    def inverted(self) -> BusdayTransform:
        return BusdayTransform(self._map)


class BusdayScale(mscale.ScaleBase):
    """Matplotlib scale that compresses off-hours and non-business days.

    Maps datetime values to business-day coordinates. Days and hours outside
    the defined schedule are collapsed so that every visible unit on the axis
    corresponds to active time.

    Registered as the ``"busday"`` scale automatically on ``import busdayaxis``.
    All parameters below can be passed directly to
    ``ax.set_xscale("busday", ...)``.

    For backward compatibility, a leading ``matplotlib.axis.Axis`` argument
    (e.g. ``BusdayScale(ax.xaxis, ...)``) is accepted and ignored.

    Parameters
    ----------
    bushours : tuple[HourValue, HourValue]
                | list[tuple[HourValue, HourValue]]
                | Mapping[WeekdayKey, tuple[HourValue, HourValue]
                          | list[tuple[HourValue, HourValue]]]
                , optional
        Active hours per weekday. Gaps between intervals (e.g. a lunch break)
        are collapsed on the axis just like overnight gaps or weekends.

        ``HourValue`` is ``int | float | str | datetime.time``. Strings must
        be valid ISO time strings (e.g. ``"09:30"``). Numbers are hours since
        midnight (e.g. ``9.5`` = 09:30).
        ``WeekdayKey`` means either weekday index ``0..6`` or weekday name
        ``"Mon"``..``"Sun"``.

        Two accepted forms:

        - ``(start, end)`` or ``[(start, end), ...]``:
            One or more sessions applied uniformly to all days. A plain
            ``(start, end)`` tuple is shorthand for a single-element list.
            Intervals must be sorted and non-overlapping. The weekmask still
            applies, so off-days (Sat/Sun by default) are collapsed regardless.
            Default ``(0, 24)``.

            Example:

            ```python
            bushours=(9, 17)                    # numeric hours
            bushours=("09:00", "17:00")         # ISO time strings
            bushours=(dt.time(9), dt.time(17))  # datetime.time objects
            ```

            Multiple intervals — collapse a lunch break:

            ```python
            bushours=[(9, 12), (13, 17)]
            ```

            To apply also on weekends, use:

            ```python
            bushours=(9, 17), weekmask="1111111"  # Mon–Sun
            ```

        - ``Mapping[WeekdayKey, (start, end) | [(start, end), ...]]``:
            Per-day schedule; keys are integers ``0..6`` or names
            ``"Mon"``–``"Sun"``. Each value is either a single
            ``(start, end)`` tuple or a list of tuples.
            Defaults for unspecified days:

            | Day  | Key  | Default      |
            |------|------|--------------|
            | Mon  | 0    | `[(0, 24)]`  |
            | Tue  | 1    | `[(0, 24)]`  |
            | Wed  | 2    | `[(0, 24)]`  |
            | Thu  | 3    | `[(0, 24)]`  |
            | Fri  | 4    | `[(0, 24)]`  |
            | Sat  | 5    | `[]`         |
            | Sun  | 6    | `[]`         |

            The weekmask is derived automatically: days with at least one
            interval are treated as business days, so passing
            ``{"Sun": (10, 18)}`` includes Sundays without a separate
            *weekmask* override.

            Example:

            ```python
            bushours={"Sun": (10, 18)}  # Sundays with custom hours, weekdays 00-24
            ```

            Lunch break on Monday, early Friday close:

            ```python
            bushours={"Mon": [(9, 12), (13, 17)], "Fri": (9, 13)}
            ```

            FX Trading Hours:

            ```python
            bushours={
                "Sun": (22, 24),
                # Monday - Thursday 00:00-24:00
                "Fri": (0, 22),
            }
            ```

    weekmask : str, array-like, or None, optional
        Which weekdays are business days (``"1"`` = on, ``"0"`` = off).
        Passed to :func:`numpy.is_busday`. When ``None`` (default):

        - For dict *bushours*: derived automatically — days with at least one
          interval become business days.
        - For uniform *bushours* (tuple or list of tuples): ``"1111100"`` (Mon–Fri).

        Use a string of 7 characters (Mon–Sun), a space-separated list of
        three-letter day names, or any format accepted by ``numpy.is_busday``:

        ```python
        weekmask="1111100"              # Mon–Fri (default)
        weekmask="Mon Tue Wed Thu Fri"  # equivalent
        weekmask="Sun Mon Tue Wed Thu"  # Middle-Eastern work week
        weekmask="1111111"              # every day is a business day
        ```

    holidays : array-like or None, optional
        Extra non-business dates, regardless of *weekmask*. Dates on these
        days are collapsed to zero width on the axis, identical to weekends.
        Accepts any format understood by :func:`numpy.is_busday` (ISO strings,
        ``datetime.date``, ``numpy.datetime64``). Default ``None``.

        ```python
        holidays=["2025-01-01", "2025-12-25"]
        ```

    busdaycal : numpy.busdaycalendar or None, optional
        Pre-built calendar combining a weekmask and holiday list. When set,
        *weekmask* and *holidays* are ignored. Useful when reusing the same
        calendar across multiple axes. Default ``None``.

        Note that ``busdaycal`` only controls *which days* are business days;
        it does not affect *bushours*. The two parameters are independent.

        ```python
        cal = np.busdaycalendar(weekmask="Mon Tue Wed Thu Fri",
                                holidays=["2025-01-01"])
        ax.set_xscale("busday", busdaycal=cal)
        ```

    data : array-like, "auto" or None, optional
        Data mode: leave out the time where there is no data. Each step
        between two neighbouring data points that is larger than *maxgap* is
        a gap: the axis shrinks it to the width of one typical step (the
        upper quartile of the steps), and ticks inside it are dropped or
        moved to the next data point. Half a typical step next to each data
        point stays to scale, so a bar centred on a point keeps its shape.
        Default ``None`` (no data mode).

        - Array-like of datetimes (or Matplotlib date numbers): the data.
        - ``"auto"``: the x values of the artists on the Axes (and on Axes
          that share this axis) when the scale is set: lines, scatter points,
          filled areas, line collections and bars (by their centre). Set the
          scale after you plot. Data plotted later does not change the axis;
          set the scale again to update it.

        The explicit settings apply first: *bushours*, *weekmask*,
        *holidays* and *busdaycal* collapse their off-times, then the data
        mode shrinks the gaps that remain. In data mode the *weekmask*
        defaults to Monday to Friday, plus Saturday or Sunday if the data has
        points on it (unless *bushours* is a mapping).

        ```python
        ax.plot(dates, values)
        ax.set_xscale("busday", data="auto")
        ax.set_xscale("busday", data=dates, spacing="equal")
        ```

    spacing : {"time", "equal"}, optional
        Width of a step between two data points in data mode.

        - ``"time"``: proportional to business time; a gap gets the width
          of one typical step. Default.
        - ``"equal"``: every step has the same width, gaps included: one
          entry after the other, as on a discontinuous time axis.

    maxgap : float, datetime.timedelta or numpy.timedelta64, optional
        Smallest step that counts as a gap in data mode. A float is in days.
        Measured in business time, after the explicit settings collapsed
        their off-times. Default ``None``: 1.5 times the typical step (the
        upper quartile of the steps). If the steps are irregular (trades at
        random times), the limit is higher, so that their longer steps are
        not gaps.

    Notes
    -----
    - **Clipping:** Timestamps outside ``bushours`` are clipped to the nearest
      session boundary during the forward transform. For example, with
      ``bushours=(9, 17)``, both 08:30 and 09:00 map to the same axis
      position (the session open). With multiple intervals, times in a gap
      (e.g. during a lunch break) are clipped to the end of the preceding
      interval. The transform is therefore not perfectly invertible: the
      inverse always returns a time on a session boundary or within a session.
    - **Timezone handling:** The scale expects timezone-naive inputs and treats
      them as wall-clock time. If your data carries timezone info (e.g. a
      UTC-aware ``pandas.DatetimeIndex``), convert to the market's local
      timezone and strip the tzinfo before plotting::

          dates = dates_utc.tz_convert("America/New_York").tz_localize(None)

      ``rcParams["timezone"]`` does not affect the scale or the busdayaxis
      locators. The default formatter labels in wall-clock time too; if you
      set your own date formatter, pass ``tz="UTC"`` so labels are not shifted.
    - **Missing values:** ``NaN``/``NaT`` x values are passed through as
      ``NaN`` (a gap in the line), like on any other Matplotlib scale. Dates
      outside 1678–2262 are treated the same way.

    Examples
    --------
    Compress weekends only (Mon–Fri default):

    ```python
    ax.set_xscale("busday")
    ```

    Compress overnight gaps as well as weekends:

    ```python
    ax.set_xscale("busday", bushours=(9, 17))
    ```

    Collapse a lunch break (12:00–13:00) in addition to overnight gaps:

    ```python
    ax.set_xscale("busday", bushours=[(9, 12), (13, 17)])
    ```

    Per-day hours — Friday early close, Monday with a lunch break:

    ```python
    ax.set_xscale("busday", bushours={"Mon": [(9, 12), (13, 17)], "Fri": (9, 13)})
    ```

    Show Sundays with custom hours; weekmask derived automatically (Sat excluded):

    ```python
    ax.set_xscale("busday", bushours={"Sun": (10, 18)})
    ```

    FX-style session: Sunday open 22:00, Friday close 22:00, full days otherwise:

    ```python
    ax.set_xscale("busday", bushours={"Sun": (22, 24), "Fri": (0, 22)})
    ```

    Middle-Eastern work week (Sun–Thu) with a holiday:

    ```python
    ax.set_xscale("busday", weekmask="Sun Mon Tue Wed Thu",
                  holidays=["2025-01-01"])
    ```

    Reuse a pre-built ``numpy.busdaycalendar``:

    ```python
    cal = np.busdaycalendar(weekmask="1111100", holidays=["2025-12-25"])
    ax.set_xscale("busday", busdaycal=cal)
    ```

    Custom tick placement with ``BusdayLocator``:

    ```python
    import matplotlib.dates as mdates
    ax.set_xscale("busday", bushours=(9, 17))
    ax.xaxis.set_major_locator(
        BusdayLocator(mdates.HourLocator(byhour=range(9, 18)))
    )
    ```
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
        """The `BusdayMap` behind this scale."""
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

    Called automatically on ``import busdayaxis``, so explicit calls are
    not required. The function is idempotent — calling it again has no effect
    and existing code that calls it explicitly continues to work.

    After registration, ``ax.set_xscale("busday", ...)`` is available for the
    lifetime of the Python session. The keyword arguments ``bushours``,
    ``weekmask``, ``holidays``, and ``busdaycal`` are forwarded directly to
    [`busdayaxis.BusdayScale`](https://saemeon.github.io/busdayaxis/api/#busdayaxis.BusdayScale).

    Examples
    --------
    ```python
    import busdayaxis          # scale is registered automatically
    import matplotlib.pyplot as plt
    import pandas as pd

    dates = pd.date_range("2025-01-01", periods=10, freq="D")
    values = range(10)

    fig, ax = plt.subplots()
    ax.plot(dates, values)
    ax.set_xscale("busday", bushours=(9, 17))  # kwargs forwarded to BusdayScale
    plt.show()
    ```
    """
    mscale.register_scale(BusdayScale)
