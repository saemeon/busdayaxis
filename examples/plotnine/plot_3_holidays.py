"""Problem: Holidays Still Show Next to the Weekends
=================================================

The problem: with the weekends left out, the exchange holidays still show
as flat plateaus. Here, hourly prices around Christmas and New Year
2024/25 that move only on NYSE trading days. The NYSE was closed on
25 December, 1 January and 9 January (a national day of mourning). On
plotnine's ``scale_x_datetime`` (last chart) weekends and holidays are plateaus
(shaded); without weekends (middle) the holidays remain.

The fix: ``holidays_from_exchange`` reads the holidays from the exchange
calendar, and ``scale_x_busday`` (first chart) leaves them out as well.

Core code:

.. code-block:: python

    import pandas_market_calendars as mcal

    cal = mcal.get_calendar("NYSE")
    holidays = busdayaxis.holidays_from_exchange(cal, start, end)
    busday_map = busdayaxis.BusdayMap(weekmask=cal.weekmask, holidays=holidays)
    ggplot(df, aes("time", "price")) + geom_line() + scale_x_busday(busday_map)


This example needs ``pandas_market_calendars`` (``exchange_calendars`` works
too).
"""

# %%
import numpy as np
import pandas as pd
import pandas_market_calendars as mcal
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

start, end = "2024-12-16", "2025-01-17"
cal = mcal.get_calendar("NYSE")
holidays = busdayaxis.holidays_from_exchange(cal, start, end)
busday_map = busdayaxis.BusdayMap(weekmask=cal.weekmask, holidays=holidays)

time = pd.date_range(start, end, freq="h")
pos = busday_map.to_busday(time)
rng = np.random.default_rng(3)
moves = np.diff(pos, prepend=np.nan) > 0  # trading time passes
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
def panel(scale: scale_x_datetime, title: str, *layers: annotate) -> ggplot:
    """Return the price line on *scale*, over *layers*."""
    return (
        ggplot(df, aes("time", "price"))
        + list(layers)
        + geom_line(color="#1f77b4")
        + scale
        + labs(title=title)
        + theme_bw()
    )


calendar = panel(
    scale_x_datetime(date_labels="%d %b", name=""),
    "plotnine: scale_x_datetime",
    shade_off_time(time, pos),
)
weekends_only = panel(
    scale_x_busday(busdayaxis.BusdayMap(), name=""),
    "busdayaxis without holidays: the holidays remain",
)
fixed = panel(scale_x_busday(busday_map, name=""), "busdayaxis with the NYSE holidays")
(fixed + theme(figure_size=(8, 2.7))).show()
(weekends_only + theme(figure_size=(8, 2.7))).show()
(calendar + theme(figure_size=(8, 2.7))).show()
