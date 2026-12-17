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
    """Return the weekdays on which an exchange does not trade.

    The result is the holidays and irregular closures in ``[start, end]``,
    for ``holidays=``. The calendar is duck-typed, so neither calendar
    library is a dependency. The function tries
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
        Dates ``"YYYY-MM-DD"`` of the weekdays in ``[start, end]`` that are
        not trading days.

    Raises
    ------
    ValueError
        If *calendar* has neither method.

    Examples
    --------
    With ``exchange_calendars``:

    ```python
    import exchange_calendars as xcals
    import busdayaxis

    cal = xcals.get_calendar("XNYS")
    holidays = busdayaxis.holidays_from_exchange(cal, "2025-01-01", "2025-12-31")
    ax.set_xscale("busday", holidays=holidays)
    ```

    With ``pandas_market_calendars``:

    ```python
    import pandas_market_calendars as mcal
    import busdayaxis

    cal = mcal.get_calendar("NYSE")
    holidays = busdayaxis.holidays_from_exchange(cal, "2025-01-01", "2025-12-31")
    ax.set_xscale("busday", holidays=holidays)
    ```
    """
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

    trading_dates = {ts.date() for ts in trading_index}
    return [
        d.strftime("%Y-%m-%d")
        for d in pd.bdate_range(start_s, end_s)
        if d.date() not in trading_dates
    ]
