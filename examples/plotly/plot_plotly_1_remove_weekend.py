"""Remove weekends

Hourly prices that do not move on Saturday and Sunday. On plotly's date axis
each weekend is a flat plateau (shaded). `rangebreaks` from a `BusdayMap`
cut the weekends out.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_plotly_1_remove_weekend.png"

import pandas as pd
from _compare_plotly import compare, line, prices, shade_off_time

import busdayaxis
from busdayaxis import plotly as bplotly

busday_map = busdayaxis.BusdayMap()  # Mon-Fri, all day
dates = pd.date_range("2025-01-02", periods=13 * 24, freq="h")
y = prices(dates, busday_map, seed=1)

fig = compare(["plotly date axis", "busdayaxis: rangebreaks(BusdayMap())"])
fig.add_trace(line(dates, y), row=1, col=1)
shade_off_time(fig, dates, busday_map, row=1)

# plotly hides points inside a break and opens the line there: connect it.
fig.add_trace(line(dates, y, connectgaps=True), row=2, col=1)
fig.update_xaxes(
    rangebreaks=bplotly.rangebreaks(busday_map),
    **bplotly.tickvals(busday_map, dates[0], dates[-1]),
    row=2,
    col=1,
)
fig
