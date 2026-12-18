"""Plot against the row number: tick labels at odd times
=====================================================

A common way to cut off-time is to plot against the row number and label the
axis with the date of each row. The gaps are gone, but the ticks fall on
round row numbers, so their times shift from day to day (14:00, then 11:00
and 16:00 the next day) and no tick marks where a day starts. busdayaxis puts
its ticks on day starts and round hours, and they follow zoom. For
comparison, the row-number workaround below.
"""

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_dygraphs_5_row_number.png"

# %%
# busdayaxis: ticks at day starts and round hours
# -----------------------------------------------

import json

import numpy as np
import pandas as pd
from dygraphs import Dygraph

import busdayaxis
from busdayaxis import dygraphs as bdygraphs

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
stamps = pd.date_range("2025-01-08 09:00", "2025-01-14 16:45", freq="15min")
dates = stamps[(stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17)]
rng = np.random.default_rng(5)
y = 100 * np.cumprod(1 + rng.normal(0, 0.002, len(dates)))

# x values in business time, labelled by the busdayaxis ticker.
chart = Dygraph(
    {"x": busday_map.to_busday(dates).tolist(), "price": y.tolist()},
    title="busdayaxis: BusdayMap(bushours=(9, 17))",
    height=260,
)
chart.options(colors=["#1f77b4"]).range_selector(height=25)
chart.axis("x", **bdygraphs.axis(busday_map, dates))
chart

# %%
# For comparison: the row number as x
# -----------------------------------

# The workaround: x is the row number; a formatter shows the date of a row.
labels = json.dumps(list(dates.strftime("%b %d %H:%M")))
row_label = f"function(i) {{ var l = {labels}; return l[Math.round(i)] || ''; }}"
chart = Dygraph(
    {"row": list(range(len(dates))), "price": y.tolist()},
    title="row number, labelled with the date of each row",
    height=230,
)
chart.options(colors=["#1f77b4"])
chart.axis("x", axis_label_formatter=row_label, value_formatter=row_label)
chart
