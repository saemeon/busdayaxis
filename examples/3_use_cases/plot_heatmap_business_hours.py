"""Heatmap by business hour (Matplotlib)
=====================================

The problem: a heatmap of trading volume per half hour, for five stocks over
two weeks. On a date axis, the nights and the weekend take three quarters of
the width and stay empty (top).

The fix: the busday scale with ``bushours=(9, 17)``. Every half hour of
trading gets the same width, and ``mark_gaps`` marks where the nights and the
weekend were (bottom).

.. code-block:: python

    ax.pcolormesh(edges, stocks, volume)
    ax.set_xscale("busday", bushours=(9, 17))

"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import busdayaxis

rng = np.random.default_rng(3)
days = pd.bdate_range("2025-01-06", "2025-01-17")
# Cell edges: 09:00, 09:30, ..., 17:00 of each day. Between days, the cell
# from 17:00 to the next 09:00 is the night; its volume is NaN (not drawn).
edges = pd.DatetimeIndex(
    [
        d + pd.Timedelta(minutes=30 * k)
        for d in days + pd.Timedelta(hours=9)
        for k in range(17)
    ]
)
stocks = ["A", "B", "C", "D", "E"]
night = np.r_[np.diff(edges) > pd.Timedelta(minutes=30)]
# U-shaped volume over the day: high at the open and the close.
slot = np.tile(np.r_[np.arange(16), -1], len(days))[:-1]
shape = 1 + ((slot - 7.5) / 7.5) ** 2
volume = shape * rng.gamma(4, 1, (len(stocks), len(slot)))
volume[:, night] = np.nan

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 5.5), layout="constrained")
for ax in (ax1, ax2):
    mesh = ax.pcolormesh(edges, np.arange(len(stocks) + 1), volume, cmap="viridis")
    ax.set_yticks(np.arange(len(stocks)) + 0.5, stocks)
ax1.set_title("Problem: nights and the weekend take most of the width")
ax2.set_xscale("busday", bushours=(9, 17))
busdayaxis.mark_gaps(ax2)
ax2.set_title('Fix: ax.set_xscale("busday", bushours=(9, 17))')
fig.colorbar(mesh, ax=(ax1, ax2), label="volume")
