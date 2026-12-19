[![PyPI](https://img.shields.io/pypi/v/busdayaxis)](https://pypi.org/project/busdayaxis/)
[![Python](https://img.shields.io/pypi/pyversions/busdayaxis)](https://pypi.org/project/busdayaxis/)
[![Docs](https://img.shields.io/badge/docs-saemeon.github.io%2Fbusdayaxis-blue)](https://saemeon.github.io/busdayaxis/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![Tests](https://github.com/saemeon/busdayaxis/actions/workflows/test.yml/badge.svg)](https://github.com/saemeon/busdayaxis/actions/workflows/test.yml)
[![Sphinx](https://img.shields.io/badge/docs-Sphinx-0A507A?logo=sphinx&logoColor=white)](https://www.sphinx-doc.org/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![ty](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ty/main/assets/badge/v0.json)](https://github.com/astral-sh/ty)
[![prek](https://img.shields.io/badge/prek-checked-blue)](https://github.com/j178/prek)

# busdayaxis

Business-time axes for time-series plots. `busdayaxis` leaves out weekends, holidays, off-hours and, if you want, the gaps in your data, so that every unit on the axis is active time. Your data stays as it is.

busdayaxis provides the business-time map `BusdayMap` (numpy only) and a module for each plotting library: plotly, seaborn.objects, plotnine, Altair, Bokeh, bqplot, dygraphs, ECharts, Highcharts and pyqtgraph. Matplotlib has the most support: the scale `"busday"`, with its own locators and formatters. busdayaxis was first built for Matplotlib.

**Full documentation at [saemeon.github.io/busdayaxis](https://saemeon.github.io/busdayaxis/)**

## Why

![Remove weekend gaps](https://raw.githubusercontent.com/saemeon/busdayaxis/main/docs/assets/remove_weekend.png)

Time series that change only on business days (prices, signals, operational metrics) look distorted on a calendar axis. Weekends and holidays add flat gaps that compress the active periods and skew the slopes. `busdayaxis` removes these gaps. The axis should not depend on the plotting library, so the logic sits in one place and each library gets a thin adapter.

## Installation

```bash
pip install busdayaxis
```

busdayaxis needs only numpy. It installs no plotting library: it works with the ones you have. With Matplotlib installed, `import busdayaxis` registers the scale `"busday"`.

## Quick Start

### Matplotlib

```python
import matplotlib.pyplot as plt
import pandas as pd
import busdayaxis

dates = pd.date_range("2026-01-01", periods=10, freq="B")
values = range(len(dates))

fig, ax = plt.subplots()
ax.plot(dates, values)
ax.set_xscale("busday", bushours=(9, 17))  # leave out weekends (default Mon–Fri) and hours outside 09:00–17:00
plt.show()
```

### plotly

```python
import plotly.graph_objects as go
import busdayaxis
from busdayaxis import plotly as bplotly

# Daily data: cut out weekends only. plotly hides points inside a break,
# so business hours suit intraday data, not dates at midnight.
busday_map = busdayaxis.BusdayMap()
fig = go.Figure(go.Scatter(x=dates, y=list(values)))
fig.update_xaxes(
    rangebreaks=bplotly.rangebreaks(busday_map, dates),  # plotly's date axis, off-time cut out
    **bplotly.tickvals(busday_map, dates),  # business-day ticks and labels
)
```

## Supported libraries

Each line assumes `busday_map = busdayaxis.BusdayMap(bushours=(9, 17))`. The library modules load on their own import, for example `from busdayaxis import plotly as bplotly`; seaborn.objects, plotnine and pyqtgraph import `Busday`, `scale_x_busday` and `BusdayAxisItem` by name.

| Library | Call | Page |
|---------|------|------|
| Matplotlib, and seaborn, pandas, mplfinance, Prophet on top of it | `ax.set_xscale("busday", bushours=(9, 17))` | [Matplotlib](https://saemeon.github.io/busdayaxis/latest/api/matplotlib/) |
| seaborn.objects | `so.Plot(df, x="time", y="price").add(so.Line()).scale(x=Busday(bushours=(9, 17)))` | [seaborn.objects](https://saemeon.github.io/busdayaxis/latest/api/matplotlib/#seaborn-objects) |
| plotly | `fig.update_xaxes(rangebreaks=bplotly.rangebreaks(busday_map, dates), **bplotly.tickvals(busday_map, dates))` | [plotly](https://saemeon.github.io/busdayaxis/latest/api/plotly/) |
| Altair | `alt.Chart(df).mark_line().encode(x=baltair.x(busday_map, start, end, field="pos"), y="price")` | [Altair](https://saemeon.github.io/busdayaxis/latest/api/altair/) |
| Bokeh, hvPlot | `p.xaxis.update(**bbokeh.zoom_ticker(busday_map, start, end))` | [Bokeh and hvPlot](https://saemeon.github.io/busdayaxis/latest/api/bokeh/) |
| bqplot | `bbqplot.link_zoom(x_axis, busday_map, start, end)` | [bqplot](https://saemeon.github.io/busdayaxis/latest/api/bqplot/) |
| dygraphs | `chart.axis("x", **bdygraphs.axis(busday_map, dates))` | [dygraphs](https://saemeon.github.io/busdayaxis/latest/api/dygraphs/) |
| ECharts | `chart.set_global_opts(xaxis_opts=becharts.axis(busday_map, start, end, js_code=JsCode))` | [ECharts](https://saemeon.github.io/busdayaxis/latest/api/echarts/) |
| Highcharts | `{"xAxis": {"breaks": bhighcharts.breaks(busday_map, start, end)}}` | [Highcharts](https://saemeon.github.io/busdayaxis/latest/api/highcharts/) |
| plotnine | `ggplot(df, aes("time", "price")) + geom_line() + scale_x_busday(busday_map)` | [plotnine](https://saemeon.github.io/busdayaxis/latest/api/plotnine/) |
| pyqtgraph | `pg.PlotWidget(axisItems={"bottom": BusdayAxisItem(busday_map)})` | [pyqtgraph](https://saemeon.github.io/busdayaxis/latest/api/pyqtgraph/) |
| Any other library | `busday_map.to_busday(dates)` | [BusdayMap](https://saemeon.github.io/busdayaxis/latest/api/busdaymap/) |

Dash, Streamlit, Panel and NiceGUI show the charts of these libraries, so busdayaxis works in them too.

## Under the Hood

busdayaxis is one transformation: from calendar time to business time. Everything else (the scale, the ticks, the adapters) is built on it.

- Plotting libraries store dates as numbers: the time since 1970-01-01. Matplotlib counts it in days; plotly and Bokeh count it in milliseconds. In **days since 1970-01-01**:

    $$\text{calendar-representation}=\frac{\text{hours\ since\ 1970-01-01}}{24\ \text{hours}}$$

- `busdayaxis` counts business hours only:

    $$\text{busdayaxis-representation} = \frac{\text{business-hours since 1970-01-01}}{24 \text{ hours}}$$

    Time outside business hours takes no space: a datetime on a non-business day or outside business hours gets the coordinate of the previous close, which is also the coordinate of the next open. For example, with business hours 9:00 to 17:00, "1970-01-05 08:00" (Mon 08:00) gets the same coordinate as "1970-01-02 17:00" (Fri 17:00) and "1970-01-05 09:00" (Mon 09:00).


- `BusdayMap.to_busday` is this mapping. The Matplotlib scale uses it; other libraries plot these numbers, or cut out the same time with their own tools (plotly's `rangebreaks`).


### Example: "1970-01-05 10:00" (Mon 10:00)

- Calendar representation (all hours counted):


          Thu 1970-01-01   24h (00:00 - 24:00)
        + Fri 1970-01-02   24h (00:00 - 24:00)
        + Sat 1970-01-03   24h (00:00 - 24:00)
        + Sun 1970-01-04   24h (00:00 - 24:00)
        + Mon 1970-01-05   10h (00:00 - 10:00)
        ---------------------------------------
        =                 106h (Total hours since epoch)
        /                  24h
        ---------------------------------------
        =                  4.41666... (calendar coordinate)

- busdayaxis representation (business hours only; here 9:00 to 17:00, set with `BusdayMap(bushours=(9, 17))`):


          Thu 1970-01-01   8h (9:00 - 17:00)
        + Fri 1970-01-02   8h (9:00 - 17:00)
        + Sat 1970-01-03   0h
        + Sun 1970-01-04   0h
        + Mon 1970-01-05   1h (09:00 - 10:00)
        ---------------------------------------
        =                 17h (business hours since epoch)
        /                 24h
        ---------------------------------------
        =          0.708333... (busdayaxis coordinate)

![Under the Hood](https://raw.githubusercontent.com/saemeon/busdayaxis/main/docs/assets/under_the_hood.png)

## License

MIT
