"""Histogram of events in business time (seaborn)
==============================================

The problem: the times of support tickets over one week, all within office
hours (08:00 to 18:00). ``sns.histplot`` makes bins of equal calendar time,
so most bins cover nights or the weekend and stay empty, and the bars of the
office hours are thin (top).

The fix: set the busday scale before ``histplot``. seaborn computes the bins
on the axis scale, so every bin covers the same business time: 50 bins of
one business hour each (bottom). Set after ``histplot``, the scale would only
squeeze the empty bins to zero width.

.. code-block:: python

    ax.set_xscale("busday", bushours=(8, 18))
    sns.histplot(x=times, bins=50, ax=ax)

"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

import busdayaxis

busday_map = busdayaxis.BusdayMap(bushours=(8, 18))
rng = np.random.default_rng(11)
# Ticket times: uniform in business time, so the same rate in every office
# hour; from_busday turns positions back into dates.
lo, hi = busday_map.to_busday(pd.to_datetime(["2025-01-06 08:00", "2025-01-10 18:00"]))
times = pd.Series(
    busday_map.from_busday(np.sort(rng.uniform(lo, hi, 400))), name="ticket time"
)

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 5.5), layout="constrained")
sns.histplot(x=times, bins=50, ax=ax1)
ax1.set_title("Problem: most bins cover nights")

ax2.set_xscale("busday", bushours=(8, 18))
sns.histplot(x=times, bins=50, ax=ax2)
busdayaxis.mark_gaps(ax2)
ax2.set_title('Fix: ax.set_xscale("busday", bushours=(8, 18)) before histplot')
