"""# Problem: Nights Take Most of the Width

The problem: on an intraday chart, the nights and the weekend take most of
the width, and the trading sessions are squeezed into narrow strips. Here,
15-minute prices that move only from 09:30 to 16:00: on plotnine's
``scale_x_datetime`` (top) the off-hours are long plateaus (shaded).

The fix: ``scale_x_busday`` with ``bushours=(9.5, 16)`` (below) leaves the
off-hours and the weekend out. A session that opens at a half hour works as
well as a whole one.

Core code:

```python
busday_map = busdayaxis.BusdayMap(bushours=(9.5, 16))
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

busday_map = busdayaxis.BusdayMap(bushours=(9.5, 16))

time = pd.date_range("2025-01-08", "2025-01-15", freq="15min")
pos = busday_map.to_busday(time)
rng = np.random.default_rng(2)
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
    + labs(title="busdayaxis: scale_x_busday, 09:30-16:00")
    + theme_bw()
)
((calendar / business) & theme(figure_size=(8, 6))).show()
