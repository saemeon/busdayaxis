"""# pandas .plot

``Series.plot`` and ``DataFrame.plot`` draw on Matplotlib axes. If the index
has a regular frequency (``index.freq`` is set, for example from
``pd.date_range(..., freq="h")``), pandas plots periods instead of dates.
Pass ``x_compat=True``: then pandas plots dates and the busday scale applies.
An index without a frequency needs no flag.

Core code:

```python
series.plot(ax=ax, x_compat=True)
ax.set_xscale("busday", bushours=(9, 17))
```
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import busdayaxis

index = pd.date_range("2025-01-08", "2025-01-15", freq="h")
open_hours = (index.dayofweek < 5) & (index.hour > 9) & (index.hour <= 17)
steps = np.where(open_hours, np.random.default_rng(2).normal(0, 0.003, len(index)), 0)
series = pd.Series(100 * np.exp(np.cumsum(steps)), index=index, name="price")

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharey=True)
series.plot(ax=ax1)
ax1.set_title("series.plot(): calendar time")

series.plot(ax=ax2, x_compat=True)
ax2.set_xscale("busday", bushours=(9, 17))
busdayaxis.mark_gaps(ax2)
ax2.set_title('series.plot(x_compat=True), then ax.set_xscale("busday", ...)')
_ = fig.tight_layout()
