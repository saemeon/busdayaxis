"""# Facets and Zoom

Each panel of a facet with ``scales="free_x"`` gets the ticks of its own
range, and so does a zoom with ``coord_cartesian(xlim=...)``. The data are
30-minute prices from 09:00 to 17:00, two weeks in two facets.

Core code:

```python
plot = ggplot(df, aes("time", "price")) + geom_line() + scale_x_busday(busday_map)
plot + facet_wrap("week", scales="free_x")
zoom = (pd.Timestamp("2025-01-09 09:00"), pd.Timestamp("2025-01-10 17:00"))
plot + coord_cartesian(xlim=zoom)
```
"""

# %%
import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_cartesian,
    facet_wrap,
    geom_line,
    ggplot,
    labs,
    scale_x_datetime,
    theme,
    theme_bw,
)

import busdayaxis
from busdayaxis.plotnine import scale_x_busday

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))

time = pd.date_range("2025-01-06", "2025-01-18", freq="30min")
pos = busday_map.to_busday(time)
rng = np.random.default_rng(5)
moves = np.diff(pos, prepend=pos[0]) > 1e-9  # business time passes
df = pd.DataFrame(
    {
        "time": time,
        "price": 100
        * np.cumprod(1 + np.where(moves, rng.normal(0, 0.002, len(time)), 0)),
        "week": np.where(time < pd.Timestamp("2025-01-11"), "week 1", "week 2"),
    }
)


# %%
calendar = (
    ggplot(df, aes("time", "price"))
    + geom_line(color="#1f77b4")
    + scale_x_datetime(date_labels="%a %d", name="")
    + facet_wrap("week", scales="free_x")
    + labs(title="plotnine: scale_x_datetime, facets")
    + theme_bw()
)
business = (
    ggplot(df, aes("time", "price"))
    + geom_line(color="#1f77b4")
    + scale_x_busday(busday_map, name="")
    + facet_wrap("week", scales="free_x")
    + labs(title="busdayaxis: scale_x_busday, facets")
    + theme_bw()
)
zoom = (
    ggplot(df, aes("time", "price"))
    + geom_line(color="#1f77b4")
    + scale_x_busday(busday_map, name="January 2025")
    + coord_cartesian(
        xlim=(pd.Timestamp("2025-01-09 09:00"), pd.Timestamp("2025-01-10 17:00"))
    )
    + labs(title="busdayaxis: zoom on Thursday and Friday")
    + theme_bw()
)
((calendar / business / zoom) & theme(figure_size=(8, 8))).show()
