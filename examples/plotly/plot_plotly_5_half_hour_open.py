"""A session that opens at a half hour (09:30 to 16:00)

The usual plotly recipe cuts whole hours: ``pattern="hour"`` with bounds
``[16, 9]``, plus the weekend. It leaves an empty half hour every morning,
before the 09:30 open. `BusdayMap(bushours=(9.5, 16))` cuts exactly the
closed time.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_plotly_5_half_hour_open.png"

import pandas as pd
from _compare_plotly import compare, line, prices, shade_off_time

import busdayaxis
from busdayaxis import plotly as bplotly

busday_map = busdayaxis.BusdayMap(bushours=(9.5, 16))
dates = pd.date_range("2025-01-08 09:30", "2025-01-09 16:00", freq="min")
y = prices(dates, busday_map, seed=5)

fig = compare(
    [
        "plotly date axis",
        "usual recipe: rangebreaks bounds=['sat', 'mon'] and hour bounds=[16, 9]",
        "busdayaxis: BusdayMap(bushours=(9.5, 16))",
    ]
)
fig.add_trace(line(dates, y), row=1, col=1)
shade_off_time(fig, dates, busday_map, row=1)

fig.add_trace(line(dates, y, connectgaps=True), row=2, col=1)
fig.update_xaxes(
    rangebreaks=[{"bounds": ["sat", "mon"]}, {"pattern": "hour", "bounds": [16, 9]}],
    row=2,
    col=1,
)
# The half hour from 09:00 to 09:30 that the recipe leaves in.
fig.add_vrect(
    x0="2025-01-09 09:00",
    x1="2025-01-09 09:30",
    fillcolor="grey",
    opacity=0.15,
    line_width=0,
    row=2,
    col=1,
)

# plotly hides points inside a break and opens the line there: connect it.
fig.add_trace(line(dates, y, connectgaps=True), row=3, col=1)
fig.update_xaxes(
    rangebreaks=bplotly.rangebreaks(busday_map, dates[0], dates[-1]),
    **bplotly.tickvals(busday_map, dates[0], dates[-1]),
    row=3,
    col=1,
)
fig
