"""Time on the y axis (Matplotlib)
===============================

The problem: an order log of three trading venues, with time going down the
page, as in a log viewer. On a date axis, the nights take most of the height
and the orders of one day crowd into a thin band (left).

The fix: the busday scale on the y axis, ``ax.set_yscale("busday", ...)``.
Each trading day gets the same height (right).

.. code-block:: python

    ax.set_yscale("busday", bushours=(9, 17.5))
    ax.invert_yaxis()

"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import busdayaxis  # noqa: F401  (registers the busday scale)

rng = np.random.default_rng(5)
days = pd.bdate_range("2025-01-06", "2025-01-08")
venues = ["Venue A", "Venue B", "Venue C"]
orders = []
for day in days:
    for i in range(len(venues)):
        n = rng.integers(15, 30)
        minutes = np.sort(rng.uniform(0, 8.5 * 60, n))
        times = day + pd.Timedelta(hours=9) + pd.to_timedelta(minutes, unit="min")
        orders.append(pd.DataFrame({"time": times, "venue": i}))
df = pd.concat(orders)
jitter = rng.uniform(-0.25, 0.25, len(df))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8, 6), layout="constrained")
for ax in (ax1, ax2):
    ax.scatter(df["venue"] + jitter, df["time"], s=8)
    ax.set_xticks(range(len(venues)), venues)
ax1.invert_yaxis()
ax1.set_title("Problem: nights take\nmost of the height")
ax2.set_yscale("busday", bushours=(9, 17.5))
ax2.invert_yaxis()
ax2.set_title('Fix: ax.set_yscale("busday",\nbushours=(9, 17.5))')
