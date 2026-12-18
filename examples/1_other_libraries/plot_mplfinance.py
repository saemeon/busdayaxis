"""mplfinance: gaps in the data itself
===================================

The problem: hourly candles with gaps that no calendar knows about: a
trading halt on Thursday from 11:00 to 14:00, and a Monday with no data. With
dates on the axis (``show_nontrading=True``), each gap is an empty stretch
(top, shaded), next to the nights and the weekend.

The fix: data mode, ``data="auto"``. The busday scale takes the times from
the plotted candles and leaves out every stretch without data, so each gap
keeps the width of one candle (bottom). Set the scale after ``mpf.plot``: the
candles must already be on the axes, and Matplotlib autoscales collections
badly on a non-linear scale set before (see the known limitations). Give the
candles a narrow width: mplfinance sizes them from calendar time, and data
mode reads the corners of each candle, which must stay close to its time.

.. code-block:: python

    mpf.plot(
        df,
        type="candle",
        ax=ax,
        show_nontrading=True,
        update_width_config={"candle_width": 0.6 / 24},  # in days
    )
    ax.set_xscale("busday", data="auto")


Without ``show_nontrading=True`` mplfinance plots row numbers, not dates, and
the busday scale does not apply.
"""

# %%
import itertools

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import mplfinance as mpf
import numpy as np
import pandas as pd

import busdayaxis

rng = np.random.default_rng(3)
hours = pd.date_range("2025-01-08 09:00", "2025-01-14 16:00", freq="h")
hours = hours[(hours.dayofweek < 5) & (hours.hour >= 9) & (hours.hour < 17)]
day = hours.normalize()
halt = (day == "2025-01-09") & (hours.hour >= 11) & (hours.hour < 14)
no_data = day == "2025-01-13"
# Each candle is drawn at the middle of its hour.
times = hours[~halt & ~no_data] + pd.Timedelta(minutes=30)

close = 100 * np.exp(np.cumsum(rng.normal(0, 0.004, len(times))))
open_ = np.r_[100, close[:-1]]
df = pd.DataFrame(
    {
        "Open": open_,
        "High": np.maximum(open_, close) + rng.uniform(0.05, 0.3, len(times)),
        "Low": np.minimum(open_, close) - rng.uniform(0.05, 0.3, len(times)),
        "Close": close,
    },
    index=times,
)
kwargs = {
    "type": "candle",
    "show_nontrading": True,
    "update_width_config": {"candle_width": 0.6 / 24},
}

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharey=True)

mpf.plot(df, ax=ax1, **kwargs)
# Shade the time between candles that are more than one hour apart.
step = pd.Timedelta(hours=1)
for a, b in itertools.pairwise(times):
    if b - a > step:
        ax1.axvspan(a + step / 2, b - step / 2, color="grey", alpha=0.15, lw=0)
ax1.set_xlim(times[0] - step, times[-1] + step)
ax1.xaxis.set_major_locator(mdates.DayLocator())
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%a %d"))
ax1.set_title("Problem: halt (Thu), missing Mon, nights and weekend (shaded)")

mpf.plot(df, ax=ax2, **kwargs)
ax2.set_xscale("busday", data="auto")
ax2.set_xlim(times[0] - step, times[-1] + step)
ax2.xaxis.set_major_locator(busdayaxis.BusdayAutoLocator())
ax2.xaxis.set_major_formatter(busdayaxis.BusdayConciseFormatter())
busdayaxis.mark_gaps(ax2)
ax2.set_title('Fix: ax.set_xscale("busday", data="auto")')
_ = fig.tight_layout()
