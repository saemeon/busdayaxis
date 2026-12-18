"""Weekly and Monthly Candles
==========================

pandas groups daily prices into weeks or months. On a busday axis, a candle
fills the business days of its period: place its edges in business time with
``BusdayMap.to_busday`` and ``BusdayMap.from_busday``. A week with a holiday
then gets a narrower candle. Daily prices on NYSE trading days, January to
June 2025.

Core code:

.. code-block:: python

    p0, p1 = bmap.to_busday(first_day), bmap.to_busday(last_day + 1 day)
    left, right = bmap.from_busday([p0 + 0.1 * (p1 - p0), p1 - 0.1 * (p1 - p0)])
    ax.bar(left, close - open_, bottom=open_, width=right - left, align="edge")

"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import busdayaxis

holidays = ["2025-01-01", "2025-01-09", "2025-01-20", "2025-02-17", "2025-04-18",
            "2025-05-26", "2025-06-19"]  # fmt: skip
bmap = busdayaxis.BusdayMap(holidays=holidays)
days = pd.bdate_range("2025-01-01", "2025-06-30", freq="C", holidays=holidays)

rng = np.random.default_rng(7)
close = pd.Series(100 * np.cumprod(1 + rng.normal(0.001, 0.012, len(days))), days)
daily = pd.DataFrame({"open": close.shift(1).fillna(100), "close": close})
daily["high"] = daily[["open", "close"]].max(axis=1) * 1.006
daily["low"] = daily[["open", "close"]].min(axis=1) * 0.994


def candles(ax, rule, title):
    """Draw one candle per period of *rule*, over its business days."""
    groups = daily.groupby(pd.Grouper(freq=rule))
    ohlc = groups.agg(
        {"open": "first", "high": "max", "low": "min", "close": "last"}
    ).dropna()
    first = groups.apply(lambda g: g.index.min()).loc[ohlc.index]
    last = groups.apply(lambda g: g.index.max()).loc[ohlc.index]
    p0 = bmap.to_busday(first.to_numpy())
    p1 = bmap.to_busday((last + pd.Timedelta(days=1)).to_numpy())
    left = bmap.from_busday(p0 + 0.1 * (p1 - p0))
    right = bmap.from_busday(p1 - 0.1 * (p1 - p0))
    mid = bmap.from_busday((p0 + p1) / 2)
    up = ohlc["close"] >= ohlc["open"]
    ax.vlines(mid, ohlc["low"], ohlc["high"], color="black", linewidth=0.8)
    ax.bar(
        left,
        (ohlc["close"] - ohlc["open"]).abs(),
        bottom=ohlc[["open", "close"]].min(axis=1),
        width=right - left,
        align="edge",
        color=np.where(up, "tab:green", "tab:red"),
        zorder=3,
    )
    ax.set_xscale("busday", holidays=holidays)
    ax.set_title(title)


fig, (ax_week, ax_month) = plt.subplots(2, 1, figsize=(10, 6))
candles(ax_week, "W-FRI", "Weekly candles: weeks with a holiday are narrower")
candles(ax_month, "MS", "Monthly candles")
fig.tight_layout()
