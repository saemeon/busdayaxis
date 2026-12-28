"""New Data Arrives
================

In data mode the axis leaves out the gaps that the data shows. It knows only
the data it was set with: after new points arrive, set the scale again, or
their nights and halts stay in.
For the other libraries, make the map again from all dates
(``BusdayMap(data=dates)``) and set the axis again with it. Hourly prices,
09:00 to 17:00; the new data has a halt on Thursday afternoon.
"""

# %%
# The data so far
# ---------------

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import busdayaxis  # noqa: F401  # registers the "busday" scale

rng = np.random.default_rng(5)
stamps = pd.date_range("2025-01-06", "2025-01-11", freq="h")
dates = stamps[(stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17)]
halt = (dates.day == 9) & (dates.hour >= 13)
dates = dates[~halt]
prices = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))
old = dates < "2025-01-09"

fig, ax = plt.subplots(figsize=(10, 3))
ax.plot(dates[old], prices[old], marker=".")
ax.set_xscale("busday", data="auto")
ax.set_title('Up to Wednesday: set_xscale("busday", data="auto")')

# %%
# New points arrive
# -----------------
#
# The same chart, updated: new data on the line, then the scale set again.

fig, ax = plt.subplots(figsize=(10, 3))
(line,) = ax.plot(dates[old], prices[old], marker=".")
ax.set_xscale("busday", data="auto")

line.set_data(dates, prices)
ax.relim()
ax.autoscale_view()
ax.set_xscale("busday", data="auto")  # again, for the gaps of the new data
_ = ax.set_title(
    "Up to Friday, scale set again: new nights and the Thursday halt left out"
)
