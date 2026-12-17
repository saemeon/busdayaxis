"""# Prophet

``model.plot(forecast)`` returns a Matplotlib figure: set the busday scale on
its axes. For the plotly figure of ``prophet.plot.plot_plotly``, cut out the
same time with ``busdayaxis.plotly.rangebreaks``.

Core code:

```python
fig = model.plot(forecast)
fig.axes[0].set_xscale("busday", bushours=(9, 17))

# plotly
fig = plot_plotly(model, forecast)
busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
fig.update_xaxes(rangebreaks=bplotly.rangebreaks(busday_map, start, end))
```
"""

# %%
import logging

import numpy as np
import pandas as pd
from prophet import Prophet

import busdayaxis  # noqa: F401  (registers the "busday" scale)

logging.getLogger("cmdstanpy").setLevel(logging.WARNING)

rng = np.random.default_rng(4)
times = pd.date_range("2025-01-06", "2025-01-18", freq="h")
times = times[(times.dayofweek < 5) & (times.hour >= 9) & (times.hour < 17)]
daily = np.sin((times.hour - 9) / 8 * np.pi)  # busy around midday
history = pd.DataFrame(
    {"ds": times, "y": 10 + 3 * daily + rng.normal(0, 0.5, len(times))}
)

model = Prophet(
    daily_seasonality=True, weekly_seasonality=False, yearly_seasonality=False
)
model.fit(history)
future = pd.date_range("2025-01-20", "2025-01-22", freq="h")
future = future[(future.hour >= 9) & (future.hour < 17)]
forecast = model.predict(pd.DataFrame({"ds": history["ds"].tolist() + list(future)}))

fig = model.plot(forecast, figsize=(8, 4))
ax = fig.axes[0]
ax.set_xscale("busday", bushours=(9, 17))
ax.set_title('Prophet model.plot(), then ax.set_xscale("busday", bushours=(9, 17))')
_ = fig.tight_layout()
