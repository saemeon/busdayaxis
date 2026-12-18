"""Problem: Weekends Show as Flat Plateaus
=======================================

The problem: on a daily or hourly price chart, every weekend is a flat
plateau (or a long straight line), although nothing happened. Here,
hourly prices that do not move on Saturday and Sunday: on plotnine's
``scale_x_datetime`` (second chart) each weekend takes two sevenths of the width
(shaded).

The fix: ``scale_x_busday(BusdayMap())`` (first chart) leaves the weekends out.

Core code:

.. code-block:: python

    ggplot(df, aes("time", "price")) + geom_line() + scale_x_busday(BusdayMap())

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

busday_map = busdayaxis.BusdayMap()  # Monday to Friday, all day

time = pd.date_range("2025-01-02", periods=13 * 24, freq="h")
pos = busday_map.to_busday(time)
rng = np.random.default_rng(1)
moves = np.diff(pos, prepend=np.nan) > 0  # business time passes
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
    + labs(title="busdayaxis: scale_x_busday")
    + theme_bw()
)
(business + theme(figure_size=(8, 3))).show()
(calendar + theme(figure_size=(8, 3))).show()
