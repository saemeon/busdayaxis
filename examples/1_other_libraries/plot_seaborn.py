"""# seaborn: weekends in a daily price chart

The problem: daily closes exist only on weekdays, but a date axis keeps the
weekends. seaborn draws a long straight line across each weekend (top,
shaded), which looks like a price move that never happened.

The fix: set the busday scale after seaborn has drawn. Weekends take no width
and each trading day gets the same width (bottom).

```python
sns.lineplot(data=df, x="date", y="close", hue="stock", ax=ax)
ax.set_xscale("busday")
```
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

import busdayaxis

rng = np.random.default_rng(1)
dates = pd.bdate_range("2025-01-06", "2025-02-14")


def closes() -> np.ndarray:
    """Return a random walk of daily closes."""
    return 100 * np.exp(np.cumsum(rng.normal(0, 0.015, len(dates))))


df = pd.concat(
    pd.DataFrame({"date": dates, "close": closes(), "stock": name})
    for name in ["A", "B"]
)

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharey=True)

sns.lineplot(data=df, x="date", y="close", hue="stock", marker="o", ax=ax1)
for saturday in pd.date_range(dates[0], dates[-1], freq="W-SAT"):
    ax1.axvspan(saturday, saturday + pd.Timedelta(days=2), color="grey", alpha=0.15)
ax1.set_title("Problem: straight lines across the weekends (shaded)")

sns.lineplot(data=df, x="date", y="close", hue="stock", marker="o", ax=ax2)
ax2.set_xscale("busday")
ax2.xaxis.set_major_locator(busdayaxis.BusdayAutoLocator())
ax2.xaxis.set_major_formatter(busdayaxis.BusdayConciseFormatter())
busdayaxis.mark_gaps(ax2)
ax2.set_title('Fix: ax.set_xscale("busday")')
_ = fig.tight_layout()
