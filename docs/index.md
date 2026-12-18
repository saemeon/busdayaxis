# busdayaxis

Business-time axes for time-series plots. `busdayaxis` leaves out weekends, holidays, off-hours and, if you want, the gaps in your data, so that every unit on the axis is active time. You do not preprocess the data.

busdayaxis provides the business-time map `BusdayMap` (numpy only) and a module for each plotting library: plotly, plotnine, Altair, Bokeh, bqplot, dygraphs, ECharts, Highcharts and pyqtgraph. Matplotlib has the most support: the scale `"busday"`, with its own locators and formatters. busdayaxis was first built for Matplotlib.

**Full documentation at [saemeon.github.io/busdayaxis](https://saemeon.github.io/busdayaxis/)**

## Why

A picture says more than a thousand words, so here is one: the same series on a calendar axis and on a business-time axis.

![Remove weekend gaps](https://raw.githubusercontent.com/saemeon/busdayaxis/main/docs/assets/remove_weekend.png)

Time series that only evolve on business days — prices, signals, operational metrics — look distorted on a standard calendar axis. Weekends and holidays introduce flat gaps that compress active periods and visually skew slopes. `busdayaxis` removes these gaps entirely. The axis should not depend on the plotting library, so the logic sits in one place and each library gets a thin adapter.

## Installation

```bash
pip install "busdayaxis[matplotlib]"
```

The core (`BusdayMap`) and the adapters for other plotting libraries need only numpy: `pip install busdayaxis`. The Matplotlib scale needs Matplotlib; with Matplotlib installed, `import busdayaxis` registers the scale.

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
ax.set_xscale("busday", bushours=(9, 17))  # compress weekends (Mon–Fri default) and off-hours (business hours: 09:00–17:00)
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

plotly is not a dependency of `busdayaxis`; install it yourself.

## Supported libraries

| Library | Entry point | Page |
|---------|-------------|------|
| Matplotlib, and seaborn, pandas, mplfinance, Prophet on top of it | `ax.set_xscale("busday")` | [Matplotlib](api/matplotlib.md) |
| plotly | `busdayaxis.plotly.rangebreaks`, `tickvals` | [plotly](api/plotly.md) |
| Altair | `busdayaxis.altair.x` | [Altair](api/altair.md) |
| Bokeh, hvPlot | `busdayaxis.bokeh.zoom_ticker`, `xticks` | [Bokeh and hvPlot](api/bokeh.md) |
| bqplot | `busdayaxis.bqplot.axis` | [bqplot](api/bqplot.md) |
| dygraphs | `busdayaxis.dygraphs.axis` | [dygraphs](api/dygraphs.md) |
| ECharts | `busdayaxis.echarts.axis` | [ECharts](api/echarts.md) |
| Highcharts | `busdayaxis.highcharts.breaks` | [Highcharts](api/highcharts.md) |
| plotnine | `busdayaxis.plotnine.scale_x_busday` | [plotnine](api/plotnine.md) |
| pyqtgraph | `busdayaxis.pyqtgraph.BusdayAxisItem` | [pyqtgraph](api/pyqtgraph.md) |
| Any other library | `busdayaxis.BusdayMap` | [BusdayMap](api/busdaymap.md) |

Dash, Streamlit, Panel and NiceGUI show the charts of these libraries, so busdayaxis works in them too: see [Dashboards](dashboards.md).

## Under the Hood

busdayaxis is one transformation: from calendar time to business time. Everything else (the scale, the ticks, the adapters) is built on it.

- ``matplotlib`` internally handles dates as floating-point numbers representing **days since 1970-01-01**, or stated alternatively, as

    $$
    \text{matplotlib-representation} = \frac{\text{hours since 1970-01-01}}{24\ \text{hours}}
    $$

- `busdayaxis` transforms these coordinates to floating-point numbers representing

    $$
    \text{busdayaxis-representation} = \frac{\text{business-hours since 1970-01-01}}{24 \text{ hours}}
    $$

    This conversion implies that datetime values that fall on non-business days or outside of business hours will be mapped to the same coordinate as the nearest preceding business hour. For example, if business hours are defined as 9:00 to 17:00, then "1970-01-05 08:00" (Mon 08:00) is mapped to the same coordinate as "1970-01-05 09:00" (Mon 09:00), because the earlier timestamp lies outside the defined business hours.


- The same mapping, without Matplotlib, is `BusdayMap.to_busday`: other libraries plot these numbers, or cut out the same time with their own tools (plotly's `rangebreaks`).


### Example: "1970-01-05 10:00" (Mon 10:00)

- Matplotlib representation (all hours counted):


          Thu 1970-01-01   24h (00:00 - 24:00)
        + Fri 1970-01-02   24h (00:00 - 24:00)
        + Sat 1970-01-03   24h (00:00 - 24:00)
        + Sun 1970-01-04   24h (00:00 - 24:00)
        + Mon 1970-01-05   10h (00:00 - 10:00)
        ---------------------------------------
        =                  106h (Total hours since epoch)
        /                  24h
        ---------------------------------------
        =                  4.41666... (matplotlib coordinate)

- Busdayaxis representation:
    - We assume here that  business hours are from 9:00 to 17:00. This can be configured by setting `ax.set_xscale("busday", bushours=(9, 17))`.

    To get the floating-point representation of "1970-01-05 10:00" (Mon 10:00), we count the business hours that have elapsed since 1970-01-01 00:00:

          Thu 1970-01-01   8h (9:00 - 17:00)
        + Fri 1970-01-02   8h (9:00 - 17:00)
        + Sat 1970-01-03   0h
        + Sun 1970-01-04   0h
        + Mon 1970-01-05   1h (09:00 - 10:00)
        ---------------------------------------
        =                 17h (business hours since epoch)
        /                 24h
        ---------------------------------------
        =                 0.708333... (busdayaxis coordinate)

![Under the Hood](https://raw.githubusercontent.com/saemeon/busdayaxis/main/docs/assets/under_the_hood.png)

## License

MIT

```{toctree}
:hidden:

API <api/index>
Dashboards <dashboards>
Recipes <recipes>
Examples <generated/gallery/index>
```
