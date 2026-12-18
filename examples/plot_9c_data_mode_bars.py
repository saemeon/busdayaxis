"""Data Mode with Bars and Unknown Holidays
========================================

Daily data often misses days that no calendar setting names: a local
holiday, a closed exchange, a missing delivery. With the default busday
scale, each of these days is an empty slot. In data mode the slot is gone.

Bars and scatter points count too: ``data="auto"`` reads bars by their
centre. Half a typical step next to each data point stays to scale, so a bar
next to a gap keeps its shape.

You can also pass the data yourself, for example when the axes show other
artists (reference lines, spans) that should not count:
``ax.set_xscale("busday", data=dates)``.

Core code:

.. code-block:: python

    ax.bar(dates, values)
    ax.set_xscale("busday", data="auto")

"""

# %%
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import busdayaxis

rng = np.random.default_rng(1)

days = pd.bdate_range("2025-04-14", "2025-05-09")
missing = pd.to_datetime(["2025-04-18", "2025-04-21", "2025-05-01"])  # not passed
days = days.difference(missing)
flows = rng.normal(0, 1, len(days))
colours = np.where(flows >= 0, "tab:blue", "tab:red")

fig, axes = plt.subplots(3, 1, figsize=(9, 8), sharey=True)
fig.suptitle("Daily bars: days without data", fontsize=14)

settings = [
    ("scale='busday' (weekends only)", {}),
    ("scale='busday', data='auto'", {"data": "auto"}),
    (
        "scale='busday', data='auto', spacing='equal'",
        {"data": "auto", "spacing": "equal"},
    ),
]
for ax, (title, kwargs) in zip(axes, settings, strict=True):
    ax.bar(days, flows, color=colours, width=0.8)
    ax.axhline(0, color="k", linewidth=0.8)  # x in axes coordinates: not data
    ax.set_xscale("busday", **kwargs)
    ax.xaxis.set_major_locator(busdayaxis.WeekdayLocator(byweekday=mdates.MO))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%a %d %b"))
    if kwargs:
        busdayaxis.mark_gaps(ax, style="broken")
    ax.set_title(title)
    ax.set_ylabel("Flow")

_ = plt.tight_layout()
