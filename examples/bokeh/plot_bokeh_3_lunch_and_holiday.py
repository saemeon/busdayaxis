"""A holiday next to the weekend, and a lunch break

The problem: a chart cleaned of weekends still shows exchange holidays, and
an intraday chart shows the lunch break. Top: trading from 09:00 to 12:00
and 13:30 to 17:00, with Monday 20 January a holiday, on Bokeh's date axis;
the pauses are shaded. Bottom: busdayaxis leaves out the holiday together
with the weekend, and the lunch breaks. Here the ticks are fixed
(`fixed_ticker`, plain values): they do not change when you zoom.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_bokeh_3_lunch_and_holiday.png"

import pandas as pd
from _compare_bokeh import (
    add_line,
    busday_figure,
    date_figure,
    page,
    prices,
    shade_off_time,
)

import busdayaxis
from busdayaxis import bokeh as bbokeh

busday_map = busdayaxis.BusdayMap(
    bushours=[(9, 12), (13.5, 17)], holidays=["2025-01-20"]
)
dates = pd.date_range("2025-01-16 09:00", "2025-01-22 17:00", freq="10min")
y = prices(dates, busday_map, seed=3)

top = date_figure("Bokeh date axis")
add_line(top, dates, dates, y)
shade_off_time(top, dates, busday_map)

bottom = busday_figure("busdayaxis: lunch break and holiday left out, fixed_ticker")
add_line(bottom, busday_map.to_busday(dates), dates, y)
bottom.xaxis.update(**bbokeh.fixed_ticker(busday_map, dates[0], dates[-1]))

page([top, bottom])
