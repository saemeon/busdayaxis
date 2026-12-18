# pyqtgraph

`busdayaxis.pyqtgraph` gives a busday x axis to [pyqtgraph](https://www.pyqtgraph.org/), the plotting library for Qt. Install pyqtgraph and a Qt binding (PySide6 or PyQt6) yourself. Importing `busdayaxis.pyqtgraph` imports pyqtgraph; `import busdayaxis` alone does not.

pyqtgraph has no date axis with breaks, so the route is a numeric axis:

- Plot `busday_map.to_busday(dates)` as the x values.
- Give the plot a `BusdayAxisItem(busday_map)` as its bottom axis. It is a `pyqtgraph.AxisItem` whose `tickValues` and `tickStrings` ask `BusdayMap.ticks` for the ticks of the visible range. pyqtgraph calls them on every redraw, so the ticks follow pan and zoom. The axis label shows the offset text (the year or date the tick labels leave out).

```python
import pyqtgraph as pg

import busdayaxis
from busdayaxis.pyqtgraph import BusdayAxisItem

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
plot = pg.PlotWidget(axisItems={"bottom": BusdayAxisItem(busday_map)})
plot.plot(busday_map.to_busday(dates), prices)
```

The x values are business days, so a mouse position is a float. `BusdayAxisItem.datetime_at(x)` turns it back into a `datetime`, for a crosshair or a readout: see the business-hours example.

The plots on this site are PNG exports of the Qt windows. Run an example to get the window: pan and zoom, and the ticks change.

## Examples

The [pyqtgraph examples](../generated/gallery/index.md#pyqtgraph) in the gallery compare the library's own axis (off-time shaded) with busdayaxis, on the same data.

## Alternatives

For candlestick charts, [finplot](https://github.com/highfestiva/finplot) (built on pyqtgraph) plots against the row number by default, so time without data takes no space. Use it if you need a finance chart. `busdayaxis.pyqtgraph` is for any pyqtgraph plot: the axis follows a calendar (holidays, hours, lunch breaks), and time stays to scale within business time. pyqtgraph's own `DateAxisItem` has no breaks.

## Limits

- pyqtgraph has no hook to transform data: you pass `to_busday(dates)` as x yourself, and every item you add (lines, regions, text) needs x in business days too.
- The axis gives one tick level; pyqtgraph's minor ticks are not used. The number of ticks is the axis length divided by `label_spacing` (80 pixels by default).
- With `show_offset=True` (the default) the axis sets its own label, and keeps the label row also when there is no offset text, so that the plot does not move. Pass `title=` to put your own title before the offset text, or `show_offset=False` to keep a label of your own.
- pyqtgraph does not draw a tick label that crosses the end of the axis. If that label names the year or the day, the axis labels the other ticks without it, so that the year or day goes to the next label or to the offset text.
- `AxisItem.setScale` and log mode are not supported.
- pyqtgraph's own readouts (for example the coordinates in a `ViewBox` menu) show business-day floats; use `datetime_at` for your own.
- Linked x axes (`setXLink`) share the range in business days; this works only if all plots use the same `BusdayMap`.

## API

::: busdayaxis.pyqtgraph
    options:
      show_source: false
      members:
        - BusdayAxisItem
