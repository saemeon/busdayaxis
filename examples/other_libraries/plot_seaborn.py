"""# seaborn

seaborn draws on Matplotlib axes, so the busday scale applies as it is. Pass
``ax=`` and set the scale after plotting.

Core code:

```python
sns.lineplot(data=df, x="time", y="price", hue="stock", ax=ax)
ax.set_xscale("busday", bushours=(9, 17))
```
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

import busdayaxis

rng = np.random.default_rng(1)
times = pd.date_range("2025-01-08", "2025-01-15", freq="15min")
times = times[(times.dayofweek < 5) & (times.hour >= 9) & (times.hour < 17)]
df = pd.concat(
    pd.DataFrame(
        {
            "time": times,
            "price": 100 * np.exp(np.cumsum(rng.normal(0, 0.002, len(times)))),
            "stock": name,
        }
    )
    for name in ["A", "B"]
)

fig, ax = plt.subplots(figsize=(8, 4))
sns.lineplot(data=df, x="time", y="price", hue="stock", ax=ax)
ax.set_xscale("busday", bushours=(9, 17))
busdayaxis.mark_gaps(ax)
ax.set_title('seaborn lineplot, ax.set_xscale("busday", bushours=(9, 17))')
_ = fig.tight_layout()
