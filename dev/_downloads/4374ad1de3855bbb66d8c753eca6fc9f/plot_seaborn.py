"""seaborn: weekends in a daily price chart
========================================

On a date axis, seaborn draws a straight line across each weekend of daily
data, which looks like a price move that never happened. Set the busday scale
after seaborn has drawn: weekends take no width.

Daily closes of two stocks, weekdays only.

.. code-block:: python

    sns.lineplot(data=df, x="date", y="close", hue="stock", ax=ax)
    ax.set_xscale("busday")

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
busdayaxis.mark_gaps(ax2)
ax2.set_title('Fix: ax.set_xscale("busday")')
_ = fig.tight_layout()
