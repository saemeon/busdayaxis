"""# Lunch Break and Holiday

Trading from 09:00 to 12:00 and 13:30 to 17:00; Monday 20 January is a
holiday. On plotnine's ``scale_x_datetime`` the lunch breaks, nights, weekend
and holiday are plateaus (shaded). ``scale_x_busday`` leaves all of them out,
and its ticks skip the holiday.

Core code:

```python
busday_map = busdayaxis.BusdayMap(
    bushours=[(9, 12), (13.5, 17)], holidays=["2025-01-20"]
)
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
    ggplot,
    labs,
    scale_x_datetime,
    theme,
    theme_bw,
)

import busdayaxis
from busdayaxis.plotnine import scale_x_busday

busday_map = busdayaxis.BusdayMap(
    bushours=[(9, 12), (13.5, 17)], holidays=["2025-01-20"]
)

time = pd.date_range("2025-01-16", "2025-01-23", freq="10min")
pos = busday_map.to_busday(time)
rng = np.random.default_rng(3)
moves = np.diff(pos, prepend=pos[0]) > 1e-9  # business time passes
df = pd.DataFrame(
    {
        "time": time,
        "price": 100
        * np.cumprod(1 + np.where(moves, rng.normal(0, 0.002, len(time)), 0)),
    }
)


def shade_off_time(time: pd.DatetimeIndex, pos: np.ndarray) -> annotate:
    """Shade the time the business axis leaves out (where *pos* stands still)."""
    flat = np.r_[False, np.diff(pos) < 1e-9, False]
    edges = np.flatnonzero(np.diff(flat.astype(int)))
    return annotate(
        "rect",
        xmin=time[edges[::2]],
        xmax=time[edges[1::2]],
        ymin=-np.inf,
        ymax=np.inf,
        fill="grey",
        alpha=0.3,
    )


# %%
calendar = (
    ggplot(df, aes("time", "price"))
    + shade_off_time(time, pos)
    + geom_line(color="#1f77b4")
    + scale_x_datetime(date_labels="%a %d", name="")
    + labs(title="plotnine: scale_x_datetime")
    + theme_bw()
)
business = (
    ggplot(df, aes("time", "price"))
    + geom_line(color="#1f77b4")
    + scale_x_busday(busday_map, name="January 2025")
    + labs(title="busdayaxis: lunch break and holiday left out")
    + theme_bw()
)
((calendar / business) & theme(figure_size=(8, 6))).show()
