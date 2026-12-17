# bqplot

`busdayaxis.bqplot` gives a busday x axis to [bqplot](https://github.com/bqplot/bqplot), the Jupyter widget plotting library. bqplot's `DateScale` has no breaks, so the route is a `LinearScale` of business-time positions. The module returns plain values for `bqplot.Axis` and does not import bqplot; install it yourself (`pip install bqplot`).

- Plot `busday_map.to_busday(dates)` on a `LinearScale`.
- `axis_ticks(busday_map, start, end)` gives `tick_values` (the tick positions), `tick_labels` (position to label) and `label` (the offset text: the year or date the tick labels leave out), for `bqplot.Axis(...)`. The ticks are fixed.
- `link_zoom(axis, busday_map, start, end)` sets these ticks and recomputes them whenever `axis.scale.min` or `axis.scale.max` changes, which bqplot's `PanZoom` does. This runs in Python, so it works only in a live kernel (Jupyter, Voilà).

```python
import bqplot as bq

import busdayaxis
from busdayaxis import bqplot as bbqplot

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
x_scale, y_scale = bq.LinearScale(), bq.LinearScale()
line = bq.Lines(
    x=busday_map.to_busday(dates), y=prices, scales={"x": x_scale, "y": y_scale}
)
x_axis = bq.Axis(scale=x_scale)
bbqplot.link_zoom(x_axis, busday_map, dates[0], dates[-1])
y_axis = bq.Axis(scale=y_scale, side="left")
bq.Figure(
    marks=[line],
    axes=[x_axis, y_axis],
    interaction=bq.interacts.PanZoom(scales={"x": [x_scale]}),
)
```

Without a kernel, use `bq.Axis(scale=x_scale, **bbqplot.axis_ticks(busday_map, dates[0], dates[-1]))`.

## Examples

Each example compares bqplot's `DateScale` (off-time shaded) with busdayaxis, on the same data. The [gallery](../generated/gallery/index.md) shows them, with their code. The gallery pages are static HTML without a kernel: you can pan and zoom, but the busdayaxis ticks do not follow.

- [Remove weekends](../generated/gallery/bqplot/plot_bqplot_1_remove_weekend.md): Problem: every weekend shows as a flat plateau or a long straight line. Hourly prices that do not move on Saturday and Sunday. On bqplot's `DateScale` each weekend is a flat plateau (shaded). With busdayaxis the weekends are gone.
- [Business hours](../generated/gallery/bqplot/plot_bqplot_2_business_hours.md): Problem: on an intraday chart the nights and the weekend take most of the width. 15-minute prices that move only from 09:00 to 17:00. busdayaxis cuts the nights and the weekend out.
- [Lunch break and holiday](../generated/gallery/bqplot/plot_bqplot_3_lunch_and_holiday.md): Problem: once the weekends are gone, holidays (and the lunch break) still show. Trading 09:00-12:00 and 13:30-17:00, with Monday 20 January a holiday. busdayaxis cuts every pause out, and its ticks skip the holiday.

## Limits

- `link_zoom` is a Python callback. In a page saved as static HTML (`ipywidgets.embed`, the docs gallery) it does not run: the ticks stay as they were when the page was saved, and zooming in shows fewer of them.
- In a live kernel each pan or zoom step makes a round trip to Python. With a slow kernel connection the ticks follow with a delay.
- The tooltip and any `Axis.tick_format` show the business-time position, not the date. Pass the dates to a tooltip yourself, for example as a `names` field.
- `tick_labels` maps tick positions to labels by the number as JavaScript writes it. `axis_ticks` writes the keys that way; a dictionary built by hand with keys such as `"14354.0"` matches no tick.

## API

::: busdayaxis.bqplot
    options:
      show_source: false
      members:
        - axis_ticks
        - link_zoom
