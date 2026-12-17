"""# Prophet

``model.plot(forecast)`` returns a Matplotlib figure, or draws on the axes you
pass with ``ax=``: set the busday scale on them. For the plotly figure of
``prophet.plot.plot_plotly``, cut out the same time with
``busdayaxis.plotly.rangebreaks``.

Hourly visits from 09:00 to 17:00 on weekdays, and a forecast for the next
week. On the plain axis (top) the forecast runs straight across nights and
the weekend (shaded), where there is no data; the busday scale (bottom)
leaves them out.

Core code:

```python
model.plot(forecast, ax=ax)
ax.set_xscale("busday", bushours=(9, 17))

# plotly
fig = plot_plotly(model, forecast)
busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
fig.update_xaxes(rangebreaks=bplotly.rangebreaks(busday_map, start, end))
```
"""

# %%
import logging

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from prophet import Prophet

import busdayaxis

logging.getLogger("cmdstanpy").setLevel(logging.WARNING)

OPEN, CLOSE = 9, 17


def business_hours(start: str, end: str) -> pd.DatetimeIndex:
    """Return the hourly times from 09:00 to 17:00 on weekdays."""
    times = pd.date_range(start, end, freq="h")
    return times[(times.dayofweek < 5) & (times.hour >= OPEN) & (times.hour <= CLOSE)]


rng = np.random.default_rng(4)
times = business_hours("2025-01-06", "2025-01-11")
daily = np.sin((times.hour - OPEN) / (CLOSE - OPEN) * np.pi)  # busy around midday
history = pd.DataFrame(
    {"ds": times, "y": 10 + 3 * daily + rng.normal(0, 0.5, len(times))}
)

model = Prophet(
    daily_seasonality=True, weekly_seasonality=False, yearly_seasonality=False
)
model.fit(history)
future = business_hours("2025-01-06", "2025-01-15")
forecast = model.predict(pd.DataFrame({"ds": future}))


def shade_off_time(ax: plt.Axes) -> None:
    """Shade nights and weekends on a plain date axis."""
    hour = pd.Timedelta(hours=1)
    for day in pd.date_range(future[0].normalize(), future[-1].normalize()):
        spans = [(0, 24)] if day.dayofweek >= 5 else [(0, OPEN), (CLOSE, 24)]
        for a, b in spans:
            ax.axvspan(day + a * hour, day + b * hour, color="grey", alpha=0.15, lw=0)
    ax.set_xlim(future[0], future[-1])


fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharey=True)

model.plot(forecast, ax=ax1)
shade_off_time(ax1)
ax1.xaxis.set_major_locator(mdates.DayLocator())
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%a %d"))
ax1.set_title("Prophet model.plot(), plain date axis")

model.plot(forecast, ax=ax2)
ax2.set_xscale("busday", bushours=(OPEN, CLOSE))
busdayaxis.mark_gaps(ax2)
ax2.set_title(f'then ax.set_xscale("busday", bushours=({OPEN}, {CLOSE}))')
_ = fig.tight_layout()
