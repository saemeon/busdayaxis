# API

- [Matplotlib](matplotlib.md): the busday scale, its locators and utilities, also for seaborn, pandas, mplfinance and Prophet.
- [BusdayMap](busdaymap.md): the core, without Matplotlib; the library pages build on it.
- One page per plotting library, each with its guide, examples, limits and API: [plotly](plotly.md), [Altair](altair.md), [Bokeh and hvPlot](bokeh.md), [bqplot](bqplot.md), [dygraphs](dygraphs.md), [ECharts](echarts.md), [Highcharts](highcharts.md), [plotnine](plotnine.md), [pyqtgraph](pyqtgraph.md).

## Parameters that all library modules share

- `start, end`: the range of the ticks or breaks. Give two dates; or give the plotted dates as `start` and leave out `end`; or leave out both for a map in data mode (`BusdayMap(data=dates)`), whose first and last data point give the range. Numbers raise a `TypeError`, except in ECharts (with `epoch_ms=True`) and Highcharts, which count time in epoch milliseconds.
- `freq`, `fmt`: the tick frequency and the label format, as for `BusdayMap.ticks`.
- `minticks`, `maxticks`: the fewest and most ticks for the automatic frequency, as for `BusdayMap.ticks`.
- `title`: the axis title, in the modules that set one. The offset text (the year or date that the labels leave out) follows it after a comma, for example `Time, 2025-Jan`. Without `title`, the axis title is the offset text alone.
- `limit`: in the modules whose ticks follow zoom in the browser (Bokeh `zoom_ticker`, dygraphs), the most ticks of one frequency that go into the page.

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
