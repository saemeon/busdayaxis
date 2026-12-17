"""A lunch break and a holiday

Trading from 09:00 to 12:00 and 13:30 to 17:00; Monday 20 January is a
holiday. On plotly's date axis the lunch breaks, nights, weekend and holiday
are plateaus. busdayaxis cuts all of them out, and its ticks skip the holiday.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_plotly_3_lunch_and_holiday.png"

import pandas as pd
from _compare_plotly import compare, line, prices, shade_off_time

import busdayaxis
from busdayaxis import plotly as bplotly

busday_map = busdayaxis.BusdayMap(
    bushours=[(9, 12), (13.5, 17)], holidays=["2025-01-20"]
)
dates = pd.date_range("2025-01-16 09:00", "2025-01-22 17:00", freq="10min")
y = prices(dates, busday_map, seed=3)

fig = compare(["plotly date axis", "busdayaxis: lunch break and holiday cut out"])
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
