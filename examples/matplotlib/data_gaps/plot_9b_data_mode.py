"""Leave Out the Time Without Data
===============================

In data mode, the axis takes the collapsed time from the data, not from
settings. Each step between two data points that is clearly larger than the
typical step is a gap: the axis cuts it down to one typical step.

- ``data="auto"`` reads the x values of the artists on the axes. Set the
  scale after you plot.
- ``spacing="time"`` (default) keeps the steps proportional to time.
- ``spacing="equal"`` gives every entry the same width: one entry after the
  other, as on a discontinuous time axis.

The data below has 30-minute prices in the morning, hourly prices in the
afternoon, no data at lunch, a half day on Wednesday and an outage on
Thursday. No ``bushours``, ``weekmask`` or ``holidays`` are set.

Core code:

.. code-block:: python

    ax.plot(dates, prices)
    ax.set_xscale("busday", data="auto")                   # proportional to time
    ax.set_xscale("busday", data="auto", spacing="equal")  # one entry after the other

"""

# %%
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import busdayaxis

rng = np.random.default_rng(0)

stamps = []
for day in pd.date_range("2025-01-06", "2025-01-13", freq="D"):
    if day.weekday() >= 5 or day.day == 9:  # weekend; outage on Thursday 9
        continue
    stamps.extend(pd.date_range(day + pd.Timedelta(hours=9), periods=6, freq="30min"))
    if day.day != 8:  # half day on Wednesday 8
        stamps.extend(pd.date_range(day + pd.Timedelta(hours=13), periods=4, freq="h"))
dates = pd.DatetimeIndex(stamps)
prices = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))

fig, axes = plt.subplots(3, 1, figsize=(9, 9), sharey=True)
fig.suptitle("Data mode: the axis leaves out the time without data", fontsize=14)

ax = axes[0]
ax.plot(dates, prices, marker=".", linewidth=1)
ax.set_title("Calendar time (scale='linear')")
ax.xaxis.set_major_locator(mdates.DayLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%a %d"))

for ax, spacing in zip(axes[1:], ["time", "equal"], strict=True):
    ax.plot(dates, prices, marker=".", linewidth=1)
    ax.set_xscale("busday", data="auto", spacing=spacing)
    ax.xaxis.set_major_locator(busdayaxis.HourLocator(byhour=[9, 13]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%a\n%H:%M"))
    busdayaxis.mark_gaps(ax, alpha=0.6)
    ax.set_title(f"scale='busday', data='auto', spacing='{spacing}'")

for ax in axes:
    ax.set_ylabel("Price")

_ = plt.tight_layout()

# %%
# Combine with explicit settings
# ------------------------------
#
# The explicit settings apply first, then the data mode cuts the gaps that
# remain. Here ``bushours=[(9, 12), (13, 17)]`` collapses the nights and the
# lunch break by rule; the data mode removes only Thursday's outage, which no
# rule knows about. ``maxgap`` sets the smallest step that counts as a gap,
# in business time.

fig, ax = plt.subplots(figsize=(9, 3.5))
ax.plot(dates, prices, marker=".", linewidth=1)
ax.set_xscale(
    "busday",
    bushours=[(9, 12), (13, 17)],
    weekmask="1111100",
    data="auto",
    maxgap=pd.Timedelta(hours=4),
)
ax.xaxis.set_major_locator(busdayaxis.DayLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%a %d"))
busdayaxis.mark_gaps(ax, alpha=0.6)
ax.set_title("bushours=[(9, 12), (13, 17)], data='auto', maxgap=4 h")
ax.set_ylabel("Price")
_ = plt.tight_layout()
