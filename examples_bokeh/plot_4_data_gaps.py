"""Gaps in the data: a trading halt.

Prices every 30 minutes in the morning and every hour in the afternoon,
on weekdays, but no data on Thursday 9 January (a halt). Bokeh's date axis
draws a straight line across the missing time. Data mode
(``BusdayMap(data=dates)``) leaves out the nights, the weekend and the
halt, as far as the data shows them; each gap keeps one step. With
``spacing="equal"`` every data point gets the same width, so the busier
mornings get more room.
"""

import numpy as np
import pandas as pd
from _compare import add_line, busday_figure, date_figure, save

import busdayaxis
from busdayaxis import bokeh as bbokeh

rng = np.random.default_rng(4)
stamps = pd.date_range("2025-01-06", "2025-01-14", freq="30min")
morning = (stamps.hour >= 9) & (stamps.hour < 13)
afternoon = (stamps.hour >= 13) & (stamps.hour < 17) & (stamps.minute == 0)
dates = stamps[(stamps.weekday < 5) & (stamps.day != 9) & (morning | afternoon)]
y = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))
start, end = dates[0], dates[-1]

top = date_figure("Bokeh date axis")
add_line(top, dates, dates, y, markers=True)

figures = [top]
for spacing in ["time", "equal"]:
    busday_map = busdayaxis.BusdayMap(data=dates, spacing=spacing)
    p = busday_figure(f"busdayaxis: BusdayMap(data=dates, spacing={spacing!r})")
    add_line(p, busday_map.to_busday(dates), dates, y, markers=True)
    p.xaxis.update(**bbokeh.zoom_ticker(busday_map, start, end))
    figures.append(p)

print(save(figures, "plot_4_data_gaps"))
