"""Gaps in the data, and equal width per data point

The problems: gaps in the data itself (nights, a weekend, a trading halt)
are drawn as long straight lines; and people want every data point to get
the same width, as on a category axis, but keep pan, zoom and date labels.
Top: prices every 30 minutes in the morning and every hour in the
afternoon, with no data on Thursday 9 January, on Bokeh's date axis; the
gaps are shaded. Middle: data mode (``BusdayMap(data=dates)``) leaves out
the gaps the data shows; each keeps one step. Bottom: with
``spacing="equal"`` every data point gets the same width, so the busier
mornings get more room; pan and zoom work, and the ticks follow.
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_bokeh_4_data_gaps.png"

from _compare_bokeh import (
    add_line,
    busday_figure,
    data_gaps,
    date_figure,
    halt_data,
    page,
    shade,
)

import busdayaxis
from busdayaxis import bokeh as bbokeh

dates, y = halt_data(seed=4)
start, end = dates[0], dates[-1]

top = date_figure("Bokeh date axis")
add_line(top, dates, dates, y, markers=True)
shade(top, data_gaps(dates))

figures = [top]
for spacing in ["time", "equal"]:
    busday_map = busdayaxis.BusdayMap(data=dates, spacing=spacing)
    p = busday_figure(f"busdayaxis: BusdayMap(data=dates, spacing={spacing!r})")
    add_line(p, busday_map.to_busday(dates), dates, y, markers=True)
    p.xaxis.update(**bbokeh.zoom_ticker(busday_map, start, end))
    figures.append(p)

page(figures)
