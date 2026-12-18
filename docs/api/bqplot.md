# bqplot

`busdayaxis.bqplot` gives a busday x axis to [bqplot](https://github.com/bqplot/bqplot), the Jupyter widget plotting library. bqplot's `DateScale` has no breaks, so the route is a `LinearScale` of business-time positions. The module returns plain values for `bqplot.Axis` and does not import bqplot; install it yourself (`pip install bqplot`).

- Plot `busday_map.to_busday(dates)` on a `LinearScale`.
- `axis(busday_map, start, end)` gives `tick_values` (the tick positions), `tick_labels` (position to label) and `label` (the offset text: the year or date the tick labels leave out), for `bqplot.Axis(...)`. The ticks are fixed.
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
bbqplot.link_zoom(x_axis, busday_map, dates)
y_axis = bq.Axis(scale=y_scale, side="left")
bq.Figure(
    marks=[line],
    axes=[x_axis, y_axis],
    interaction=bq.interacts.PanZoom(scales={"x": [x_scale]}),
)
```

Without a kernel, use `bq.Axis(scale=x_scale, **bbqplot.axis(busday_map, dates))`.

With `bqplot.pyplot`, plot the positions, not the dates: `plt.plot(dates, y)` makes a `DateScale`, which `link_zoom` refuses. Plot `plt.plot(busday_map.to_busday(dates), y)`, then pass `plt.axes()["x"]` to `link_zoom`.

## Examples

The [bqplot examples](../generated/gallery/index.md#bqplot) in the gallery compare the library's own axis (off-time shaded) with busdayaxis, on the same data.

## Alternatives

bqplot has no time scale that leaves time out ([bqplot issue 801](https://github.com/bqplot/bqplot/issues/801), open since 2019). Its workaround is an `OrdinalScale`, which gives every data point the same width. We found no other package for this (December 2026).

## Limits

- `link_zoom` is a Python callback. In a page saved as static HTML (`ipywidgets.embed`, the docs gallery) it does not run: the ticks stay as they were when the page was saved, and zooming in shows fewer of them.
- `link_zoom` cuts a view beyond the years 1678 to 2261 to these years.
- In a live kernel each pan or zoom step makes a round trip to Python. With a slow kernel connection the ticks follow with a delay.
- The tooltip and any `Axis.tick_format` show the business-time position, not the date. Pass the dates to a tooltip yourself, as the `names` of a `Scatter` (see [Recipes](../recipes.md#dates-on-hover)).
- `tick_labels` maps tick positions to labels by the number as JavaScript writes it. `axis` writes the keys that way; a dictionary built by hand with keys such as `"14354.0"` matches no tick.

## API

::: busdayaxis.bqplot
    options:
      show_source: false
      members:
        - axis
        - link_zoom
