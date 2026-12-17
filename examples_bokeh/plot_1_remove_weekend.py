"""Remove weekends.

The problem: on a price chart, every weekend shows as a flat plateau (or a
long straight line) that takes two sevenths of the width. Top: hourly prices
on Bokeh's date axis, weekends shaded. Bottom: busdayaxis plots the business
time ``BusdayMap().to_busday(dates)`` on a linear axis; the weekends are
gone, and the ticks follow zoom (`zoom_ticker`).
"""

import pandas as pd
from _compare import add_line, busday_figure, date_figure, prices, save, shade_off_time

import busdayaxis
from busdayaxis import bokeh as bbokeh

busday_map = busdayaxis.BusdayMap()  # Mon-Fri, all day
dates = pd.date_range("2025-01-02", periods=13 * 24, freq="h")
y = prices(dates, busday_map, seed=1)

top = date_figure("Bokeh date axis")
add_line(top, dates, dates, y)
shade_off_time(top, dates, busday_map)

bottom = busday_figure("busdayaxis: BusdayMap(), zoom_ticker")
add_line(bottom, busday_map.to_busday(dates), dates, y)
bottom.xaxis.update(**bbokeh.zoom_ticker(busday_map, dates[0], dates[-1]))

print(save([top, bottom], "plot_1_remove_weekend"))
