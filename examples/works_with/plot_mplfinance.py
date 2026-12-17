"""# mplfinance

mplfinance draws on Matplotlib axes that you pass in (``ax=``, external
axes). By default it plots row numbers, not dates; pass
``show_nontrading=True`` so it plots dates, then set the busday scale. Set the
scale after ``mpf.plot``: like ``Axes.vlines``, the candles are collections,
which Matplotlib autoscales badly on a non-linear scale set before (see the
known limitations). mplfinance sizes the candles from calendar time, nights
and weekends included; give their width in days with ``update_width_config``.

Core code:

```python
mpf.plot(
    df,
    type="candle",
    ax=ax,
    volume=ax_vol,
    show_nontrading=True,
    update_width_config={"candle_width": 0.6 / 24, "volume_width": 0.6 / 24},
)
for a in (ax, ax_vol):
    a.set_xscale("busday", bushours=(9, 17))
```
"""

# %%
import matplotlib.pyplot as plt
import mplfinance as mpf
import numpy as np
import pandas as pd

import busdayaxis

rng = np.random.default_rng(3)
index = pd.date_range("2025-01-08", "2025-01-15", freq="h")
index = index[(index.dayofweek < 5) & (index.hour >= 9) & (index.hour < 17)]
close = 100 * np.exp(np.cumsum(rng.normal(0, 0.004, len(index))))
open_ = np.r_[100, close[:-1]]
df = pd.DataFrame(
    {
        "Open": open_,
        "High": np.maximum(open_, close) + rng.uniform(0.05, 0.3, len(index)),
        "Low": np.minimum(open_, close) - rng.uniform(0.05, 0.3, len(index)),
        "Close": close,
        "Volume": rng.integers(1_000, 5_000, len(index)),
    },
    index=index,
)

fig, (ax, ax_vol) = plt.subplots(
    2, 1, figsize=(8, 5), sharex=True, gridspec_kw={"height_ratios": [3, 1]}
)
mpf.plot(
    df,
    type="candle",
    ax=ax,
    volume=ax_vol,
    show_nontrading=True,
    update_width_config={"candle_width": 0.6 / 24, "volume_width": 0.6 / 24},
)
for a in (ax, ax_vol):
    a.set_xscale("busday", bushours=(9, 17))
busdayaxis.mark_gaps(ax)
ax.set_title("mplfinance, show_nontrading=True, busday scale")
_ = fig.tight_layout()
