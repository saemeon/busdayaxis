# Dashboards

Dashboard frameworks show the charts of a plotting library. busdayaxis needs no extra module for them: make the chart with the adapter of its library, then give the chart to the dashboard. This page shows how in Dash, Streamlit, Panel and NiceGUI, and what to look out for in each.

| Dashboard | plotly | Altair | Bokeh | Matplotlib | ECharts | Highcharts |
|---|---|---|---|---|---|---|
| Dash | `dcc.Graph` | | | | | |
| Streamlit | `st.plotly_chart` | `st.altair_chart` | `streamlit_bokeh` | `st.pyplot` | | |
| Panel | `pn.pane.Plotly` | | `pn.pane.Bokeh` | `pn.pane.Matplotlib` | | |
| NiceGUI | `ui.plotly` | `ui.altair` | | `ui.matplotlib` | `ui.echart` | `ui.highchart` |

The table lists the routes on this page; each was checked with the snippets below.

## Setup

Every snippet starts with these lines: 15-minute prices, trading 09:00 to 17:00, Monday to Friday.

```python
import numpy as np
import pandas as pd

import busdayaxis

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
dates = pd.date_range("2025-01-06 09:00", "2025-01-17 16:45", freq="15min")
dates = dates[(dates.day_of_week < 5) & (dates.hour >= 9) & (dates.hour < 17)]
prices = 100 + np.random.default_rng(0).standard_normal(len(dates)).cumsum()
start, end = dates[0], dates[-1]
```

