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

Each example compares pyqtgraph's `DateAxisItem` (off-time shaded) with busdayaxis, on the same data. The [gallery](../generated/gallery/index.md) shows them, with their code.

- [Remove weekends](../generated/gallery/pyqtgraph/plot_pyqtgraph_1_remove_weekend.md): Problem: every weekend shows as a flat plateau. Hourly prices that do not move on Saturday and Sunday. On `DateAxisItem` each weekend is a flat plateau (shaded). With busdayaxis the weekends are gone.
- [Business hours, with a crosshair readout](../generated/gallery/pyqtgraph/plot_pyqtgraph_2_business_hours.md): Problem: on an intraday chart the nights and the weekend take most of the width. 15-minute prices that move only from 09:00 to 17:00. busdayaxis cuts the nights and the weekend out. A crosshair shows the datetime under the mouse, from `datetime_at`.
- [Lunch break and holiday](../generated/gallery/pyqtgraph/plot_pyqtgraph_3_lunch_and_holiday.md): Problem: once the weekends are gone, holidays (and the lunch break) still show. Trading 09:00-12:00 and 13:30-17:00, with Monday 20 January a holiday. busdayaxis cuts every pause out; its ticks skip the holiday.
- [Gaps in the data](../generated/gallery/pyqtgraph/plot_pyqtgraph_4_data_gaps.md): Problem: gaps in the data itself are drawn as long straight lines. No data on Thursday 9 January (a trading halt), and none at night or at the weekend. Data mode (`BusdayMap(data=dates)`) cuts out what the data leaves out; each gap keeps one step. With `spacing="equal"` every data point gets the same width.

## Limits

- pyqtgraph has no hook to transform data: you pass `to_busday(dates)` as x yourself, and every item you add (lines, regions, text) needs x in business days too.
- The axis gives one tick level; pyqtgraph's minor ticks are not used. The number of ticks is the axis length divided by `label_spacing` (80 pixels by default).
- With `show_offset=True` (the default) the axis sets its own label. Pass `show_offset=False` to keep a label of your own.
- `AxisItem.setScale` and log mode are not supported.
- pyqtgraph's own readouts (for example the coordinates in a `ViewBox` menu) show business-day floats; use `datetime_at` for your own.
- Linked x axes (`setXLink`) share the range in business days; this works only if all plots use the same `BusdayMap`.

## API

::: busdayaxis.pyqtgraph
    options:
      show_source: false
      members:
        - BusdayAxisItem
