# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Map datetimes to business time and back, without a plotting library.

Needs numpy only. The Matplotlib scale and the adapters for other plotting
libraries build on this module.
"""

from __future__ import annotations

import copy
import datetime as dt
import re
import warnings
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, cast

import numpy as np

if TYPE_CHECKING:
    from numpy.typing import ArrayLike, NDArray

US_PER_DAY = 86_400_000_000
SPACINGS = ("time", "equal")


def intraday_fraction(values: NDArray[np.datetime64]) -> NDArray[np.float64]:
    """Return the fraction of the day since midnight, to the microsecond."""
    us = values.astype("datetime64[us]")
    return (us - us.astype("datetime64[D]")).astype(np.int64) / US_PER_DAY


TZ_WARNING = (
    "busdayaxis reads time-zone-aware datetimes in UTC, as Matplotlib does, so "
    "business hours apply to UTC time. For local business hours, pass naive "
    "local times, for example dates.tz_localize(None)."
)


def to_datetime64(values: ArrayLike) -> NDArray[np.datetime64]:
    """Return datetime-like *values* as naive ``datetime64[us]``.

    Convert time-zone-aware values to UTC, with a warning.
    """
    if isinstance(values, np.ndarray) and values.dtype.kind == "M":
        return np.asarray(values, dtype="datetime64[us]")
    if _is_tz_aware(values):
        warnings.warn(TZ_WARNING, UserWarning, stacklevel=3)
        values = _to_naive(values, utc=True)
    if isinstance(values, (list, tuple)) or (
        isinstance(values, np.ndarray) and values.dtype == object
    ):
        values = _missing_to_nat(values)
    return np.asarray(values, dtype="datetime64[us]")


def _missing_to_nat(values):  # noqa: ANN001, ANN202
    """Return list or object *values* with None and ``pandas.NaT`` as ``NaT``.

    numpy reads ``pandas.NaT`` as a float, so it cannot convert it.
    """
    arr = np.asarray(values, dtype=object)
    flat = arr.ravel()
    missing = [v is None or type(v).__name__ == "NaTType" for v in flat]
    if not any(missing):
        return values
    out = np.array(
        [
            np.datetime64("NaT", "us") if m else v
            for v, m in zip(flat, missing, strict=True)
        ],
        dtype=object,
    )
    return out.reshape(arr.shape)


def _is_tz_aware(values: object) -> bool:
    if isinstance(values, dt.datetime):
        return values.tzinfo is not None
    tz = getattr(values, "tz", None)  # pandas DatetimeIndex
    if tz is None and hasattr(values, "dt"):  # pandas Series
        tz = getattr(getattr(values, "dt", None), "tz", None)
    if tz is not None:
        return True
    if isinstance(values, (list, tuple)) or (
        isinstance(values, np.ndarray) and values.dtype == object
    ):
        return any(
            isinstance(v, dt.datetime) and v.tzinfo is not None
            for v in np.asarray(values, dtype=object).ravel()
        )
    return False


def _to_naive(values, *, utc: bool):  # noqa: ANN001, ANN202
    """Return time-zone-aware *values* as naive datetimes.

    If *utc* is True, convert to UTC first; if False, keep the wall-clock
    time of the values' own time zone.
    """
    if isinstance(values, dt.datetime):
        if values.tzinfo is None:
            return values
        if utc:
            values = values.astimezone(dt.timezone.utc)
        return values.replace(tzinfo=None)
    if hasattr(values, "dt"):  # Series (its own tz_convert acts on the index)
        if utc:
            values = values.dt.tz_convert("UTC")
        return values.dt.tz_localize(None)
    if hasattr(values, "tz_convert"):  # DatetimeIndex
        if utc:
            values = values.tz_convert("UTC")
        return values.tz_localize(None)
    if not isinstance(values, (list, tuple, np.ndarray)):
        return values  # a string or a datetime64 has no time zone to convert
    arr = np.asarray(values, dtype=object)
    return np.array([_to_naive(v, utc=utc) for v in arr.ravel()], dtype=object).reshape(
        arr.shape
    )


WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
WEEKDAYS_MAP = {name: i for i, name in enumerate(WEEKDAYS)}

HourValue = int | float | str | dt.time
WeekdayKey = str | int

#####################################################################
# Helper functions
#####################################################################


def _to_hour_float(v: HourValue) -> float:
    if isinstance(v, str):
        # datetime.time has no 24:00, but it is the usual end of a day.
        if v in ("24:00", "24:00:00"):
            return 24.0
        v = dt.time.fromisoformat(v)
    if isinstance(v, dt.time):
        return v.hour + v.minute / 60 + v.second / 3600 + v.microsecond / 3_600_000_000
    return float(v)


def _is_single_interval(v: object) -> bool:
    return (
        isinstance(v, tuple)
        and len(v) == 2
        and all(
            isinstance(x, int | float | np.integer | np.floating | str | dt.time)
            and not isinstance(x, bool)
            for x in v
        )
    )


def _coerce_intervals(v: object, *, label: str = "hours") -> list[tuple[float, float]]:
    """Return hours as a sorted list of ``(start, end)`` float pairs.

    Take one ``(start, end)`` tuple or a list of them; raise if intervals
    overlap or lie outside 0 to 24.
    """
    if _is_single_interval(v):
        v = cast(tuple[HourValue, HourValue], v)
        s, e = _to_hour_float(v[0]), _to_hour_float(v[1])
        if not (0 <= s <= e <= 24):
            raise ValueError(
                f"{label}: 0 <= start <= end <= 24 required, got ({s}, {e})"
            )
        return [(s, e)]
    if isinstance(v, list | tuple):
        result: list[tuple[float, float]] = []
        for i, item in enumerate(v):
            if not (isinstance(item, list | tuple) and len(item) == 2):
                raise ValueError(
                    f"{label}[{i}]: each interval must be a (start, end) pair, "
                    f"got {item!r}"
                )
            s = _to_hour_float(item[0])
            e = _to_hour_float(item[1])
            if not (0 <= s <= e <= 24):
                raise ValueError(
                    f"{label}[{i}]: 0 <= start <= end <= 24 required, got ({s}, {e})"
                )
            result.append((s, e))
        result.sort()
        for i in range(len(result) - 1):
            if result[i][1] > result[i + 1][0]:
                raise ValueError(
                    f"{label}: intervals must not overlap, "
                    f"got {result[i]} and {result[i + 1]}"
                )
        return result
    raise ValueError(
        f"{label}: expected (start, end) tuple or list of (start, end) pairs, got {v!r}"
    )


def _normalize_bushours(
    bushours: tuple[HourValue, HourValue]
    | Sequence[tuple[HourValue, HourValue]]
    | Mapping[
        WeekdayKey, tuple[HourValue, HourValue] | Sequence[tuple[HourValue, HourValue]]
    ],
) -> dict[int, list[tuple[float, float]]]:
    """Return *bushours* as a dict ``{0..6: [(start, end), ...]}``.

    Forms:

    - ``(start, end)``: one interval on all 7 days
    - ``[(start, end), ...]``: a list of intervals on all 7 days
    - ``{weekday: (start, end) | [(start, end), ...]}``: intervals per day;
      weekdays not in the dict get ``[(0, 24)]`` (Mon–Fri) or ``[]`` (weekend)
    """
    if isinstance(bushours, Mapping):
        int_dict: dict[int, list[tuple[float, float]]] = {}
        for k, v in bushours.items():
            if isinstance(k, str) and k in WEEKDAYS_MAP:
                weekday = WEEKDAYS_MAP[k]
            elif isinstance(k, int | np.integer) and 0 <= int(k) <= 6:
                weekday = int(k)
            else:
                raise ValueError(f"Got {k!r}; expected int 0-6 or name in {WEEKDAYS}")
            if weekday in int_dict:
                raise ValueError(
                    f"bushours: {WEEKDAYS[weekday]} is given twice (as {k!r})"
                )
            int_dict[weekday] = _coerce_intervals(
                v, label=f"bushours for {WEEKDAYS[weekday]}"
            )
        # Unspecified weekdays: Mon–Fri full day, weekends closed
        return {i: int_dict.get(i, [] if i >= 5 else [(0.0, 24.0)]) for i in range(7)}

    # Uniform form: single (start, end) tuple or list of (start, end) tuples
    intervals = _coerce_intervals(bushours)
    return dict.fromkeys(range(7), intervals)


def _normalize_holidays(holidays: object) -> NDArray[np.datetime64]:
    """Return date-like *holidays* as a ``datetime64[D]`` array.

    Take ISO strings, ``datetime.date``, ``pandas.Timestamp``,
    ``DatetimeIndex`` or ``datetime64`` of any unit, and return the array
    that `numpy.is_busday` needs. A holiday is a calendar date: a
    time-zone-aware value keeps its date in its own time zone.
    """
    if _is_tz_aware(holidays):
        holidays = _to_naive(holidays, utc=False)
    return to_datetime64(holidays).astype("datetime64[D]")


def _total_durations(
    bushours_dict: dict[int, list[tuple[float, float]]],
) -> NDArray[np.float64]:
    """Return the business hours of each weekday as a fraction of the day."""
    return np.array([sum(e - s for s, e in bushours_dict[i]) / 24.0 for i in range(7)])


def _hour_us(hour: float) -> int:
    """Return *hour* (hours since midnight) in whole microseconds."""
    return round(hour * 3_600_000_000)


def _weekday_from_days(days_d64: NDArray[np.datetime64]) -> NDArray[np.int64]:
    """Return the weekday of ``datetime64[D]`` values, 0 for Monday.

    1970-01-01 was a Thursday, weekday 3.
    """
    return ((days_d64.view("int64") + 3) % 7).astype(int)


def _build_weighted_calendar(
    weights: NDArray[np.float64],
    **busday_kwargs: Any,
) -> tuple[NDArray[np.datetime64], NDArray[np.int64]]:
    """Return the calendar days and their cumulative business-day weights.

    The cumulative weights are whole microseconds of business time, so that
    a session close and the next open get the same business time exactly.
    """
    # Cover the full datetime64[ns] representable range (~1678–2262).
    # Dates outside this range cannot be expressed as datetime64[ns] anyway,
    # so there is no value in extending further in either direction.
    days = np.arange(
        np.datetime64("1678-01-01", "D"),
        np.datetime64("2262-01-01", "D"),
        dtype="datetime64[D]",
    )

    weekday = _weekday_from_days(days)
    is_busday = np.is_busday(days, **busday_kwargs)

    weights_us = np.round(np.asarray(weights) * US_PER_DAY).astype(np.int64)
    day_weights = np.where(is_busday, weights_us[weekday], 0)
    cumulative = np.concatenate(([0], np.cumsum(day_weights)))

    # Anchor the representation to the matplotlib epoch (1970-01-01) so that
    # the busday float for 1970-01-01 is 0.0 and pre-1970 values are negative,
    # mirroring matplotlib's own date-number convention.
    epoch_idx = int((np.datetime64("1970-01-01", "D") - days[0]).astype(int))
    cumulative -= cumulative[epoch_idx]

    return days, cumulative


def _datetime_to_busday_float(
    values: ArrayLike,
    bushours_dict: dict[int, list[tuple[float, float]]],
    calendar_days: NDArray[np.datetime64],
    cumulative: NDArray[np.int64],
    weights: NDArray[np.float64],
    **busday_kwargs: Any,
) -> NDArray[np.float64]:
    """Return datetime-like *values* as business-day floats.

    Mapping:
        business_day_weighted_index + compressed_intraday

    The first part is the cumulative weight of the business days before the
    day, from the calendar table. The second part is the business time
    elapsed in the day's sessions, piecewise linear over the intervals:
    gaps between intervals (for example lunch breaks) collapse, as
    off-hours do.

    ``NaT`` and dates outside the calendar table map to ``nan``. The sum is
    built in whole microseconds, so that equal business times give equal
    floats.
    """
    values = np.asarray(values, dtype="datetime64[us]")

    day = values.astype("datetime64[D]")
    valid = ~np.isnat(values) & (day >= calendar_days[0]) & (day <= calendar_days[-1])
    # Placeholder day for invalid entries so indexing below stays in bounds.
    day = np.where(valid, day, calendar_days[0])
    t_us = np.where(valid, (values - day).astype(np.int64), 0)

    weekday = _weekday_from_days(day)
    weights_us = np.round(np.asarray(weights) * US_PER_DAY).astype(np.int64)

    # Piecewise compression: for each interval (s, e) sum up how much of it
    # has elapsed by intraday_fraction.  Gaps between intervals collapse to zero.
    # For each timestamp, compute how much active time has elapsed within the day.
    # Each interval (s, e) contributes min(max(t - s, 0), e - s): zero before the
    # interval starts, linear growth while inside it, and capped once past it.
    # Summing over all intervals gives the total compressed intraday offset.
    compressed = np.zeros_like(t_us)
    for wd in range(7):
        mask = weekday == wd
        if not np.any(mask):
            continue
        t = t_us[mask]
        c = np.zeros_like(t)
        span = 0
        for s, e in bushours_dict[wd]:
            s_us, e_us = _hour_us(s), _hour_us(e)
            c += np.clip(t - s_us, 0, e_us - s_us)  # elapsed time within this interval
            span += e_us - s_us
        # After the last close the day is complete: use the calendar's own
        # weight, so the close equals the next open even if rounding the
        # hours one by one gave another microsecond.
        c[c == span] = weights_us[wd]
        compressed[mask] = c

    idx = (day - calendar_days[0]).astype(int)
    business_days = cumulative[idx]
    is_busday = np.is_busday(day, **busday_kwargs)
    intraday = np.where(is_busday, compressed, 0)
    busday_float = (business_days + intraday) / US_PER_DAY
    return np.where(valid, busday_float, np.nan)


def _busday_float_to_datetime(
    values: ArrayLike,
    bushours_dict: dict[int, list[tuple[float, float]]],
    calendar_days: NDArray[np.datetime64],
    cumulative: NDArray[np.int64],
) -> NDArray[np.datetime64]:
    """Return business-day floats as datetimes.

    The forward map clips times outside business hours, so the inverse is
    not exact. Times in gaps between intervals (for example lunch) map to
    the end of the interval before.

    ``nan`` and values outside the calendar table map to ``NaT``.
    """
    values = np.asarray(values, dtype=float)
    # Business days, as the forward map gives them at each day start.
    days_f = cumulative / US_PER_DAY

    original_shape = values.shape
    values_flat = values.ravel()
    valid = np.isfinite(values_flat) & (
        (values_flat >= days_f[0]) & (values_flat <= days_f[-1])
    )
    values_flat = np.where(valid, values_flat, days_f[0])

    idx = np.searchsorted(days_f, values_flat, side="right") - 1
    idx = np.clip(idx, 0, len(calendar_days) - 1)

    date_d = calendar_days[idx]
    weekday = _weekday_from_days(date_d)

    base = days_f[idx]

    # scaled: day-fraction of wall-clock time within the session
    scaled = np.zeros_like(values_flat)
    for wd in range(7):
        mask = weekday == wd
        if not np.any(mask):
            continue
        intervals = bushours_dict[wd]
        if not intervals:
            scaled[mask] = 0.0
            continue
        # remaining: compressed active-time offset from start of this day
        remaining = values_flat[mask] - base[mask]
        result = np.full_like(remaining, intervals[-1][1] / 24.0)
        found = np.zeros(len(remaining), dtype=bool)
        for s, e in intervals:
            s_f, e_f = s / 24.0, e / 24.0
            dur = e_f - s_f
            in_this = (~found) & (remaining <= dur)
            result = np.where(in_this, s_f + remaining, result)
            found |= in_this
            remaining = np.where(~found, remaining - dur, remaining)
        scaled[mask] = result

    intraday_us = np.round(scaled * US_PER_DAY).astype(np.int64)
    datetimes = date_d.astype("datetime64[us]") + intraday_us.astype("timedelta64[us]")
    datetimes[~valid] = np.datetime64("NaT", "us")

    return datetimes.reshape(original_shape)


def business_mask(
    dates: NDArray[np.datetime64],
    bushours: dict[int, list[tuple[float, float]]],
    busday_kwargs: dict,
    *,
    keep_midnight: bool,
) -> NDArray[np.bool_]:
    """Return True for dates on a business day and inside business hours.

    If *keep_midnight* is True, 00:00 on a business day counts too, so that
    daily ticks (at 00:00) stay.
    """
    dates = to_datetime64(dates)
    if len(dates) == 0:
        return np.zeros(0, dtype=bool)
    days = dates.astype("datetime64[D]")
    on_busday = np.is_busday(days, **busday_kwargs)
    weekday = _weekday_from_days(days)
    # Whole microseconds: day fractions in floats put some opens outside.
    t_us = (dates - days).astype(np.int64)

    within_hours = np.zeros(len(dates), dtype=bool)
    for wd in range(7):
        wd_mask = weekday == wd
        if not np.any(wd_mask):
            continue
        t = t_us[wd_mask]
        for s, e in bushours[wd]:
            within_hours[wd_mask] |= (t >= _hour_us(s)) & (t < _hour_us(e))
    if keep_midnight:
        within_hours |= intraday_fraction(dates) < 1e-9
    return on_busday & within_hours


#####################################################################
# Data mode
#####################################################################


@dataclass(frozen=True)
class Knots:
    """Data points in business time and their positions on the axis.

    ``x`` are the data points, ``u`` the same points after *bushours* and
    the business days collapsed their off-times, ``v`` the axis positions.
    ``gap[k]`` is True if the step from point ``k`` to ``k + 1`` is a gap.
    ``bu`` and ``bv`` are the break points of the piecewise-linear map from
    ``u`` to ``v``: the data points plus two points inside each gap.
    """

    x: NDArray[np.datetime64]
    u: NDArray[np.float64]
    v: NDArray[np.float64]
    gap: NDArray[np.bool_]
    bu: NDArray[np.float64]
    bv: NDArray[np.float64]


def _data_weekmask(x: NDArray[np.datetime64]) -> str:
    """Return the data-mode weekmask: Mon-Fri, plus Sat or Sun if *x* has them.

    The calendar then always leaves out a weekend without data; the gap
    rule alone misses weekends if daily data also has missing days.
    """
    days = x[~np.isnat(x)].astype("datetime64[D]")
    weekday = _weekday_from_days(days)
    return "11111" + "".join("1" if (weekday == d).any() else "0" for d in (5, 6))


def split_busdaycal(busdaycal: np.busdaycalendar) -> dict:
    """Return the weekmask and holidays of *busdaycal* as busday keywords.

    A `numpy.busdaycalendar` cannot be copied or pickled; its weekmask and
    holidays can, and give the same business days.
    """
    weekmask = "".join("1" if on else "0" for on in busdaycal.weekmask)
    out: dict = {"weekmask": weekmask}
    if len(busdaycal.holidays) > 0:
        out["holidays"] = np.asarray(busdaycal.holidays, dtype="datetime64[D]")
    return out


def to_days(maxgap: float | dt.timedelta | np.timedelta64) -> float:
    """Return *maxgap* in days."""
    if isinstance(maxgap, dt.timedelta | np.timedelta64):
        us = np.asarray(maxgap, dtype="timedelta64[us]").astype(np.int64)
        return float(us) / US_PER_DAY
    return float(maxgap)


def build_knots(
    x: NDArray[np.datetime64],
    u: NDArray[np.float64],
    *,
    maxgap: float | None,
    spacing: str,
) -> Knots | None:
    """Return the knots of the data mode, or None for fewer than two points.

    Points that map to the same business time (for example two times in one
    night) count once.
    """
    finite = ~np.isnat(x) & np.isfinite(u)
    x, u = x[finite], u[finite]
    order = np.argsort(u, kind="stable")
    u, first = np.unique(u[order], return_index=True)
    x = x[order][first]
    if len(u) < 2:
        return None

    step = np.diff(u)
    # The upper quartile, not the median: in data with 30-minute mornings and
    # hourly afternoons, the hourly steps are not gaps.
    typical = float(np.quantile(step, 0.75, method="lower"))
    if maxgap is None:
        # Regular steps: a step over 1.5 typical steps is a gap. Irregular
        # steps (trades at random times) spread out; then the limit is an
        # upper fence in log space, q75 * (q75 / q25) ** 1.5, so that their
        # longer steps are not cut out as gaps.
        lower = float(np.quantile(step, 0.25, method="lower"))
        limit = max(1.5 * typical, typical * (typical / lower) ** 1.5)
    else:
        limit = maxgap
    gap = step > limit
    # A gap keeps the width of one typical step, so the seam stays visible.
    # Half a step next to each data point stays to scale (a bar centred on
    # the point keeps its shape); the time between the two halves is cut out.
    edge = np.minimum(typical, step) / 2
    if spacing == "equal":
        width = np.where(gap, 2 * edge, typical)
    else:
        width = np.where(gap, 2 * edge, step)
    v = u[0] + np.concatenate(([0.0], np.cumsum(width)))

    k = np.nonzero(gap)[0]
    bu = np.concatenate((u, u[k] + edge[k], u[k + 1] - edge[k]))
    bv = np.concatenate((v, v[k] + edge[k], v[k + 1] - edge[k]))
    order = np.argsort(bu, kind="stable")
    return Knots(x=x, u=u, v=v, gap=gap, bu=bu[order], bv=bv[order])


def _interp(
    values: NDArray[np.float64], xp: NDArray[np.float64], fp: NDArray[np.float64]
) -> NDArray[np.float64]:
    """Interpolate piecewise linearly; extrapolate with slope 1 at both ends."""
    out = np.interp(values, xp, fp)
    out = np.where(values < xp[0], fp[0] + (values - xp[0]), out)
    return np.where(values > xp[-1], fp[-1] + (values - xp[-1]), out)


#####################################################################
# Ticks and labels (the neutral counterpart of AutoDateLocator and
# ConciseDateFormatter; matplotlib.dates is the reference)
#####################################################################

# Frequencies from coarse to fine, with matplotlib's defaults: the intervals
# tried and the most ticks allowed. DAILY steps through business days, so
# its intervals are in business days (5 is a week of Mon-Fri).
YEARLY, MONTHLY, DAILY, HOURLY, MINUTELY, SECONDLY, MILLISECONDLY = range(7)
# The interval and format tables and format_ticks are adapted from
# matplotlib.dates (AutoDateLocator, ConciseDateFormatter); see NOTICE.
_INTERVALS = {
    YEARLY: [1, 2, 4, 5, 10, 20, 40, 50, 100, 200, 400, 500, 1000],
    MONTHLY: [1, 2, 3, 4, 6],
    DAILY: [1, 2, 5, 10, 20],
    HOURLY: [1, 2, 3, 4, 6, 12],
    MINUTELY: [1, 5, 10, 15, 30],
    SECONDLY: [1, 5, 10, 15, 30],
    MILLISECONDLY: [1, 2, 5, 10, 20, 50, 100, 200, 500],
}
_MAXTICKS = {
    YEARLY: 11,
    MONTHLY: 12,
    DAILY: 11,
    HOURLY: 12,
    MINUTELY: 11,
    SECONDLY: 11,
    MILLISECONDLY: 11,
}
_UNIT = {HOURLY: "h", MINUTELY: "m", SECONDLY: "s", MILLISECONDLY: "ms"}
_PER_DAY = {HOURLY: 24, MINUTELY: 1440, SECONDLY: 86400, MILLISECONDLY: 86_400_000}
# An explicit freq gives at most this many ticks; no axis needs more.
_MAX_FREQ_TICKS = 10_000


class _TooManyTicksError(ValueError):
    """An explicit freq gives more than `_MAX_FREQ_TICKS` ticks."""


_FREQ_ALIASES = {
    "YS": (YEARLY, 1),
    "Y": (YEARLY, 1),
    "QS": (MONTHLY, 3),
    "MS": (MONTHLY, 1),
    "M": (MONTHLY, 1),
    "W": (DAILY, 5),
    "D": (DAILY, 1),
    "h": (HOURLY, 1),
    "min": (MINUTELY, 1),
    "s": (SECONDLY, 1),
    "ms": (MILLISECONDLY, 1),
}


def _intervals(unit: int, per_week: int) -> list[int]:
    """Return the intervals to try; day steps of 5, 10, 20 are whole weeks."""
    if unit != DAILY:
        return _INTERVALS[unit]
    return [n if n % 5 else n // 5 * per_week for n in _INTERVALS[DAILY]]


# Monday: the anchor of business-day multiples, so 5-day steps fall on Mondays.
_ANCHOR = np.datetime64("1970-01-05", "D")

# ConciseDateFormatter's defaults. Levels: years, months, days, hours,
# minutes, seconds.
FORMATS = ["%Y", "%b", "%d", "%H:%M", "%H:%M", "%S.%f"]
ZERO_FORMATS = ["", "%Y", "%b", "%b-%d", "%H:%M", "%H:%M"]
OFFSET_FORMATS = ["", "%Y", "%Y-%b", "%Y-%b-%d", "%Y-%b-%d", "%Y-%b-%d %H:%M"]
# The first tick in a new year (month ticks) or month (day ticks) that does
# not open it: the larger unit and the tick's own, so it does not read as the
# 1st.
NEW_UNIT_FORMATS = ["", "%Y-%b", "%b-%d"]


@dataclass(frozen=True)
class Ticks:
    """Tick dates, their axis positions, the labels and the offset text.

    The offset text names what the labels leave out (for example the year
    and month under day labels), as Matplotlib's ConciseDateFormatter does.
    """

    dates: NDArray[np.datetime64]
    positions: NDArray[np.float64]
    labels: list[str]
    offset: str


def parse_freq(freq: str) -> tuple[int, int]:
    """Return ``(frequency, interval)`` for a tick frequency such as ``"2h"``.

    Units: ``"ms"``, ``"s"``, ``"min"``, ``"h"``, ``"D"`` (business days), ``"W"``
    (weeks; returned as 5 business days, which `BusdayMap.ticks` reads as the
    first business day of each calendar week), ``"MS"`` or ``"M"`` (month
    start), ``"QS"`` and ``"YS"`` or ``"Y"``. Raise a ValueError for other
    strings and for an interval of 0.
    """
    match = re.fullmatch(r"(\d*)\s*([A-Za-z]+)", freq.strip())
    if (
        match is None
        or match.group(2) not in _FREQ_ALIASES
        or match.group(1) == "0" * len(match.group(1)) != ""
    ):
        raise ValueError(
            "freq must be a positive number and one of "
            f"{sorted(_FREQ_ALIASES)}, got {freq!r}"
        )
    unit, step = _FREQ_ALIASES[match.group(2)]
    return unit, step * int(match.group(1) or 1)


def format_ticks(
    dates: ArrayLike,
    fmt: str | None = None,
    *,
    level: int | None = None,
    starts: NDArray[np.bool_] | None = None,
) -> tuple[list[str], str]:
    """Return the labels of tick *dates* and the offset text.

    If *fmt* is given, every label is ``date.strftime(fmt)`` and there is
    no offset. Otherwise the labels are concise, as
    `matplotlib.dates.ConciseDateFormatter` makes them: only the parts that
    change over the ticks, and the start of a year, month or day labelled
    with the larger unit. The first tick in a new year (month ticks) or
    month (day ticks) that does not open it gets both units ("Feb-17"), so
    it does not read as the 1st; so does the first tick when the ticks cross
    a year or month. With hour ticks, the first tick of a new day names the
    day.

    *level* (0 years ... 5 seconds and finer) is the unit the ticks step in; if None,
    it is found from the dates, as ``ConciseDateFormatter`` does. *starts*
    marks ticks that open a unit (the first business day of a month, or a
    day start moved to the session open or to the first data point); they
    get the label of the larger unit.
    """
    d = to_datetime64(dates).ravel()
    if len(d) == 0:
        return [], ""
    py = d.astype("datetime64[us]").astype(object)
    if fmt is not None:
        return [t.strftime(fmt) for t in py], ""

    parts = np.array([t.timetuple()[:6] for t in py])
    show_offset = True
    if level is None:
        level = 5
        for level in range(5, -1, -1):
            if len(np.unique(parts[:, level])) > 1:
                break
            if level == 0:
                level = 5
    # A label shows the year (January, or year ticks): no offset.
    if level < 2 and np.any(parts[:, level] == 1):
        show_offset = False

    zero = [0, 1, 1, 0, 0, 0]
    # The ticks cross a year (month ticks) or month (day ticks).
    crosses = level in (1, 2) and len(np.unique(parts[:, level - 1])) > 1
    labels = []
    for i, (t, row) in enumerate(zip(py, parts, strict=True)):
        start = starts is not None and bool(starts[i])
        if level < 5:
            at_zero = row[level] == zero[level] or start
            new_unit = 0 < level < 5 and (
                bool(np.any(row[:level] != parts[i - 1][:level])) if i > 0 else crosses
            )
        else:
            at_zero = t.second == t.microsecond == 0
            new_unit = False
        if level > 3 and start:
            # A day start (00:00, drawn at the session open) names the day.
            labels.append(t.strftime(ZERO_FORMATS[3]))
        elif at_zero:
            labels.append(t.strftime(ZERO_FORMATS[level]))
        elif new_unit and level in (1, 2):
            labels.append(t.strftime(NEW_UNIT_FORMATS[level]))
        elif new_unit:
            labels.append(t.strftime(ZERO_FORMATS[level]))
        else:
            labels.append(t.strftime(FORMATS[level]))
    if level >= 5:
        # Same number of decimals for each label; drop zeros all share.
        trailing = min(
            (len(x) - len(x.rstrip("0")) for x in labels if "." in x), default=0
        )
        if trailing:
            labels = [x[:-trailing].rstrip(".") if "." in x else x for x in labels]
    offset = py[-1].strftime(OFFSET_FORMATS[level]) if show_offset else ""
    return labels, offset


#####################################################################
# BusdayMap
#####################################################################


def _format_hours(intervals: list[tuple[float, float]]) -> str:
    """Return intervals as ``(9, 17)``, or ``[(9, 12), (13, 17)]`` for several."""
    pairs = [f"({s:g}, {e:g})" for s, e in intervals]
    return pairs[0] if len(pairs) == 1 else f"[{', '.join(pairs)}]"


def _format_bushours(bushours: dict[int, list[tuple[float, float]]]) -> str:
    """Return *bushours* in the shortest input form that gives them."""
    if all(bushours[i] == bushours[0] for i in range(7)):
        return _format_hours(bushours[0])
    days = [
        f"{WEEKDAYS[i]!r}: {_format_hours(bushours[i])}"
        for i in range(7)
        if bushours[i]
    ]
    return "{" + ", ".join(days) + "}"


class BusdayMap:
    """Map datetimes to business time and back, for any plotting library.

    Hold the business schedule: business hours, business days and, in data
    mode, the gaps in the data. `BusdayScale` uses it for Matplotlib, and
    the adapter modules (`busdayaxis.plotly` and others) use it for other
    libraries. Datetimes are naive wall-clock time; time-zone-aware
    datetimes are read in UTC, with a warning.

    Parameters
    ----------
    bushours : tuple, list of tuple or dict, optional
        Business hours: one ``(start, end)`` interval or a list of intervals
        for every day, or a dict from weekday to intervals. See
        `BusdayScale`.
    weekmask : str, array_like or None, optional
        Which weekdays are business days, as for `numpy.is_busday`. If None,
        Monday to Friday, or as `BusdayScale` describes for a dict
        *bushours* and for data mode.
    holidays : array_like or None, optional
        Dates that are not business days, whatever the *weekmask*.
    busdaycal : numpy.busdaycalendar or None, optional
        Calendar of business days. If given, *weekmask* and *holidays* are
        ignored.
    data : array_like or None, optional
        Data mode: the data whose gaps the axis leaves out. As for
        `BusdayScale`, except that ``"auto"`` needs a plot and so is not
        accepted here. If None, no data mode.
    spacing : {"time", "equal"}, optional
        Width of a step between two data points in data mode. Without
        *data*, it has no effect until `with_data` gives data.
    maxgap : float, datetime.timedelta, numpy.timedelta64 or None, optional
        Steps longer than *maxgap* are gaps in data mode. Measured in
        business time, not calendar time: a float is in units of 24 business
        hours (one unit of the axis); a timedelta counts business hours. If
        None, found from the steps; see `BusdayScale`.

    Raises
    ------
    ValueError
        If *bushours* has an interval outside 0 to 24, intervals that
        overlap, a weekday twice or no business hours in the whole week, if
        no business day of *weekmask* has business hours, if *data* is a
        string, if *spacing* is not ``"time"`` or ``"equal"``, or if *maxgap*
        is not positive.

    Warns
    -----
    UserWarning
        If the datetimes are time-zone-aware, or if *data* has fewer than
        two distinct points.

    Examples
    --------

    .. code-block:: python

        bmap = busdayaxis.BusdayMap(bushours=(9, 17), data=dates, spacing="equal")
        x = bmap.to_busday(dates)       # positions for any plotting library
        bmap.from_busday(x)             # and back to datetimes
    """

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
        data: ArrayLike | None = None,
        spacing: str = "time",
        maxgap: float | dt.timedelta | np.timedelta64 | None = None,
    ) -> None:
        if spacing not in SPACINGS:
            raise ValueError(f"spacing must be 'time' or 'equal', got {spacing!r}")
        if isinstance(data, str):
            raise ValueError(f"data must be array-like or None, got {data!r}")
        self._spacing = spacing
        self._maxgap = None if maxgap is None else to_days(maxgap)
        if self._maxgap is not None and self._maxgap <= 0:
            raise ValueError(f"maxgap must be positive, got {maxgap!r}")

        self._bushours = _normalize_bushours(bushours)
        self._weights = _total_durations(self._bushours)
        if not self._weights.any():
            raise ValueError(
                f"bushours: the week has no business hours, got {bushours!r}"
            )
        busday_kwargs: dict = {}
        if busdaycal is not None:
            busday_kwargs.update(split_busdaycal(busdaycal))
        else:
            if weekmask is None:
                # Mapping form: days with active intervals are business days.
                # Data mode: the data decides which days stay.
                if isinstance(bushours, Mapping):
                    weekmask = "".join(
                        "1" if self._bushours[i] else "0" for i in range(7)
                    )
                elif data is not None:
                    weekmask = _data_weekmask(to_datetime64(data).ravel())
                else:
                    weekmask = "1111100"
            busday_kwargs["weekmask"] = weekmask
            if holidays is not None:
                busday_kwargs["holidays"] = _normalize_holidays(holidays)
        # A weekday without business hours is closed, whatever the weekmask
        # says: as a business day it would get ticks that share one position.
        given = cast(Any, busday_kwargs["weekmask"])  # any form numpy accepts
        weekmask_on = np.busdaycalendar(weekmask=given).weekmask
        is_open = np.asarray(weekmask_on, dtype=bool) & (self._weights > 0)
        if not is_open.any():
            raise ValueError(
                "weekmask and bushours: no business day has business hours, got "
                f"weekmask {busday_kwargs['weekmask']!r} and bushours {bushours!r}"
            )
        busday_kwargs["weekmask"] = "".join("1" if on else "0" for on in is_open)
        self._busday_kwargs = busday_kwargs
        self._calendar_days, self._cumulative = _build_weighted_calendar(
            self._weights, **busday_kwargs
        )
        self._knots: Knots | None = None
        self._data: NDArray[np.datetime64] | None = None
        if data is not None:
            self._set_data(to_datetime64(data).ravel())

    def __repr__(self) -> str:
        parts = [f"weekmask={self._busday_kwargs['weekmask']!r}"]
        n_holidays = len(self.holidays)
        if n_holidays:
            parts.append(f"holidays={n_holidays} date{'s' * (n_holidays != 1)}")
        parts.append(f"bushours={_format_bushours(self._bushours)}")
        if self.data is not None:
            parts.append(f"data={len(self.data)} points")
            parts.append(f"spacing={self._spacing!r}")
            if self._maxgap is not None:
                parts.append(f"maxgap={self._maxgap:g}")
        return f"BusdayMap({', '.join(parts)})"

    @property
    def weekmask(self) -> NDArray[np.bool_]:
        """Business days of the week, Monday first.

        A copy, in the form of `numpy.busdaycalendar.weekmask`: an array of
        7 bools. A weekday without business hours is False.
        """
        return np.busdaycalendar(weekmask=self._busday_kwargs["weekmask"]).weekmask

    @property
    def holidays(self) -> NDArray[np.datetime64]:
        """Holidays: dates on weekdays of `weekmask` that are not business days.

        A copy, in the form of `numpy.busdaycalendar.holidays`: a sorted
        ``datetime64[D]`` array without duplicates. Holidays on days that
        `weekmask` closes are left out, as numpy does.
        """
        cal = np.busdaycalendar(
            weekmask=self._busday_kwargs["weekmask"],
            holidays=self._busday_kwargs.get("holidays", []),
        )
        return cal.holidays

    @property
    def bushours(self) -> dict[int, list[tuple[float, float]]]:
        """Business hours of each weekday, 0 for Monday to 6 for Sunday.

        A copy: a dict with all 7 weekdays, each with a sorted list of
        ``(start, end)`` intervals in hours since midnight. A weekday without
        business hours has an empty list. The hours apply on the business
        days that `weekmask` and `holidays` give.
        """
        return {wd: list(intervals) for wd, intervals in self._bushours.items()}

    @property
    def spacing(self) -> str:
        """Width of a step between two data points in data mode.

        ``"time"`` or ``"equal"``; see `BusdayMap`. Without data mode it has
        no effect.
        """
        return self._spacing

    @property
    def data(self) -> NDArray[np.datetime64] | None:
        """Data of data mode, or None without data mode.

        A copy of the *data* given to the constructor or to `with_data`, as a
        flat ``datetime64[us]`` array. None also if *data* had fewer than two
        distinct points, which gives no data mode.
        """
        return None if self._data is None else self._data.copy()

    def _set_data(self, data: NDArray[np.datetime64]) -> None:
        self._knots = self._build_knots(data)
        self._data = None if self._knots is None else data.copy()

    def with_data(self, data: ArrayLike) -> BusdayMap:
        """Return a copy in data mode, with the gaps of *data*.

        The weekmask of the copy is that of this map. To get the data-mode
        weekmask (Monday to Friday, plus Saturday or Sunday if the data has
        points on it), pass *data* to the constructor.

        Parameters
        ----------
        data : array_like
            Datetimes whose gaps the axis leaves out.

        Returns
        -------
        BusdayMap
            Copy of this map in data mode.
        """
        new = copy.copy(self)
        new._set_data(to_datetime64(data).ravel())
        return new

    def _build_knots(self, x: NDArray[np.datetime64]) -> Knots | None:
        knots = build_knots(
            x, self._busday(x), maxgap=self._maxgap, spacing=self._spacing
        )
        if knots is None:
            warnings.warn(
                "busdayaxis data mode: fewer than two distinct data points; "
                "no gaps are left out.",
                UserWarning,
                # Name the caller of BusdayMap() or with_data(), which call
                # _set_data, which calls this method.
                stacklevel=4,
            )
        return knots

    def _busday(self, dates: NDArray[np.datetime64]) -> NDArray[np.float64]:
        """Return business time without the data gaps."""
        return _datetime_to_busday_float(
            dates,
            self._bushours,
            self._calendar_days,
            self._cumulative,
            self._weights,
            **self._busday_kwargs,
        )

    def _from_busday(self, values: ArrayLike) -> NDArray[np.datetime64]:
        return _busday_float_to_datetime(
            values, self._bushours, self._calendar_days, self._cumulative
        )

    def to_busday(self, dates: ArrayLike) -> NDArray[np.float64]:
        """Return the axis positions of *dates*.

        Times outside business hours map to the session boundary; in data
        mode, gaps in the data shrink.

        Parameters
        ----------
        dates : array_like
            Datetimes.

        Returns
        -------
        ndarray of float64
            Axis positions, in the shape of *dates*. One unit is 24 hours of
            business time: with ``bushours=(9, 17)``, a business day is 1/3
            wide. ``NaT`` gives ``nan``.
        """
        d = to_datetime64(dates)
        u = self._busday(d.ravel())
        k = self._knots
        if k is not None:
            u = _interp(u, k.bu, k.bv)
        return u.reshape(d.shape)

    def from_busday(self, positions: ArrayLike) -> NDArray[np.datetime64]:
        """Return the datetimes at axis *positions*; the inverse of `to_busday`.

        A position at a session boundary gives the boundary's time.

        Parameters
        ----------
        positions : array_like of float
            Axis positions.

        Returns
        -------
        ndarray of datetime64[us]
            Datetimes, in the shape of *positions*.
        """
        p = np.asarray(positions, dtype=float)
        u = p.ravel()
        k = self._knots
        if k is not None:
            u = _interp(u, k.bv, k.bu)
        return self._from_busday(u).reshape(p.shape)

    def _in_data_gap(
        self, u: NDArray[np.float64]
    ) -> tuple[NDArray[np.bool_], NDArray[np.intp]]:
        """Return which business times lie in a data gap, and the next point."""
        k = self._knots
        if k is None:
            return np.zeros(u.shape, dtype=bool), np.zeros(u.shape, dtype=np.intp)
        nxt = np.searchsorted(k.u, u, side="right")
        prev = np.clip(nxt - 1, 0, len(k.gap) - 1)
        inside = (nxt >= 1) & (nxt < len(k.u)) & k.gap[prev] & (u > k.u[prev])
        return inside, np.clip(nxt, 0, len(k.x) - 1)

    def _snap_to_data(
        self, dates: ArrayLike, *, day_level: bool
    ) -> NDArray[np.datetime64]:
        """Drop dates inside a data gap, or move them to the next data point.

        Parameters
        ----------
        dates : array_like
            Datetimes, for example tick dates.
        day_level : bool
            If True (ticks of a day or longer), a date on a day with data
            moves to the first data point of that day, a date inside a gap
            to the next data point, and a date after the last data day to
            the time of day that the last data day starts; one date per axis
            position stays, and a date that did not move wins. If False, a
            date inside a gap is dropped.

        Returns
        -------
        ndarray of datetime64[us]
            The dates kept. Without data mode, the dates unchanged.
        """
        d = to_datetime64(dates).ravel()
        if self._knots is None or len(d) == 0:
            return d
        u = self._busday(d)
        in_gap, nxt = self._in_data_gap(u)
        if not day_level:
            return d[~in_gap] if np.any(in_gap) else d
        # A day tick on a day with data: the day starts at its first data
        # point. Daily closes at 17:30 then get a tick on each close, not a
        # tick at 00:00, 6.5 hours after the previous close.
        k = self._knots
        days = d.astype("datetime64[D]")
        i = np.searchsorted(k.x, d, side="left")
        j = np.clip(i, 0, len(k.x) - 1)
        early = (i < len(k.x)) & (k.x[j].astype("datetime64[D]") == days)
        # A first point at the session open shares the tick's position: the
        # tick stays at 00:00, where the other modules expect a day start;
        # but not on the first data day, which starts at the first point.
        early &= (k.u[j] > u + 1e-9) | (j == 0)
        in_gap = in_gap | early
        moved = np.where(in_gap, k.x[np.where(early, j, nxt)], d)
        # A day tick after the last data day, where the axis extrapolates:
        # at the time of day that the last data day starts, so that it keeps
        # the spacing of the day ticks on the data.
        last_day = k.x[-1].astype("datetime64[D]")
        last_start = k.x[np.searchsorted(k.x, last_day.astype(k.x.dtype))]
        shifted = d + (last_start - last_day)
        past = (days > last_day) & (d == days)
        past &= self._busday(shifted) > u + 1e-9
        moved = np.where(past, shifted, moved)
        in_gap = in_gap | past
        if not np.any(in_gap):
            return d
        u = self._busday(moved)
        order = np.lexsort((in_gap, u))
        _, first = np.unique(u[order], return_index=True)
        return np.sort(moved[order][first])

    def _filter_ticks(
        self, dates: ArrayLike, *, day_level: bool
    ) -> NDArray[np.datetime64]:
        """Return the tick dates that fall on business time.

        Drop dates on off-days and outside business hours, then apply
        ``_snap_to_data``.

        Parameters
        ----------
        dates : array_like
            Tick dates.
        day_level : bool
            If True (ticks of a day or longer), 00:00 on a business day
            counts as business time.

        Returns
        -------
        ndarray of datetime64[us]
            The dates kept.
        """
        d = to_datetime64(dates).ravel()
        mask = business_mask(
            d, self._bushours, self._busday_kwargs, keep_midnight=day_level
        )
        return self._snap_to_data(d[mask], day_level=day_level)

    def _stretch(self) -> float:
        """Return the axis width per unit of business time outside data gaps.

        1 without data mode and with ``spacing="time"``. With ``"equal"``,
        the typical step over the mean step: random trades get more width
        than their business time.
        """
        k = self._knots
        if k is None:
            return 1.0
        keep = ~k.gap
        time = float(np.diff(k.u)[keep].sum())
        if time <= 0:
            return 1.0
        return float(np.diff(k.v)[keep].sum()) / time

    def _counts(self, lo: np.datetime64, hi: np.datetime64) -> list[float]:
        """Return the span in years, months, business days ... milliseconds."""
        months = (hi.astype("datetime64[M]") - lo.astype("datetime64[M]")).astype(int)
        lo_d, hi_d = lo.astype("datetime64[D]"), hi.astype("datetime64[D]")
        days = float(np.busday_count(lo_d, hi_d, **self._busday_kwargs))
        hours = float(np.diff(self.to_busday(np.array([lo, hi])))[0]) * 24
        seconds = hours * 3600
        return [
            months // 12,
            float(months),
            days,
            hours,
            hours * 60,
            seconds,
            seconds * 1000,
        ]

    def _opens_month(self, dates: NDArray[np.datetime64]) -> NDArray[np.bool_]:
        """Return which day *dates* fall on the first business day of a month.

        A day tick is 00:00 or, in data mode, the first data point of its day.
        """
        days = dates.astype("datetime64[D]")
        first = days.astype("datetime64[M]").astype("datetime64[D]")
        opening = np.busday_offset(first, 0, roll="forward", **self._busday_kwargs)
        return days == opening

    def _gap_days(self) -> NDArray[np.datetime64]:
        """Return the business days whose business time lies in one data gap."""
        k = self._knots
        if k is None:
            return np.array([], dtype="datetime64[D]")
        first, last = k.x[0].astype("datetime64[D]"), k.x[-1].astype("datetime64[D]")
        days = np.arange(first, last + np.timedelta64(1, "D"))
        days = days[np.is_busday(days, **self._busday_kwargs)]
        # A day with data is no gap day: a point at 00:00 before a gap leaves
        # the rest of its day in the gap.
        days = days[~np.isin(days, cast(Any, self._data).astype("datetime64[D]"))]
        # A day runs from its 00:00 to the next 00:00, that is from its open
        # to its close in business time.
        start = self._busday(days.astype("datetime64[us]"))
        end = self._busday((days + np.timedelta64(1, "D")).astype("datetime64[us]"))
        nxt = np.searchsorted(k.u, (start + end) / 2, side="right")
        ok = (nxt >= 1) & (nxt < len(k.u))
        nxt = np.clip(nxt, 1, len(k.u) - 1)
        eps = 1e-9
        inside = (
            ok
            & k.gap[nxt - 1]
            & (k.u[nxt - 1] <= start + eps)
            & (end <= k.u[nxt] + eps)
        )
        return days[inside]

    def _candidates(
        self, lo: np.datetime64, hi: np.datetime64, freq: int, interval: int
    ) -> NDArray[np.datetime64]:
        one = np.timedelta64(1, "D")
        if freq in (YEARLY, MONTHLY):
            unit = "Y" if freq == YEARLY else "M"
            first = lo.astype(f"datetime64[{unit}]")
            starts = np.arange(
                first,
                hi.astype(f"datetime64[{unit}]") + np.timedelta64(1, unit),
                dtype=f"datetime64[{unit}]",
            )
            index = starts.astype(np.int64) + (1970 if unit == "Y" else 0)
            starts = starts[index % interval == 0].astype("datetime64[D]")
            # A year or month that starts on an off-day: its first business day.
            starts = np.busday_offset(starts, 0, roll="forward", **self._busday_kwargs)
            return starts.astype("datetime64[us]")
        if freq == DAILY:
            days = np.arange(
                lo.astype("datetime64[D]"), hi.astype("datetime64[D]") + one
            )
            days = days[np.is_busday(days, **self._busday_kwargs)]
            per_week = int(np.count_nonzero(self.weekmask))
            if interval % per_week == 0:
                # Whole weeks: the first business day of every n-th calendar
                # week, so a holiday does not shift the ticks to other weekdays.
                week = (days - _ANCHOR).astype(np.int64) // 7
                before = np.busday_offset(days, -1, **self._busday_kwargs)
                first = week != (before - _ANCHOR).astype(np.int64) // 7
                keep = first & (week % (interval // per_week) == 0)
                return days[keep].astype("datetime64[us]")
            index = np.busday_count(_ANCHOR, days, **self._busday_kwargs)
            # Data mode: a day inside a data gap is not counted, so that the
            # ticks fall on every n-th day with data, evenly spaced.
            gap_days = self._gap_days()
            if len(gap_days):
                index = index - np.searchsorted(gap_days, days)
                keep = ~np.isin(days, gap_days)
                days, index = days[keep], index[keep]
            return days[index % interval == 0].astype("datetime64[us]")
        unit = _UNIT[freq]
        start = lo.astype(f"datetime64[{unit}]")
        # Multiples of the interval since midnight (hours 0, 6, 12, 18).
        since = int((start - start.astype("datetime64[D]")).astype(np.int64))
        span = int((hi.astype(f"datetime64[{unit}]") - start).astype(np.int64))
        steps = np.arange(-(since % interval), span + interval, interval)
        return (start + steps.astype(f"timedelta64[{unit}]")).astype("datetime64[us]")

    def ticks(
        self,
        start: ArrayLike | None = None,
        end: ArrayLike | None = None,
        *,
        freq: str | None = None,
        fmt: str | None = None,
        minticks: int = 5,
        maxticks: int | None = None,
    ) -> Ticks:
        """Return the ticks between *start* and *end*: dates, positions, labels.

        Work as `matplotlib.dates.AutoDateLocator` and
        `matplotlib.dates.ConciseDateFormatter` do, but measure in business
        time: days count business days, hours count business hours. Ticks
        fall on business time only and, in data mode, outside data gaps.

        Parameters
        ----------
        start, end : datetime-like, array of datetimes or None, optional
            Range of the ticks, in either order. If *start* is an array of
            dates and *end* is None, the first and last date. If both are
            None, the first and last data point in data mode.
        freq : str or None, optional
            Tick frequency: an optional number and a unit, for example
            ``"2h"``, ``"30min"``, ``"100ms"``, ``"D"`` (business days),
            ``"W"`` (the first business day of each calendar week), ``"MS"``
            (month start), ``"QS"`` or ``"YS"``. At most 10 000 ticks.
            If None, chosen from the view, as
            `matplotlib.dates.AutoDateLocator` does.
        fmt : str or None, optional
            strftime format for every label. If None, concise labels, as
            `matplotlib.dates.ConciseDateFormatter` makes them.
        minticks : int, optional
            Fewest ticks for the automatic frequency. If above *maxticks*,
            *maxticks*.
        maxticks : int or None, optional
            Most ticks for the automatic frequency. If None, Matplotlib's
            choice for each frequency (11 or 12).

        Returns
        -------
        Ticks
            The ticks, with four fields:

            - ``dates``: ndarray of datetime64[us], the tick dates.
            - ``positions``: ndarray of float64, their axis positions, as
              `to_busday` gives them.
            - ``labels``: list of str, one label per tick.
            - ``offset``: str, what the labels leave out (for example the
              year and month under day labels); empty if nothing.

        Raises
        ------
        ValueError
            If *freq* is not a valid tick frequency or would give more than
            10 000 ticks, if no range is given, or if *maxticks* is below 1.
        TypeError
            If *start* or *end* holds numbers, not dates.
        """
        if maxticks is not None and maxticks < 1:
            raise ValueError(f"maxticks must be at least 1, got {maxticks!r}")
        lo, hi = _range(self, start, end)
        unit, interval = self._freq(lo, hi, freq, minticks, maxticks)
        if freq is not None:
            # Estimate from business time before the candidates are built.
            count = self._counts(lo, hi)[unit] / interval
            if count > _MAX_FREQ_TICKS:
                raise _TooManyTicksError(
                    f"freq={freq!r} gives about {count:.0f} ticks between "
                    f"{lo} and {hi}, more than {_MAX_FREQ_TICKS}"
                )
        candidates = self._candidates(lo, hi, unit, interval)
        dates = self._filter_ticks(candidates, day_level=unit <= DAILY)
        days = np.array([], dtype="datetime64[us]")
        if unit > DAILY:
            # A tick at each business-day start (00:00, drawn at the session
            # open) carries the day label, as midnight does on a plain axis.
            days = self._candidates(lo, hi, DAILY, 1)
            days = self._filter_ticks(days, day_level=True)
            dates = _first_per_position(self, np.concatenate((days, dates)))
            # The tick step on the axis: equal spacing stretches business time.
            step = interval / _PER_DAY[unit] * self._stretch()
            dates = _clear_day_starts(self, dates, np.isin(dates, days), step)
        # The view by axis position: 00:00 sits on the session open.
        pos = self.to_busday(dates)
        pos_lo, pos_hi = self.to_busday(np.array([lo, hi]))
        eps = 1e-9
        dates = dates[(pos >= pos_lo - eps) & (pos <= pos_hi + eps)]
        if self._knots is not None:
            dates = _clear_crowded(self, dates, days, unit)
        starts = np.isin(dates, days)
        if unit == DAILY:
            starts |= self._opens_month(dates)
        # Millisecond ticks take the labels of seconds, which show the fraction.
        level = min(unit, SECONDLY)
        labels, offset = format_ticks(dates, fmt, level=level, starts=starts)
        return Ticks(
            dates=dates, positions=self.to_busday(dates), labels=labels, offset=offset
        )

    def _freq(
        self,
        lo: np.datetime64,
        hi: np.datetime64,
        freq: str | None,
        minticks: int,
        maxticks: int | None,
    ) -> tuple[int, int]:
        """Return the tick unit and interval for the range *lo* to *hi*.

        *freq* as for `ticks`; if None, chosen as
        `matplotlib.dates.AutoDateLocator` does. ``f"{interval}{FREQ_UNIT[unit]}"``
        gives the same ticks back as *freq*.
        """
        per_week = int(np.count_nonzero(self.weekmask))
        if freq is not None:
            unit, interval = parse_freq(freq)
            if unit == DAILY and re.sub(r"[\d\s]", "", freq) == "W":
                # A week is the business days of one calendar week.
                interval = interval // 5 * per_week
            return unit, interval
        if maxticks is not None:
            # A minticks above maxticks cannot hold; maxticks wins.
            minticks = min(minticks, maxticks)
        unit, interval = MILLISECONDLY, 1
        for unit, num in enumerate(self._counts(lo, hi)):
            if num < minticks:
                continue
            most = _MAXTICKS[unit] if maxticks is None else maxticks
            for interval in _intervals(unit, per_week):
                if num <= interval * (most - 1):
                    break
            break
        return unit, interval

    def gaps(
        self, start: ArrayLike | None = None, end: ArrayLike | None = None
    ) -> NDArray[np.datetime64]:
        """Return where the axis collapses time between *start* and *end*.

        The places are the session closes (end of a session, overnight,
        weekend, holiday) and, in data mode, the middle of each data gap. A
        close inside a data gap is part of that gap and is not returned on
        its own.

        Parameters
        ----------
        start, end : datetime-like, array of datetimes or None, optional
            Range, as for `ticks`.

        Returns
        -------
        ndarray of datetime64[us]
            Sorted datetimes of the places.

        Raises
        ------
        ValueError
            If no range is given.
        TypeError
            If *start* or *end* holds numbers, not dates.
        """
        lo, hi = _range(self, start, end)
        closes = self._session_closes(lo, hi)
        k = self._knots
        if k is None:
            return closes
        u_closes = self._busday(closes)
        in_gap, _ = self._in_data_gap(u_closes)
        idx = np.nonzero(k.gap)[0]
        # A close at the end of a gap shares its business time with the next
        # data point (Tue 17:00 = Wed 09:00): it is part of the gap too.
        ends = k.u[idx + 1]
        in_gap |= np.isclose(u_closes[:, None], ends[None, :], rtol=0, atol=1e-9).any(
            axis=1
        )
        middles = self._from_busday((k.u[idx] + k.u[idx + 1]) / 2)
        middles = middles[(middles >= lo) & (middles <= hi)]
        return np.unique(np.concatenate((closes[~in_gap], middles)))

    def _session_closes(
        self, lo: np.datetime64, hi: np.datetime64
    ) -> NDArray[np.datetime64]:
        one_day = np.timedelta64(1, "D")
        days = np.arange(
            lo.astype("datetime64[D]"),
            hi.astype("datetime64[D]") + one_day,
            dtype="datetime64[D]",
        )
        business_days = days[np.is_busday(days, **self._busday_kwargs)]
        weekdays = _weekday_from_days(business_days)

        def at(day: np.datetime64, hour: float) -> np.datetime64:
            us = round(hour * 3_600_000_000)
            return day.astype("datetime64[us]") + np.timedelta64(us, "us")

        closes: list[np.datetime64] = []
        n = len(business_days)
        for i, (day, wd) in enumerate(zip(business_days, weekdays, strict=True)):
            intervals = self._bushours[int(wd)]
            for j, (_, e) in enumerate(intervals):
                # A close where the next interval opens (12:00 in
                # [(9, 12), (12, 17)]) cuts no time: no gap.
                if j + 1 < len(intervals) and intervals[j + 1][0] == e:
                    continue
                close = at(day, e)
                # An end-of-day close where the next business day opens at the
                # same instant (Mon 24:00 == Tue 00:00) is no gap.
                if j == len(intervals) - 1 and i + 1 < n:
                    nxt = self._bushours[int(weekdays[i + 1])]
                    if nxt and close == at(business_days[i + 1], nxt[0][0]):
                        continue
                if lo <= close <= hi:
                    closes.append(close)
        return np.unique(np.array(closes, dtype="datetime64[us]"))


def _first_per_position(
    bmap: BusdayMap, dates: NDArray[np.datetime64]
) -> NDArray[np.datetime64]:
    """Return one date per axis position, the first given, sorted by date."""
    pos = bmap.to_busday(dates)
    _, first = np.unique(np.round(pos, 12), return_index=True)
    return np.sort(dates[first])


def _clear_crowded(
    bmap: BusdayMap,
    dates: NDArray[np.datetime64],
    days: NDArray[np.datetime64],
    unit: int,
) -> NDArray[np.datetime64]:
    """Drop ticks closer to a neighbour than half the median tick distance.

    In data mode a day that a data gap cuts short keeps only part of its
    width, so its tick can sit next to the following one. Of two such ticks
    the one of the larger unit stays (a year, month or day start before an
    hour tick), then the earlier one.
    """
    if len(dates) < 3:
        return dates
    pos = bmap.to_busday(dates)
    limit = np.median(np.diff(pos)) / 2
    # Rank: 0 year start, 1 month start, 2 day start, 3 any other tick.
    month = dates.astype("datetime64[M]")
    rank = np.full(len(dates), 3)
    rank[np.isin(dates, days) | (unit <= DAILY)] = 2
    if unit <= DAILY:
        rank[bmap._opens_month(dates) | (unit <= MONTHLY)] = 1
        rank[(month.astype(np.int64) % 12 == 0) & (rank == 1)] = 0
    keep = np.ones(len(dates), dtype=bool)
    while True:
        i = np.flatnonzero(keep)
        if len(i) < 3:
            break
        gaps = np.diff(pos[i])
        j = int(np.argmin(gaps))
        if gaps[j] >= limit - 1e-9:
            break
        a, b = i[j], i[j + 1]
        # The later tick goes, unless it is of a larger unit.
        keep[a if rank[b] < rank[a] else b] = False
    return dates[keep]


def _clear_day_starts(
    bmap: BusdayMap,
    dates: NDArray[np.datetime64],
    is_start: NDArray[np.bool_],
    step: float,
) -> NDArray[np.datetime64]:
    """Drop intraday ticks within half a tick *step* of a day-start tick.

    A day starts where the previous one closed, so a 16:00 tick lies one
    business hour before the next day's tick, and their labels collide.
    *step* is the tick interval in axis units.
    """
    if not np.any(is_start):
        return dates
    pos = bmap.to_busday(dates)
    starts = np.sort(pos[is_start])
    # Distance to the nearest day start (searchsorted: no n-by-m matrix).
    i = np.clip(np.searchsorted(starts, pos), 1, len(starts))
    left = np.abs(pos - starts[i - 1])
    right = np.abs(starts[np.minimum(i, len(starts) - 1)] - pos)
    nearest = np.minimum(left, right)
    # At half a step or closer the labels touch: drop.
    keep = is_start | (nearest > step / 2 + 1e-9)
    return dates[keep]


def _zoom_levels(
    busday_map: BusdayMap,
    lo: np.datetime64,
    hi: np.datetime64,
    limit: int,
    *,
    finest: int = MILLISECONDLY,
    freqs: Sequence[str] | None = None,
    fmt: str | None = None,
) -> list[tuple[int, int, Ticks]]:
    """Return ``(unit, interval, ticks)`` of each tick frequency over a range.

    The levels of the zoom-following ticks of the browser adapters: the
    browser picks one level for each view.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    lo, hi : numpy.datetime64
        Range, *lo* first.
    limit : int
        Most ticks of one frequency over the range. A frequency whose
        estimated ticks exceed *limit* is left out.
    finest : int
        Finest unit (``MINUTELY``, ...) if *freqs* is None.
    freqs : sequence of str or None
        Frequencies, coarse to fine, as for `BusdayMap.ticks`. If None, every
        frequency that `BusdayMap.ticks` can choose, years down to *finest*.
    fmt : str or None
        Label format, as for `BusdayMap.ticks`.

    Returns
    -------
    list of tuple of (int, int, Ticks)
        Unit, interval and ticks of each frequency kept, in the order of
        *freqs*. A frequency without ticks in the range is kept.
    """
    if freqs is None:
        per_week = int(np.count_nonzero(busday_map.weekmask))
        freqs = [
            f"{interval}{FREQ_UNIT[unit]}"
            for unit in range(finest + 1)
            for interval in _intervals(unit, per_week)
        ]
    counts = busday_map._counts(lo, hi)
    levels = []
    for freq in freqs:
        unit, interval = busday_map._freq(lo, hi, freq, 1, None)
        # Estimate before building: the candidates cover calendar time, so
        # the finest frequencies of a long range would be slow to build.
        if counts[unit] / interval > limit:
            continue
        ticks = busday_map.ticks(lo, hi, freq=freq, fmt=fmt)
        levels.append((unit, interval, ticks))
    return levels


# ── Collapsed time, for adapters that cut it out of a date axis ──────────────

_ONE_DAY = np.timedelta64(1, "D")
# The frequency code of each tick unit (YEARLY ... SECONDLY), for `parse_freq`.
FREQ_UNIT = ["YS", "MS", "D", "h", "min", "s", "ms"]
# The calendar of BusdayMap covers 1678 to 2261 (datetime64[ns] in pandas);
# adapters clip a view beyond it.
_FIRST_DAY = np.datetime64("1678-01-02", "us")
_LAST_DAY = np.datetime64("2261-12-31", "us")


RANGE_ERROR = (
    "Pass the range: start and end, or start as the plotted dates (end "
    "omitted), or use data mode (BusdayMap(data=dates))."
)


def _title(title: str | None, offset: str) -> str:
    """Return the axis title: *title*, then *offset* after a comma.

    If *title* is None, *offset* alone. Empty if both are empty.
    """
    if title is None:
        return offset
    return f"{title}, {offset}" if offset else title


def _from_numbers(
    value: ArrayLike | None, numbers: str | None, name: str = "start and end"
) -> ArrayLike | None:
    """Return *value* as dates if it holds numbers in the unit *numbers*.

    Numbers are refused if *numbers* is None: numpy would read them as
    microseconds, which puts epoch milliseconds in 1970. The error names the
    parameter *name*.
    """
    if value is None:
        return None
    arr = np.asarray(value)
    # numpy reads an empty list as floats: it is no range, not numbers.
    if arr.dtype.kind not in "iuf" or arr.size == 0:
        return value
    if numbers is None:
        raise TypeError(
            f"{name} must be dates, not numbers (got {value!r}). For "
            "epoch milliseconds, pass np.asarray(x).astype('datetime64[ms]')."
        )
    return np.round(arr).astype("int64").astype(f"datetime64[{numbers}]")


def _view(
    busday_map: BusdayMap,
    start: ArrayLike | None,
    end: ArrayLike | None,
    numbers: str | None = None,
) -> tuple[np.datetime64, np.datetime64] | None:
    """Return the range (first, last) that *start* and *end* give, or None.

    *start* and *end* are datetimes; or *start* is the array of plotted dates
    and *end* is None; or both are None and the map is in data mode, whose
    first and last data point give the range. *numbers* is the unit of
    numbers in *start* and *end* (``"ms"``); if None, numbers raise.
    """
    start = _from_numbers(start, numbers)
    end = _from_numbers(end, numbers)
    if start is not None and end is None:
        dates = to_datetime64(start).ravel()
        dates = dates[~np.isnat(dates)]
        if np.ndim(start) > 0:
            # An array of plotted dates without one date is no range.
            return (dates.min(), dates.max()) if len(dates) > 0 else None
    knots = busday_map._knots
    if start is None and knots is not None:
        start = knots.x[0]
    if end is None and knots is not None:
        end = knots.x[-1]
    if start is None or end is None:
        return None
    lo = cast("np.datetime64", to_datetime64(start)[()])
    hi = cast("np.datetime64", to_datetime64(end)[()])
    if np.isnat(lo) or np.isnat(hi):
        raise ValueError(f"start and end must be dates, got {start!r} and {end!r}")
    return (lo, hi) if lo <= hi else (hi, lo)


def _range(
    busday_map: BusdayMap,
    start: ArrayLike | None,
    end: ArrayLike | None,
    numbers: str | None = None,
) -> tuple[np.datetime64, np.datetime64]:
    """Return the range that *start* and *end* give; raise if there is none."""
    view = _view(busday_map, start, end, numbers)
    if view is None:
        raise ValueError(RANGE_ERROR)
    return view


def _cut_out(
    busday_map: BusdayMap, lo: np.datetime64, hi: np.datetime64
) -> NDArray[np.datetime64]:
    """Return the time the map collapses between *lo* and *hi*.

    The result is an ``(n, 2)`` array of disjoint, sorted ``[start, end]``
    intervals: off-days, off-hours and, in data mode, the cut-out part of
    each gap.
    """
    days = np.arange(
        lo.astype("datetime64[D]") - _ONE_DAY,
        hi.astype("datetime64[D]") + 2 * _ONE_DAY,
        dtype="datetime64[D]",
    )
    on_day = np.is_busday(days, **busday_map._busday_kwargs)
    weekday = _weekday_from_days(days)
    sessions = []
    for day, is_on, wd in zip(days, on_day, weekday, strict=True):
        if not is_on:
            continue
        start = day.astype("datetime64[us]")
        for s, e in busday_map._bushours[int(wd)]:
            sessions.append((start + _hours(s), start + _hours(e)))
    # The complement of the sessions, within the padded days.
    edges = [days[0].astype("datetime64[us]")]
    cuts = []
    for s, e in sessions:
        if s > edges[-1]:
            cuts.append((edges[-1], s))
        edges.append(max(edges[-1], e))
    end_all = days[-1].astype("datetime64[us]") + _ONE_DAY
    if end_all > edges[-1]:
        cuts.append((edges[-1], end_all))

    knots = busday_map._knots
    if knots is not None:
        k = np.nonzero(knots.gap)[0]
        edge = (knots.v[k + 1] - knots.v[k]) / 2
        a = busday_map._from_busday(knots.u[k] + edge)
        b = busday_map._from_busday(knots.u[k + 1] - edge)
        cuts.extend(zip(a, b, strict=True))

    merged: list[list[np.datetime64]] = []
    for s, e in sorted(cuts):
        if merged and s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    out = np.array(merged, dtype="datetime64[us]").reshape(-1, 2)
    out = out[(out[:, 1] > lo) & (out[:, 0] < hi)]
    return out[out[:, 1] > out[:, 0]]


def _hours(h: float) -> np.timedelta64:
    return np.timedelta64(round(h * 3_600_000_000), "us")