What to look out for in each library is on its own page: [plotly](api/plotly.md#limits), [Altair](api/altair.md#limits), [Bokeh](api/bokeh.md#limits). The short version:

- **plotly** (rangebreaks): plotly hides a data point inside a break and leaves the line open there. `connectgaps=True` closes it. The ticks of `tickvals` do not change when you zoom.
- **Altair**: the ticks of `baltair.x` do not change when you zoom. Zoomed in far, the axis can show one tick or none. The x values are business-time positions: keep a date column for tooltips.
- **Bokeh**: the ticks of `zoom_ticker` follow pan and zoom, inside `start` to `end`.
- **Matplotlib**: the busday scale works on any figure. The dashboard shows an image, so there is no zoom.

## Dash

Dash shows a plotly figure in `dcc.Graph`. Use the plotly adapter.

```python
import plotly.graph_objects as go
from dash import Dash, dcc

from busdayaxis import plotly as bplotly

fig = go.Figure(go.Scatter(x=dates, y=prices, connectgaps=True))
fig.update_xaxes(
    rangebreaks=bplotly.rangebreaks(busday_map, start, end),
    **bplotly.tickvals(busday_map, start, end),
)

app = Dash(__name__)
app.layout = dcc.Graph(figure=fig)

if __name__ == "__main__":
    app.run(debug=True)
```

- If a callback returns a new figure for other data, compute `rangebreaks` and `tickvals` again for its `start` and `end`.
- For long data, `rangebreaks` are slow. Use the numeric route of the [plotly page](api/plotly.md): plot `busday_map.to_busday(dates)` and label it with `tickvals(..., numeric=True)`.

## Streamlit

Streamlit has a call for each library. `st.line_chart` has no axis settings (only the axis titles), so it cannot show a busday axis; use one of these calls.

```python
import altair as alt
import matplotlib.pyplot as plt
import plotly.graph_objects as go
import streamlit as st
from bokeh.plotting import figure
from streamlit_bokeh import streamlit_bokeh

from busdayaxis import altair as baltair
from busdayaxis import bokeh as bbokeh
from busdayaxis import plotly as bplotly

# plotly
fig = go.Figure(go.Scatter(x=dates, y=prices, connectgaps=True))
fig.update_xaxes(
    rangebreaks=bplotly.rangebreaks(busday_map, start, end),
    **bplotly.tickvals(busday_map, start, end),
)
st.plotly_chart(fig)

# Altair: plot the business-time positions on a quantitative axis.
df = pd.DataFrame(
    {"date": dates, "pos": busday_map.to_busday(dates), "price": prices}
)
chart = alt.Chart(df).mark_line().encode(
    x=baltair.x(busday_map, start, end, field="pos"),
    y=alt.Y("price:Q", scale=alt.Scale(zero=False)),
    tooltip=["date:T", "price:Q"],
)
st.altair_chart(chart.interactive())

# Bokeh, through the streamlit-bokeh component
p = figure(height=300, sizing_mode="stretch_width")
p.line(busday_map.to_busday(dates), prices)
p.xaxis.update(**bbokeh.zoom_ticker(busday_map, start, end))
streamlit_bokeh(p)

# Matplotlib
mpl_fig, ax = plt.subplots()
ax.plot(dates, prices)
ax.set_xscale("busday", bushours=(9, 17))
st.pyplot(mpl_fig)
```

- Streamlit removed `st.bokeh_chart`. For Bokeh, install the `streamlit-bokeh` component (`pip install streamlit-bokeh`).

## Panel

Panel has a pane for each library. Bokeh is Panel's own library, so `zoom_ticker` works without extra set-up.

```python
import panel as pn
import plotly.graph_objects as go
from bokeh.plotting import figure
from matplotlib.figure import Figure

from busdayaxis import bokeh as bbokeh
from busdayaxis import plotly as bplotly

pn.extension("plotly")

p = figure(height=300, sizing_mode="stretch_width")
p.line(busday_map.to_busday(dates), prices)
p.xaxis.update(**bbokeh.zoom_ticker(busday_map, start, end))

fig = go.Figure(go.Scatter(x=dates, y=prices, connectgaps=True))
fig.update_xaxes(
    rangebreaks=bplotly.rangebreaks(busday_map, start, end),
    **bplotly.tickvals(busday_map, start, end),
)

mpl_fig = Figure(figsize=(8, 3))
ax = mpl_fig.subplots()
ax.plot(dates, prices)
ax.set_xscale("busday", bushours=(9, 17))

pn.Column(
    pn.pane.Bokeh(p),
    pn.pane.Plotly(fig),
    pn.pane.Matplotlib(mpl_fig, dpi=96),
).servable()
```

Run it with `panel serve app.py`.

- For hvPlot and HoloViews, use the hook on the [Bokeh page](api/bokeh.md): it sets `zoom_ticker` on the Bokeh axis.
- In a server, make the Matplotlib figure with `matplotlib.figure.Figure`, not `pyplot`: `pyplot` keeps a reference to each figure until you close it.

## NiceGUI

NiceGUI has an element for each library. It also shows ECharts and Highcharts options as plain dicts, and the [`busdayaxis.echarts`](api/echarts.md) and [`busdayaxis.highcharts`](api/highcharts.md) adapters write these dicts.

```python
import altair as alt
import plotly.graph_objects as go
from nicegui import ui

from busdayaxis import altair as baltair
from busdayaxis import echarts as becharts
from busdayaxis import highcharts as bhighcharts
from busdayaxis import plotly as bplotly


def main():
    # plotly
    fig = go.Figure(go.Scatter(x=dates, y=prices, connectgaps=True))
    fig.update_xaxes(
        rangebreaks=bplotly.rangebreaks(busday_map, start, end),
        **bplotly.tickvals(busday_map, start, end),
    )
    ui.plotly(fig)

    # Matplotlib
    with ui.matplotlib(figsize=(8, 3)).figure as mpl_fig:
        ax = mpl_fig.gca()
        ax.plot(dates, prices)
        ax.set_xscale("busday", bushours=(9, 17))

    # Altair
    df = pd.DataFrame(
        {"date": dates, "pos": busday_map.to_busday(dates), "price": prices}
    )
    ui.altair(
        alt.Chart(df)
        .mark_line()
        .encode(
            x=baltair.x(busday_map, start, end, field="pos"),
            y=alt.Y("price:Q", scale=alt.Scale(zero=False)),
        )
        .interactive()
    )

    # ECharts: in NiceGUI, a key that starts with ":" holds JavaScript.
    x_axis = becharts.axis(busday_map, start, end)
    x_axis["axisLabel"][":formatter"] = x_axis["axisLabel"].pop("formatter")
    ui.echart(
        {
            "xAxis": x_axis,
            "yAxis": {"type": "value", "scale": True},
            "series": [
                {
                    "type": "line",
                    "showSymbol": False,
                    "data": [[str(d), p] for d, p in zip(dates, prices)],
                }
            ],
        }
    )

    # Highcharts: pip install "nicegui[highcharts]"
    ui.highchart(
        {
            "xAxis": {
                "type": "datetime",
                "breaks": bhighcharts.breaks(busday_map, start, end),
                **bhighcharts.tick_positions(busday_map, start, end),
            },
            "series": [{"data": list(zip(bhighcharts.to_ms(dates), prices))}],
        },
        extras=["broken-axis"],
    )


ui.run(main)
```

- `ui.altair` needs the `anywidget` package (`pip install anywidget`).
- ECharts: `becharts.axis` returns the label formatter as JavaScript source in a string. NiceGUI runs it as JavaScript only under a key that starts with `":"`, so rename the key as above. With pyecharts, pass `js_code=JsCode` to `becharts.axis` and use `ui.echart.from_pyecharts(chart)`.
- Highcharts: Highcharts is commercial software and needs a licence beyond personal and educational use (see [Highcharts](api/highcharts.md)). `ui.highchart` is a separate package (`nicegui[highcharts]`). For a plain chart, load the `broken-axis` module with `extras=["broken-axis"]`; without it, Highcharts ignores the breaks. Highcharts is free for non-commercial use only.
- The ticks of ECharts and Highcharts do not change when you zoom.
