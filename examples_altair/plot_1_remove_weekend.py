"""Remove weekends.

Hourly prices that do not move on Saturday and Sunday. On Altair's temporal
axis each weekend is a flat plateau (shaded). On a quantitative axis of
``BusdayMap().to_busday(dates)``, labelled by ``busdayaxis.altair.x``, the
weekends are gone. Drag to pan, scroll to zoom.
"""

import pandas as pd
from _compare import busday, prices, save, temporal

import busdayaxis

busday_map = busdayaxis.BusdayMap()  # Mon-Fri, all day
dates = pd.date_range("2025-01-02", periods=13 * 24, freq="h")
y = prices(dates, busday_map, seed=1)

print(
    save(
        [
            temporal(dates, y, "Altair temporal axis", busday_map),
            busday(dates, y, "busdayaxis: BusdayMap()", busday_map, "zoom"),
        ],
        "plot_1_remove_weekend",
    )
)
