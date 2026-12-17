"""# mplfinance

mplfinance draws on Matplotlib axes that you pass in (``ax=``, external
axes). By default it plots row numbers, not dates; pass
``show_nontrading=True`` so it plots dates, then set the busday scale. Set the
scale after ``mpf.plot``: like ``Axes.vlines``, the candles are collections,
which Matplotlib autoscales badly on a non-linear scale set before (see the
known limitations). mplfinance sizes the candles from calendar time, nights
and weekends included; give their width in days with ``update_width_config``.

Hourly candles from 09:00 to 17:00 on weekdays; each opens at the previous
close, so the price does not move off-hours. On the plain axis (top) nights
and the weekend are empty stretches (shaded); the busday scale (bottom)
leaves them out.

Core code:

```python
mpf.plot(
    df,
    type="candle",
    ax=ax,
    show_nontrading=True,
    update_width_config={"candle_width": 0.6 / 24},
)
ax.set_xscale("busday", bushours=(9, 17))
```
"""

# %%
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import mplfinance as mpf
import numpy as np
import pandas as pd

import busdayaxis

OPEN, CLOSE = 9, 17
rng = np.random.default_rng(3)
index = pd.date_range("2025-01-08 09:00", "2025-01-14 16:00", freq="h")
index = index[(index.dayofweek < 5) & (index.hour >= OPEN) & (index.hour < CLOSE)]
close = 100 * np.exp(np.cumsum(rng.normal(0, 0.004, len(index))))
open_ = np.r_[100, close[:-1]]
df = pd.DataFrame(
    {
        "Open": open_,
        "High": np.maximum(open_, close) + rng.uniform(0.05, 0.3, len(index)),
        "Low": np.minimum(open_, close) - rng.uniform(0.05, 0.3, len(index)),
        "Close": close,
    },
    # Each candle is drawn at the middle of its hour.
    index=index + pd.Timedelta(minutes=30),
)


def shade_off_time(ax: plt.Axes) -> None:
    """Shade nights and weekends on a plain date axis."""
    hour = pd.Timedelta(hours=1)
    for day in pd.date_range(index[0].normalize(), index[-1].normalize()):
        spans = [(0, 24)] if day.dayofweek >= 5 else [(0, OPEN), (CLOSE, 24)]
        for a, b in spans:
            ax.axvspan(day + a * hour, day + b * hour, color="grey", alpha=0.15, lw=0)
    ax.set_xlim(index[0], index[-1] + hour)


fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharey=True)
kwargs = {
    "type": "candle",
    "show_nontrading": True,
    "update_width_config": {"candle_width": 0.6 / 24},
}

mpf.plot(df, ax=ax1, **kwargs)
shade_off_time(ax1)
ax1.xaxis.set_major_locator(mdates.DayLocator())
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%a %d"))
ax1.set_title("mplfinance, show_nontrading=True, plain date axis")

mpf.plot(df, ax=ax2, **kwargs)
ax2.set_xscale("busday", bushours=(OPEN, CLOSE))
busdayaxis.mark_gaps(ax2)
ax2.set_title(f'then ax.set_xscale("busday", bushours=({OPEN}, {CLOSE}))')
_ = fig.tight_layout()
