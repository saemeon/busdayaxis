# Recipes

Most library modules plot business-time positions, `busday_map.to_busday(dates)`, on a numeric axis. The axis then shows dates, but everything else the library shows or returns is a position: the hover text, a selection, the range after a zoom.

All recipes start from this data:

```python
import numpy as np
import pandas as pd

import busdayaxis

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
stamps = pd.date_range("2025-01-06 09:00", "2025-01-10 16:30", freq="30min")
dates = stamps[(stamps.hour >= 9) & (stamps.hour < 17)]
prices = 100 + np.random.default_rng(0).normal(0, 0.2, len(dates)).cumsum()
pos = busday_map.to_busday(dates)
```

## Dates on hover

Keep the dates next to the positions, as text or as a date column, and show them in the hover text.

plotly, date axis with `rangebreaks` and `tickvals`: the hover shows dates, but on a point that lies on a tick, plotly shows the tick label (for example "20") instead. A date format in the `hovertemplate` shows the date everywhere.

```python
import plotly.graph_objects as go

from busdayaxis import plotly as bplotly

fig = go.Figure(
    go.Scatter(
        x=dates,
        y=prices,
        hovertemplate="%{x|%a %d %b %H:%M}<br>%{y:.2f}<extra></extra>",
    )
)
fig.update_xaxes(
    rangebreaks=bplotly.rangebreaks(busday_map, dates),
    **bplotly.tickvals(busday_map, dates),
)
```

plotly, numeric axis (`tickvals(..., numeric=True)`): the dates as `customdata`.

```python
import plotly.graph_objects as go

from busdayaxis import plotly as bplotly

fig = go.Figure(
    go.Scatter(
        x=pos,
        y=prices,
        customdata=dates.strftime("%a %d %b %H:%M"),
        hovertemplate="%{customdata}<br>%{y:.2f}<extra></extra>",
    )
)
fig.update_xaxes(**bplotly.tickvals(busday_map, dates, numeric=True))
```

Bokeh: a date column in the data source, and a `datetime` formatter for it.

```python
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.plotting import figure

from busdayaxis import bokeh as bbokeh

source = ColumnDataSource({"pos": pos, "date": dates, "price": prices})
p = figure(width=700, height=300)
p.line("pos", "price", source=source)
p.add_tools(
    HoverTool(
        tooltips=[("date", "@date{%a %d %b %H:%M}"), ("price", "@price{0.00}")],
        formatters={"@date": "datetime"},
    )
)
p.xaxis.update(**bbokeh.zoom_ticker(busday_map, dates))
```

Altair: a date column in the data, as a tooltip of type `T`.

```python
import altair as alt

from busdayaxis import altair as baltair

df = pd.DataFrame({"pos": pos, "date": dates, "price": prices})
chart = (
    alt.Chart(df)
    .mark_line(point=True)
    .encode(
        x=baltair.x(busday_map, dates, field="pos"),
        y=alt.Y("price:Q", scale=alt.Scale(zero=False)),
        tooltip=[alt.Tooltip("date:T", format="%a %d %b %H:%M"), "price:Q"],
    )
)
```

bqplot: the dates as the `names` of a `Scatter`, shown in its tooltip. `Lines` has one tooltip per line, not per point.

```python
import bqplot as bq

from busdayaxis import bqplot as bbqplot

x_scale = bq.LinearScale()
points = bq.Scatter(
    x=pos,
    y=prices,
    names=list(dates.strftime("%a %d %b %H:%M")),
    display_names=False,
    tooltip=bq.Tooltip(fields=["name", "y"], labels=["date", "price"]),
    scales={"x": x_scale, "y": bq.LinearScale()},
)
x_axis = bq.Axis(scale=x_scale, **bbqplot.axis(busday_map, dates))
```

pyqtgraph: `BusdayAxisItem.datetime_at` turns the position under the mouse into a datetime.

```python
import pyqtgraph as pg

from busdayaxis.pyqtgraph import BusdayAxisItem

axis = BusdayAxisItem(busday_map)
plot = pg.PlotWidget(axisItems={"bottom": axis})
plot.plot(pos, prices)
readout = pg.TextItem(anchor=(0, 1))
plot.addItem(readout)


def show_date(scene_pos):
    point = plot.plotItem.vb.mapSceneToView(scene_pos)
    when = axis.datetime_at(point.x())
    readout.setText("" if when is None else f"{when:%a %d %b %H:%M}")
    readout.setPos(point)


plot.scene().sigMouseMoved.connect(show_date)
```

dygraphs, ECharts and Highcharts show dates on hover already: dygraphs through the `value_formatter` of `busdayaxis.dygraphs.axis`, ECharts and Highcharts because their axes stay date axes.

## Positions back to dates

A selection, a click or the range after a zoom gives positions. `busday_map.from_busday` turns them into dates. A position at a session close is the same as the next open (Wed 17:00 and Thu 09:00 have one position); `from_busday` returns the open.

```python
selected = np.array([pos[3], pos[20]])  # for example x0 and x1 of a box selection
start, end = busday_map.from_busday(selected)
in_selection = (dates >= start) & (dates <= end)
```

In plotly, a zoom on the numeric axis gives `xaxis.range` in a `relayout` event (Dash: `relayoutData["xaxis.range[0]"]`). In Bokeh, the view is `p.x_range.start` and `p.x_range.end`. Both are positions.

## Mark where time is left out

`busday_map.gaps(start, end)` gives the dates where the axis leaves time out: each session close and, in data mode, the middle of each data gap. `busday_map.to_busday` gives their positions. Draw a vertical line at each. In Matplotlib, `busdayaxis.mark_gaps(ax)` draws these lines.

```python
gaps = busday_map.gaps(dates[0], dates[-1])
gap_pos = busday_map.to_busday(gaps)
```

plotly: on the numeric axis at the positions; on the date axis at the dates (a break starts just after the close, so a line at the close stays visible).

```python
for x in gap_pos:
    fig.add_vline(x=x, line={"dash": "dot", "width": 1, "color": "grey"})
```

Bokeh:

```python
from bokeh.models import Span

for x in gap_pos:
    p.add_layout(Span(location=x, dimension="height", line_dash="dotted"))
```

Altair: a layer of rules.

```python
rules = (
    alt.Chart(pd.DataFrame({"pos": gap_pos}))
    .mark_rule(strokeDash=[2, 2], color="grey")
    .encode(x="pos:Q")
)
marked = chart + rules
```

pyqtgraph:

```python
from pyqtgraph.Qt import QtCore

dotted = pg.mkPen("grey", style=QtCore.Qt.PenStyle.DotLine)
for x in gap_pos:
    plot.addItem(pg.InfiniteLine(pos=x, angle=90, pen=dotted))
```

ECharts and Highcharts keep a date axis: give the line the date of the close, as epoch milliseconds (`busdayaxis.highcharts.to_ms(gaps)`), in a `markLine` (ECharts) or in `plotLines` (Highcharts).

Example in plotly: [Mark where time is left out](generated/gallery/plotly/plot_plotly_9_gap_marks.rst).
