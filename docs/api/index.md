# API

- [Matplotlib](matplotlib.md), also for seaborn, pandas, mplfinance and Prophet
- [seaborn.objects](matplotlib.md#seabornobjects): `busdayaxis.seaborn.Busday`
- [plotly](plotly.md)
- [Altair](altair.md)
- [Bokeh and hvPlot](bokeh.md)
- [bqplot](bqplot.md)
- [dygraphs](dygraphs.md)
- [ECharts](echarts.md)
- [Highcharts](highcharts.md)
- [plotnine](plotnine.md)
- [pyqtgraph](pyqtgraph.md)
- [BusdayMap](busdaymap.md), for any other library

## Parameters that all library modules share

- `start, end`: the range of the ticks or breaks. Give two dates; or give the plotted dates as `start` and leave out `end`; or leave out both for a map in data mode (`BusdayMap(data=dates)`), whose first and last data point give the range. Numbers raise a `TypeError`, except in ECharts (with `epoch_ms=True`) and Highcharts, which count time in epoch milliseconds.
- `freq`, `fmt`: the tick frequency and the label format, as for `BusdayMap.ticks`.
- `minticks`, `maxticks`: the fewest and most ticks for the automatic frequency, as for `BusdayMap.ticks`.
- `title`: the axis title, in the modules that set one. The offset text (the year or date that the labels leave out) follows it after a comma, for example `Time, 2025-Jan`. Without `title`, the axis title is the offset text alone.
- `limit`: in the modules whose ticks follow zoom in the browser (Bokeh `zoom_ticker`, dygraphs), the most ticks of one frequency that go into the page.

Ticks that follow zoom choose their frequency when the view changes, so these functions take fewer of the shared parameters:

- plotly `zoom_ticks`: no `freq`; its limit is fixed (5000 ticks of one frequency).
- Bokeh `zoom_ticker`: no `freq`, `fmt` or `maxticks`; `limit` 2000.
- dygraphs `axis`: the plotted dates instead of `start` and `end`; no `minticks` or `maxticks`; `limit` 1000.
- pyqtgraph `BusdayAxisItem`: no range and no `minticks` or `maxticks`; `label_spacing` sets the room per label.

```{toctree}
:hidden:

matplotlib
plotly
busdaymap
altair
bokeh
bqplot
dygraphs
echarts
highcharts
plotnine
pyqtgraph
```
