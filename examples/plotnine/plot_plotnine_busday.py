"""# plotnine: a Business-Time x Scale

``busdayaxis.plotnine`` gives plotnine the same axis as the Matplotlib
``"busday"`` scale. ``scale_x_busday`` is a continuous x scale with the
transform ``busday_trans``: datetimes go to business time, and breaks and
labels come from `BusdayMap.ticks`, so they are the same as in Matplotlib.

The data are 30-minute prices, 09:00 to 17:00 on business days, with a
holiday on Wednesday 8 January. Zoom (``coord_cartesian``) and facets with
free scales get their own ticks.

Core code:

```python
import busdayaxis
from busdayaxis.plotnine import scale_x_busday

bmap = busdayaxis.BusdayMap(bushours=(9, 17), holidays=["2025-01-08"])
ggplot(df, aes("time", "price")) + geom_line() + scale_x_busday(bmap)
```

plotnine is not a dependency of ``busdayaxis``; install it yourself.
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
    theme,
    theme_bw,
)

import busdayaxis
from busdayaxis.plotnine import scale_x_busday

rng = np.random.default_rng(0)
bmap = busdayaxis.BusdayMap(bushours=(9, 17), holidays=["2025-01-08"])

time = pd.date_range("2025-01-06 09:00", "2025-01-17 16:30", freq="30min")
open_ = (time.hour >= 9) & (time.hour < 17)
time = time[
    open_ & np.is_busday(time.values.astype("datetime64[D]"), holidays=["2025-01-08"])
]
df = pd.DataFrame(
    {
        "time": time,
        "price": 100 + rng.standard_normal(len(time)).cumsum(),
        "week": np.where(time.day < 13, "week 1", "week 2"),
    }
)

# %%
# ## Two weeks, nights, weekends and the holiday left out
#
# The concise labels leave out the month and year; put them in the axis title.

(
    ggplot(df, aes("time", "price"))
    + geom_line()
    + scale_x_busday(bmap, name="January 2025")
    + theme_bw()
    + theme(figure_size=(8, 3))
).show()

# %%
# ## Zoom: hour ticks
#
# ``coord_cartesian(xlim=...)`` takes datetimes. The view covers two days,
# so the ticks step in business hours.

(
    ggplot(df, aes("time", "price"))
    + geom_line()
    + scale_x_busday(bmap, name="")
    + coord_cartesian(
        xlim=(pd.Timestamp("2025-01-09 09:00"), pd.Timestamp("2025-01-10 17:00"))
    )
    + theme_bw()
    + theme(figure_size=(8, 3))
).show()

# %%
# ## Facets with free x scales
#
# Each panel gets the ticks of its own range.

(
    ggplot(df, aes("time", "price"))
    + geom_line()
    + scale_x_busday(bmap, name="")
    + facet_wrap("week", scales="free_x")
    + labs(y="price")
    + theme_bw()
    + theme(figure_size=(8, 3))
).show()
