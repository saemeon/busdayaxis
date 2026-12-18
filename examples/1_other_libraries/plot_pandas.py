"""pandas .plot: nights in an intraday chart
=========================================

The problem: an hourly price that moves only from 09:00 to 17:00 on weekdays.
On a date axis, nights and the weekend take most of the width and show as
flat plateaus (top, shaded); the trading hours are squeezed.

The fix: set the busday scale with the business hours (bottom). Each trading
hour gets the same width.

.. code-block:: python

    series.plot(ax=ax, x_compat=True)
    ax.set_xscale("busday", bushours=(9, 17))


Pass ``x_compat=True``. For a regular index (business days or hourly data,
with or without ``index.freq``) pandas plots periods instead of dates, and the
busday axis then shows the wrong dates; the scale warns when it gets periods.
"""

# %%
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import busdayaxis

OPEN, CLOSE = 9, 17
index = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="h")
moving = (index.dayofweek < 5) & (index.hour > OPEN) & (index.hour <= CLOSE)
steps = np.random.default_rng(2).normal(0, 0.003, len(index)) * moving
series = pd.Series(100 * np.exp(np.cumsum(steps)), index=index, name="price")


def shade_off_time(ax: plt.Axes) -> None:
    """Shade nights and weekends on a plain date axis."""
    hour = pd.Timedelta(hours=1)
    for day in pd.date_range(index[0].normalize(), index[-1].normalize()):
        spans = [(0, 24)] if day.dayofweek >= 5 else [(0, OPEN), (CLOSE, 24)]
        for a, b in spans:
            ax.axvspan(day + a * hour, day + b * hour, color="grey", alpha=0.15, lw=0)
    ax.set_xlim(index[0], index[-1])


fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharey=True)

series.plot(ax=ax1, x_compat=True)
shade_off_time(ax1)
ax1.xaxis.set_major_locator(mdates.DayLocator())
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%a %d"))
ax1.set_title("Problem: nights and the weekend (shaded) as plateaus")

series.plot(ax=ax2, x_compat=True)
ax2.set_xscale("busday", bushours=(OPEN, CLOSE))
busdayaxis.mark_gaps(ax2)
ax2.set_title(f'Fix: ax.set_xscale("busday", bushours=({OPEN}, {CLOSE}))')
_ = fig.tight_layout()
