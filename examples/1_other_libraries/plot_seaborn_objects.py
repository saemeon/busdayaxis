"""# seaborn.objects: nights and a weekend in an intraday chart

The problem: an hourly price, traded from 09:00 to 17:00 on weekdays. On a
date axis, `so.Plot` draws long straight lines across each night and the
weekend (top, shaded).

The fix: draw with `.on(...)` and `.plot()`, then set the busday scale on the
axes (bottom). Each trading hour gets the same width.

```python
so.Plot(df, x="time", y="price").add(so.Line()).on(fig).plot()
fig.axes[0].set_xscale("busday", bushours=(9, 17))
```

Set the scale after `.plot()`: `so.Plot` sets its own x scale on the axes and
drops a scale set before.
"""

# %%
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn.objects as so

import busdayaxis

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

plot.label(title='Fix: ax.set_xscale("busday", bushours=(9, 17))').on(bottom).plot()
ax2 = bottom.axes[0]
ax2.set_xscale("busday", bushours=(OPEN, CLOSE))
ax2.xaxis.set_major_locator(busdayaxis.BusdayMapLocator())
ax2.xaxis.set_major_formatter(busdayaxis.BusdayMapFormatter())
_ = busdayaxis.mark_gaps(ax2)
