# dygraphs

`busdayaxis.dygraphs` gives a busday x axis to [dygraphs](https://github.com/saemeon/dygraphs), the Python wrapper of the dygraphs JavaScript library. It returns keyword arguments for `Dygraph.axis("x", ...)` and does not import dygraphs; install it yourself (`pip install dygraphs`).

dygraphs has no date axis with breaks, so the route is a numeric axis:

- Plot `busday_map.to_busday(dates)` as the x values.
- `axis(busday_map, dates)` gives a JavaScript `ticker` with the busdayaxis ticks, a `value_formatter` that shows the real date in the legend, and the offset text (the year or date the tick labels leave out) as the axis label.

```python
from dygraphs import Dygraph

import busdayaxis
from busdayaxis import dygraphs as bdygraphs

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
chart = Dygraph({"x": busday_map.to_busday(dates).tolist(), "price": prices})
chart.axis("x", **bdygraphs.axis(busday_map, dates))
```

The ticks follow zoom. `axis` computes the ticks of the full range at several frequencies (`ZOOM_FREQS`: years down to 5 minutes). When the view changes, the ticker takes the finest of these levels whose ticks in view fit the axis width (dygraphs' `pixelsPerLabel`). With `freq=` the ticks are fixed.

## Examples

The [dygraphs examples](../generated/gallery/index.md#dygraphs) in the gallery compare the library's own axis (off-time shaded) with busdayaxis, on the same data.

## Alternatives

dygraphs has no axis that leaves time out; it can shade weekends, not remove them. We found no other package for this (December 2026).

## Limits

- The axis label (the offset text) is the one for the full range. It does not change when you zoom.
- The zoom levels are computed for the full range in Python and written into the page. Levels with more than `max_ticks` ticks are left out, so on long data the finest levels may be missing. The legend table has one date per data point.
- The legend shows the date of the nearest data point, from a table, not from an inverse map in JavaScript.
- Synchronised charts (`Dygraph(group=...)`) share the x range; this works only if all charts use the same `BusdayMap`.

## API

::: busdayaxis.dygraphs
    options:
      show_source: false
      members:
        - axis
