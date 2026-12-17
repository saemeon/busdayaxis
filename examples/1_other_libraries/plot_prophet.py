"""# Prophet: a forecast drawn across weekends

The problem: daily sales on weekdays only, and a Prophet forecast for the
next weeks, also on weekdays only. ``model.plot`` draws on a date axis, so
the forecast and its band run straight across every weekend (top, shaded),
where there is neither data nor forecast.

The fix: ``model.plot`` returns a Matplotlib figure, or draws on the axes you
pass. Set the busday scale on them (bottom). For the plotly figure of
``prophet.plot.plot_plotly``, cut out the same time with
``busdayaxis.plotly.rangebreaks``.

```python
model.plot(forecast, ax=ax)
ax.set_xscale("busday")

# plotly
fig = plot_plotly(model, forecast)
fig.update_xaxes(rangebreaks=bplotly.rangebreaks(busdayaxis.BusdayMap()))
```
"""

# %%
import logging

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from prophet import Prophet

import busdayaxis

logging.getLogger("cmdstanpy").setLevel(logging.WARNING)

rng = np.random.default_rng(4)
days = pd.bdate_range("2025-01-06", "2025-02-28")
monday_rush = 4 * (days.dayofweek == 0)
trend = np.linspace(0, 3, len(days))
history = pd.DataFrame(
    {"ds": days, "y": 20 + trend + monday_rush + rng.normal(0, 1, len(days))}
)

model = Prophet(weekly_seasonality=True, yearly_seasonality=False)
model.fit(history)
future = pd.DataFrame({"ds": pd.bdate_range(days[0], "2025-03-21")})
forecast = model.predict(future)

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharey=True)

model.plot(forecast, ax=ax1)
for saturday in pd.date_range(days[0], future["ds"].iloc[-1], freq="W-SAT"):
    ax1.axvspan(saturday, saturday + pd.Timedelta(days=2), color="grey", alpha=0.15)
ax1.set_title("Problem: the forecast runs across the weekends (shaded)")

model.plot(forecast, ax=ax2)
ax2.set_xscale("busday")
ax2.xaxis.set_major_locator(busdayaxis.BusdayAutoLocator())
ax2.xaxis.set_major_formatter(busdayaxis.BusdayConciseFormatter())
busdayaxis.mark_gaps(ax2)
ax2.set_title('Fix: ax.set_xscale("busday")')
_ = fig.tight_layout()
