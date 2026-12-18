"""seaborn.objects: nights and a weekend in an intraday chart
==========================================================

The problem: an hourly price, traded from 09:00 to 17:00 on weekdays. On a
date axis, ``so.Plot`` draws long straight lines across each night and the
weekend (top, shaded).

The fix: the scale ``busdayaxis.seaborn.Busday``, set like ``so.Temporal``
(bottom). seaborn sets the busday scale on the axes, and each trading hour
gets the same width.

.. code-block:: python

    from busdayaxis.seaborn import Busday

    so.Plot(df, x="time", y="price").add(so.Line()).scale(x=Busday(bushours=(9, 17)))

"""

# %%
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn.objects as so

import busdayaxis
from busdayaxis.seaborn import Busday

# seaborn 0.13 passes `copy=` to pandas, which pandas 3 deprecates.
warnings.filterwarnings("ignore", message="The copy keyword is deprecated")

OPEN, CLOSE = 9, 17
rng = np.random.default_rng(3)
index = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="h")
times = index[(index.dayofweek < 5) & (index.hour >= OPEN) & (index.hour <= CLOSE)]
price = 100 * np.exp(np.cumsum(rng.normal(0, 0.004, len(times))))
df = pd.DataFrame({"time": times, "price": price})

fig = plt.figure(figsize=(8, 6))
top, bottom = fig.subfigures(2, 1)
plot = so.Plot(df, x="time", y="price").add(so.Line()).add(so.Dot())

plot.label(title="Problem: lines across nights and the weekend (shaded)").on(top).plot()
ax1 = top.axes[0]
for day in pd.date_range("2025-01-08", "2025-01-13"):
    ax1.axvspan(
        day + pd.Timedelta(hours=CLOSE),
        day + pd.Timedelta(days=1, hours=OPEN),
        color="grey",
        alpha=0.15,
    )

fixed = plot.scale(x=Busday(bushours=(OPEN, CLOSE)))
fixed.label(title="Fix: .scale(x=Busday(bushours=(9, 17)))").on(bottom).plot()
_ = busdayaxis.mark_gaps(bottom.axes[0])
