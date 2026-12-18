"""Problem with Non-Linear Scales and vlines
=========================================

If a non-linear x scale (``"busday"`` or ``"log"``, for example) is set
*before* ``Axes.vlines``, Matplotlib can expand the axis limits too far and
try to make a very large number of ticks. The cause seems to be how
autoscaling handles the ``LineCollection`` of ``vlines``; it is not specific
to ``busday``.

Workarounds
-----------

- Call ``vlines`` before you set the scale.
- Or set the x limits before you call ``vlines``.

If you know the cause or a fix, please contact the author.
"""

# %%
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import busdayaxis

dates = pd.bdate_range("2025-01-01", periods=20)
returns = np.random.default_rng(42).normal(0, 0.01, len(dates))

# %%
# This works
fig, ax = plt.subplots()
ax.vlines(dates, 90, 110, linewidth=1, color="black", zorder=3)
ax.set_xscale("log")
ax.xaxis.set_major_locator(mdates.DayLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%a %d"))
ax.scatter(dates, returns)

# %%
# This works
fig, ax = plt.subplots()
ax.set_xscale("log")
ax.xaxis.set_major_locator(mdates.DayLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%a %d"))
ax.scatter(dates, returns)

# %%
# This works
fig, ax = plt.subplots()
ax.set_xscale("busday")
ax.xaxis.set_major_locator(busdayaxis.DayLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%a %d"))
ax.scatter(dates, returns)


# %%
# This does not work
fig, ax = plt.subplots()
ax.set_xscale("log")
ax.xaxis.set_major_locator(mdates.DayLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%a %d"))
ax.vlines(dates, 90, 110)
ax.scatter(dates, returns)


# %%
# This does not work
fig, ax = plt.subplots()
ax.set_xscale("busday")
ax.xaxis.set_major_locator(mdates.DayLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%a %d"))
ax.vlines(dates, 90, 110)
ax.scatter(dates, returns)


# %%
# This works
fig, ax = plt.subplots()
ax.set_xscale("busday")
ax.xaxis.set_major_locator(mdates.DayLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%a %d"))
ax.set_xlim(dates.min(), dates.max())
ax.vlines(dates, 90, 110)
ax.scatter(dates, returns)
