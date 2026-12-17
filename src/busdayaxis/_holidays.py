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
    """Return non-trading weekdays as ISO date strings for ``holidays=``.

    Extracts trading days from an ``exchange_calendars`` or
    ``pandas_market_calendars`` calendar object and returns all weekdays in
    ``[start, end]`` that are *not* trading days — i.e. the holidays and
    irregular closures you can pass directly to ``holidays=``.

    The function duck-types the calendar object and tries all known calling
    conventions, so no hard dependency on either library is introduced:
    ``pandas_market_calendars`` uses ``schedule(start_date=, end_date=)``,
    while ``exchange_calendars`` exposes ``sessions_in_range(start, end)``.

    Parameters
    ----------
    calendar : exchange_calendars or pandas_market_calendars calendar
        Any object that exposes either a ``schedule()`` method returning a
        DataFrame (``pandas_market_calendars`` style) or a
        ``sessions_in_range()`` method returning a ``DatetimeIndex``
        (``exchange_calendars`` style).
    start, end : str or datetime-like
        Inclusive date range to scan (e.g. ``"2024-01-01"``).

    Returns
    -------
    list[str]
        ISO date strings (``"YYYY-MM-DD"``) of weekdays in ``[start, end]``
        that are not trading sessions.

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
