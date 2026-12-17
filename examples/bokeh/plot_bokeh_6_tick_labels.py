"""Date labels on an axis without gaps

The problem: the usual way to drop the gaps in Bokeh is to plot against the
row number and write the dates into the labels. Bokeh then puts ticks at
round row numbers (0, 20, 40, ...), so the labels land on arbitrary times
(Wed 13:45) instead of day starts and round hours, and zoomed in, ticks
between two rows show bare numbers. Top: that workaround, 15-minute prices
from 09:00 to 17:00. Bottom: busdayaxis on the same data, with ticks at day
starts and round business hours that follow zoom (`zoom_ticker`).
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_bokeh_6_tick_labels.png"

import numpy as np
import pandas as pd
from _compare_bokeh import add_line, busday_figure, page, prices

import busdayaxis
from busdayaxis import bokeh as bbokeh

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
stamps = pd.date_range("2025-01-08 09:00", "2025-01-14 16:45", freq="15min")
dates = stamps[(stamps.weekday < 5) & (stamps.hour >= 9) & (stamps.hour < 17)]
y = prices(dates, busday_map, seed=6)

rows = np.arange(len(dates))
top = busday_figure("Workaround: x = row number, dates in major_label_overrides")
add_line(top, rows, dates, y)
top.xaxis.major_label_overrides = {
    int(i): d.strftime("%a %H:%M") for i, d in zip(rows, dates, strict=True)
}

bottom = busday_figure("busdayaxis: BusdayMap(bushours=(9, 17)), zoom_ticker")
add_line(bottom, busday_map.to_busday(dates), dates, y)
bottom.xaxis.update(**bbokeh.zoom_ticker(busday_map, dates[0], dates[-1]))

page([top, bottom])
