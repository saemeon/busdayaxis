"""Business hours

15-minute prices that move only from 09:00 to 17:00, Monday to Friday. On
plotly's date axis the nights and the weekend are plateaus that take most of
the width. busdayaxis cuts them out and labels the axis with its own ticks.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_plotly_2_business_hours.png"

import pandas as pd
from _compare_plotly import compare, line, prices, shade_off_time

import busdayaxis
from busdayaxis import plotly as bplotly

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
dates = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="15min")
y = prices(dates, busday_map, seed=2)

fig = compare(["plotly date axis", "busdayaxis: BusdayMap(bushours=(9, 17))"])
fig.add_trace(line(dates, y), row=1, col=1)
shade_off_time(fig, dates, busday_map, row=1)

# plotly hides points inside a break and opens the line there: connect it.
fig.add_trace(line(dates, y, connectgaps=True), row=2, col=1)
fig.update_xaxes(
    rangebreaks=bplotly.rangebreaks(busday_map, dates[0], dates[-1]),
    **bplotly.tickvals(busday_map, dates[0], dates[-1]),
    row=2,
    col=1,
)
fig
