"""# seaborn

seaborn draws on Matplotlib axes, so the busday scale applies as it is. Pass
``ax=`` and set the scale after plotting. The prices move only from 09:00 to
17:00 on weekdays. On the plain axis (top) nights and the weekend are flat
stretches (shaded); the busday scale (bottom) leaves them out.

Core code:

```python
sns.lineplot(data=df, x="time", y="price", hue="stock", ax=ax)
ax.set_xscale("busday", bushours=(9, 17))
```
"""

# %%
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

import busdayaxis

OPEN, CLOSE = 9, 17
rng = np.random.default_rng(1)
times = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="15min")
open_now = (times.dayofweek < 5) & (times.hour >= OPEN) & (times.hour < CLOSE)


def prices() -> np.ndarray:
    """Return a random walk that moves only in business hours."""
    return 100 * np.exp(np.cumsum(rng.normal(0, 0.002, len(times)) * open_now))


df = pd.concat(
    pd.DataFrame({"time": times, "price": prices(), "stock": name})
    for name in ["A", "B"]
)


def shade_off_time(ax: plt.Axes) -> None:
    """Shade nights and weekends on a plain date axis."""
    hour = pd.Timedelta(hours=1)
    for day in pd.date_range(times[0].normalize(), times[-1].normalize()):
        spans = [(0, 24)] if day.dayofweek >= 5 else [(0, OPEN), (CLOSE, 24)]
        for a, b in spans:
            ax.axvspan(day + a * hour, day + b * hour, color="grey", alpha=0.15, lw=0)
    ax.set_xlim(times[0], times[-1])


fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharey=True)

sns.lineplot(data=df, x="time", y="price", hue="stock", ax=ax1)
shade_off_time(ax1)
ax1.xaxis.set_major_locator(mdates.DayLocator())
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%a %d"))
ax1.set_title("seaborn lineplot, plain date axis")

sns.lineplot(data=df, x="time", y="price", hue="stock", ax=ax2)
ax2.set_xscale("busday", bushours=(OPEN, CLOSE))
busdayaxis.mark_gaps(ax2)
ax2.set_title(f'ax.set_xscale("busday", bushours=({OPEN}, {CLOSE}))')
_ = fig.tight_layout()
