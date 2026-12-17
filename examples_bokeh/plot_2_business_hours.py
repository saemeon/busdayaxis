"""Business hours.

15-minute prices that move only from 09:00 to 17:00, Monday to Friday. On
Bokeh's date axis the nights and the weekend are plateaus that take most of
the width. busdayaxis leaves them out; zoom in to see hourly ticks.
"""

import pandas as pd
from _compare import add_line, busday_figure, date_figure, prices, save, shade_off_time

import busdayaxis
from busdayaxis import bokeh as bbokeh

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
dates = pd.date_range("2025-01-08 09:00", "2025-01-14 17:00", freq="15min")
y = prices(dates, busday_map, seed=2)

top = date_figure("Bokeh date axis")
add_line(top, dates, dates, y)
shade_off_time(top, dates, busday_map)

bottom = busday_figure("busdayaxis: BusdayMap(bushours=(9, 17)), zoom_ticker")
add_line(bottom, busday_map.to_busday(dates), dates, y)
bottom.xaxis.update(**bbokeh.zoom_ticker(busday_map, dates[0], dates[-1]))

print(save([top, bottom], "plot_2_business_hours"))
