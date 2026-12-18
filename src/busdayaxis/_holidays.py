# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Holidays from an exchange calendar, for ``holidays=`` (pandas, no Matplotlib)."""

from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import datetime as dt

    import numpy as np


def holidays_from_exchange(
    calendar: Any,
    start: str | dt.date | np.datetime64,
    end: str | dt.date | np.datetime64,
) -> list[str]:
    """Return the days of the exchange's trading week on which it does not trade.

    The result is the holidays and irregular closures in ``[start, end]``,
    for ``holidays=``. The trading week is the calendar's ``weekmask``
    (Sunday to Thursday for ``XSAU``, for example), or Monday to Friday if
    the calendar has none. Pass the same week to the scale, as
    ``weekmask=calendar.weekmask``, so that the axis keeps the right days.
    The calendar is duck-typed, so neither calendar library is a
    dependency. The function tries
    ``schedule(start_date=, end_date=)`` (``pandas_market_calendars``),
    then ``schedule(start=, end=)``, then ``sessions_in_range(start, end)``
    (``exchange_calendars``).

    Parameters
    ----------
    calendar : exchange_calendars or pandas_market_calendars calendar
        Object with a ``schedule`` method that returns a DataFrame indexed
        by trading day, or a ``sessions_in_range`` method that returns a
        ``DatetimeIndex``.
    start, end : str or datetime-like
        First and last date to scan, for example ``"2024-01-01"``.

    Returns
    -------
    list of str
        Dates ``"YYYY-MM-DD"`` in ``[start, end]`` that are in the trading
        week but are not trading days.

    Raises
    ------
    ValueError
        If *calendar* has neither method.

    Examples
    --------
    With ``exchange_calendars``:

    .. code-block:: python

        import exchange_calendars as xcals
        import busdayaxis

        cal = xcals.get_calendar("XNYS")
        holidays = busdayaxis.holidays_from_exchange(cal, "2025-01-01", "2025-12-31")
        ax.set_xscale("busday", weekmask=cal.weekmask, holidays=holidays)

    With ``pandas_market_calendars``:

    .. code-block:: python

        import pandas_market_calendars as mcal
        import busdayaxis

        cal = mcal.get_calendar("NYSE")
        holidays = busdayaxis.holidays_from_exchange(cal, "2025-01-01", "2025-12-31")
        ax.set_xscale("busday", weekmask=cal.weekmask, holidays=holidays)
    """
    import numpy as np
    import pandas as pd

    start_s = pd.Timestamp(start).strftime("%Y-%m-%d")
    end_s = pd.Timestamp(end).strftime("%Y-%m-%d")

    # Try the known calling conventions in order:
    #   1. pandas_market_calendars: schedule(start_date=, end_date=) → DataFrame
    #   2. generic fallback:        schedule(start=, end=)            → DataFrame
    #   3. exchange_calendars:      sessions_in_range(start, end)     → DatetimeIndex
    trading_index = None
    for kwargs in (
        {"start_date": start_s, "end_date": end_s},
        {"start": start_s, "end": end_s},
    ):
        try:
            result = calendar.schedule(**kwargs)
            trading_index = result.index
            break
        except (TypeError, AttributeError):
            continue

    if trading_index is None:
        with contextlib.suppress(AttributeError):
            trading_index = calendar.sessions_in_range(start_s, end_s)

    if trading_index is None:
        raise ValueError(
            "Could not extract trading sessions from the calendar object. "
            "Expected an exchange_calendars or pandas_market_calendars calendar."
        )

    # Both libraries give the week in a form numpy reads: "1111001" or
    # "Sun Mon Tue Wed Thu".
    weekmask = getattr(calendar, "weekmask", None) or "1111100"
    days = pd.date_range(start_s, end_s)
    in_week = days[np.is_busday(days.values.astype("datetime64[D]"), weekmask=weekmask)]
    trading_dates = {ts.date() for ts in trading_index}
    holidays = [
        d.strftime("%Y-%m-%d") for d in in_week if d.date() not in trading_dates
    ]
    return holidays
