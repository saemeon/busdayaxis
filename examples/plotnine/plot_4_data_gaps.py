"""# Gaps in the Data

Hourly prices from 09:00 to 17:00 on business days, and none on Thursday
9 January (a trading halt). No schedule is set: data mode
(``BusdayMap(data=time)``) takes the gaps from the data. On plotnine's
``scale_x_datetime`` the line crosses the missing time (shaded).
``scale_x_busday`` cuts each gap down to one step; with ``spacing="equal"``
every data point gets the same width.

Core code:

```python
busday_map = busdayaxis.BusdayMap(data=df["time"])  # or spacing="equal"
ggplot(df, aes("time", "price")) + geom_line() + scale_x_busday(busday_map)
```
"""

# %%
import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    geom_line,
    geom_point,
    ggplot,
    labs,
    scale_x_datetime,
    theme,
    theme_bw,
)

import busdayaxis
from busdayaxis.plotnine import scale_x_busday

time = pd.date_range("2025-01-06", "2025-01-15", freq="h")
open_ = (time.hour >= 9) & (time.hour <= 17) & (time.dayofweek < 5)
halt = time.normalize() == pd.Timestamp("2025-01-09")
time = time[open_ & ~halt]
rng = np.random.default_rng(4)
df = pd.DataFrame(
    {"time": time, "price": 100 * np.cumprod(1 + rng.normal(0, 0.003, len(time)))}
)

# Shade each step longer than the usual one hour: the time without data.
step = np.diff(time) > pd.Timedelta("1h")
gaps = annotate(
    "rect",
    xmin=time[:-1][step],
    xmax=time[1:][step],
    ymin=-np.inf,
    ymax=np.inf,
    fill="grey",
    alpha=0.3,
)


# %%
def panel(scale: scale_x_datetime, title: str) -> ggplot:
    """Return the price line on *scale*."""
    return (
        ggplot(df, aes("time", "price"))
        + geom_line(color="#1f77b4")
        + geom_point(color="#1f77b4", size=0.6)
        + scale
        + labs(title=title)
        + theme_bw()
    )


calendar = (
    panel(scale_x_datetime(date_labels="%a %d", name=""), "plotnine: scale_x_datetime")
    + gaps
)
proportional = panel(
    scale_x_busday(busday_map=busdayaxis.BusdayMap(data=df["time"]), name=""),
    "busdayaxis: data mode, each gap one step",
)
equal = panel(
    scale_x_busday(
        busday_map=busdayaxis.BusdayMap(data=df["time"], spacing="equal"),
        name="January 2025",
    ),
    'busdayaxis: data mode, spacing="equal"',
)
((calendar / proportional / equal) & theme(figure_size=(8, 8))).show()
