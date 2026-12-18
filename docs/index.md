# busdayaxis

Business-time axes for time-series plots. `busdayaxis` leaves out weekends, holidays, off-hours and, if you want, the gaps in your data, so that every unit on the axis is active time. You do not preprocess the data.

busdayaxis provides the business-time map `BusdayMap` (numpy only) and a module for each plotting library: plotly, plotnine, Altair, Bokeh, bqplot, dygraphs, ECharts, Highcharts and pyqtgraph. Matplotlib has the most support: the scale `"busday"`, with its own locators and formatters. busdayaxis was first built for Matplotlib.

![Remove weekend gaps](https://raw.githubusercontent.com/saemeon/busdayaxis/main/docs/assets/remove_weekend.png)

**Full documentation at [saemeon.github.io/busdayaxis](https://saemeon.github.io/busdayaxis/)**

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

## Why

Time series that only evolve on business days — prices, signals, operational metrics — look distorted on a standard calendar axis. Weekends and holidays introduce flat gaps that compress active periods and visually skew slopes. `busdayaxis` removes these gaps entirely. The axis should not depend on the plotting library, so the logic sits in one place and each library gets a thin adapter.

## What it provides

### Matplotlib

- Compress weekends, holidays, and overnight gaps by adding an `axis scale` with a single call:

    ```python
    ax.set_xscale("busday", weekmask=..., holidays=..., busdaycal=..., bushours=...)
    ```

    - `weekmask`, `holidays`, `busdaycal`: standard [`numpy.is_busday`](https://numpy.org/doc/stable/reference/generated/numpy.is_busday.html) parameters to configure which days are considered business days

    - `bushours`: define uniform or weekday-specific business hours; supports multiple intervals per day (e.g. to collapse a lunch break)

    - `data`: leave out the time without data as well (for example a trading halt). Pass the dates, or `data="auto"` to read them from the plotted artists. `spacing="equal"` gives every data point the same width.

    - Implemented as a proper [`matplotlib.scale`](https://matplotlib.org/stable/users/explain/axes/axes_scales.html) — autoscaling, shared axes, and all standard artists work without any changes to your plotting code

- Business-day-aware `DateLocator` wrappers for all standard [`matplotlib.dates` locators](https://matplotlib.org/stable/gallery/ticks/date_formatters_locators.html) — automatically filter out ticks on off-days and off-hours

- `BusdayLocator` base class to wrap any custom or third-party date locator with the same business-day filtering logic

- `MidBusdayLocator` to place a tick at the midpoint of each business session, useful for centering day labels

- `mark_gaps` to draw visual indicators (vlines or broken-axis slash marks) at every session boundary on a busday axis

- `holidays_from_exchange` to build the `holidays=` list automatically from any `exchange_calendars` or `pandas_market_calendars` calendar object

- `BusdayAutoLocator` and `BusdayConciseFormatter` (the scale's default): ticks and concise labels that count business time, the same as `busdayaxis` gives other libraries

### seaborn, pandas, mplfinance, Prophet

These draw on Matplotlib axes: set the busday scale after they have drawn. For seaborn's objects interface (`so.Plot`), use the scale `busdayaxis.seaborn.Busday`. See [seaborn, pandas, mplfinance, Prophet](api/matplotlib.md#seaborn-pandas-mplfinance-prophet) for the flags each needs.

### plotly

See [plotly](api/plotly.md) for the routes and an example.

- `busdayaxis.plotly.rangebreaks`: plotly `rangebreaks` that cut the off-time out of plotly's own date axis
- `busdayaxis.plotly.tickvals`: tick values and labels from `busdayaxis`, for a date axis or for a numeric axis of business time (equal spacing, `scattergl`)

### Altair

See [Altair](api/altair.md) for the route and an example.

- `busdayaxis.altair.x`: an `alt.X` for a quantitative axis of business-time positions, with the ticks and labels from `busdayaxis`; `axis` and `scale` give the same as plain dicts

### Bokeh and hvPlot

See [Bokeh and hvPlot](api/bokeh.md) for the routes and an example.

- `busdayaxis.bokeh.fixed_ticker`: fixed ticks and labels from `busdayaxis` for a Bokeh axis of business time, as plain values
- `busdayaxis.bokeh.zoom_ticker`: ticks and labels that follow pan and zoom (a `CustomJSTicker` fed by precomputed tick levels)
- `busdayaxis.bokeh.xticks`: the same ticks as `(position, label)` pairs, for the `xticks` option of HoloViews and hvPlot

### bqplot

See [bqplot](api/bqplot.md) for the route and examples.

- `busdayaxis.bqplot.axis`: `tick_values`, `tick_labels` and `label` for a `bqplot.Axis` on a `LinearScale` of x values from `BusdayMap.to_busday`
- `busdayaxis.bqplot.link_zoom`: sets these ticks and recomputes them when the scale's range changes (pan and zoom); a Python callback, so in a live kernel only

### dygraphs

See [dygraphs](api/dygraphs.md) for the route and examples.

- `busdayaxis.dygraphs.axis`: keyword arguments for `Dygraph.axis("x", ...)`, for x values from `BusdayMap.to_busday`: a JavaScript ticker with the busdayaxis ticks, which follow zoom, and the real dates in the legend

### ECharts

See [ECharts](api/echarts.md) for the route and examples.

- `busdayaxis.echarts.breaks`: ECharts 6 axis breaks (`gap: 0`) that cut the off-time out of a time axis, one per night, weekend, holiday, lunch break or data gap
- `busdayaxis.echarts.axis`: the whole `xAxis` option: the breaks, hidden break marks and the busdayaxis ticks and labels

### Highcharts

See [Highcharts](api/highcharts.md) for the route.

- `busdayaxis.highcharts.breaks`: Highcharts `xAxis.breaks` that cut the off-time out of a datetime axis: the weekly schedule as repeating breaks, holidays and data gaps as one break each
- `busdayaxis.highcharts.tick_positions`: tick positions and labels from `busdayaxis`, at the session open where Highcharts would drop a tick inside a break

### plotnine

See [plotnine](api/plotnine.md) for the scale and examples.

- `busdayaxis.plotnine.scale_x_busday`: a continuous x scale in business time, with the ticks and labels of `BusdayMap.ticks`; zoom and facets with free scales get their own ticks
- `busdayaxis.plotnine.busday_trans`: the mizani transform under it, for `scale_x_continuous(trans=...)`

### pyqtgraph

See [pyqtgraph](api/pyqtgraph.md) for the route and examples.

- `busdayaxis.pyqtgraph.BusdayAxisItem`: a pyqtgraph axis for x values from `BusdayMap.to_busday`, with the busdayaxis ticks for the visible range, so they follow pan and zoom; `datetime_at` turns a mouse position back into a datetime

### Dashboards

Dash, Streamlit, Panel and NiceGUI show the charts of these libraries, so busdayaxis works in them through the same modules. See [Dashboards](dashboards.md) for a snippet per dashboard and what to look out for.

### Any plotting library

- `BusdayMap`: the business-time mapping, numpy only. `to_busday(dates)` gives axis positions, `from_busday(positions)` gives the dates back, and `ticks(start, end)` gives tick positions and labels. An adapter for another library needs only these.

## Under the Hood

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

## Usage

There are two equivalent ways to apply the scale:

### String-based

Pass the registered name `"busday"` to `set_xscale` along with keyword arguments taken by {py:class}`BusdayScale <busdayaxis.BusdayScale>`. The `axis` parameter is excluded as it is automatically provided by the `ax.set_xscale()` call.

```python
import datetime
import matplotlib.pyplot as plt
import busdayaxis  # scale is registered automatically on import

fig, ax = plt.subplots()
ax.plot(dates, values)

ax.set_xscale("busday")  # compress weekends (Mon–Fri default)
# or
ax.set_xscale("busday", bushours=(9, 17))           # numeric hours
ax.set_xscale("busday", bushours=("09:00", "17:00"))  # ISO time strings
ax.set_xscale("busday", bushours=(datetime.time(9), datetime.time(17)))  # datetime.time
# or — multiple intervals (e.g. collapse a lunch break)
ax.set_xscale("busday", bushours=[(9, 12), (13, 17)])
# or
ax.set_xscale(  # per-day business hours
    "busday", bushours={"Mon": [(9, 12), (13, 17)], "Fri": (9, 13)}
)
# or
ax.set_xscale(  # custom week mask and holidays
    "busday",
    weekmask="Sun Mon Tue Wed Thu",
    holidays=["2025-01-01"]
)
```

### Class-based

Instantiate `BusdayScale` directly and pass it to `set_xscale`. The class is
fully typed, so IDEs provide parameter completion and inline documentation.

```python
from busdayaxis import BusdayScale

ax.set_xscale(BusdayScale())  # compress weekends (Mon–Fri default)
# or
ax.set_xscale(BusdayScale(bushours=(9, 17)))  # single session, all days
# or
ax.set_xscale(BusdayScale(bushours=[(9, 12), (13, 17)]))  # morning + afternoon
# or
ax.set_xscale(  # per-day business hours, with a lunch break on Mondays
    BusdayScale(bushours={"Mon": [(9, 12), (13, 17)], "Fri": (9, 13)})
)
# or
ax.set_xscale(  # custom week mask and holidays
    BusdayScale(weekmask="Sun Mon Tue Wed Thu", holidays=["2025-01-01"])
)
```

The default `BusdayScale()` is equivalent to `ax.set_xscale("busday")`: both compress Saturdays and Sundays while leaving all other time visible.

### Custom tick placement

The default ticks are `BusdayAutoLocator` and `BusdayConciseFormatter`. As on Matplotlib's own scales, `set_xscale` sets them: set your own locator or formatter after `set_xscale`. A formatter set before is replaced, except a `DateFormatter`. For other ticks, `busdayaxis` provides business-day-aware wrappers for every standard Matplotlib date locator. Each wrapper delegates tick placement to the underlying locator and then filters out any ticks that fall on non-business days or outside active business hours. A session close shares its place on the axis with the next open, so a tick at the close (for example `HourLocator(byhour=17)`) stays only at the right edge of the view.

| `busdayaxis` locator | Wraps                       |
|----------------------|-----------------------------|
| `AutoDateLocator`    | `mdates.AutoDateLocator`    |
| `WeekdayLocator`     | `mdates.WeekdayLocator`     |
| `DayLocator`         | `mdates.DayLocator`         |
| `HourLocator`        | `mdates.HourLocator`        |
| `MinuteLocator`      | `mdates.MinuteLocator`      |
| `SecondLocator`      | `mdates.SecondLocator`      |
| `MicrosecondLocator` | `mdates.MicrosecondLocator` |
| `MidBusdayLocator`   | *(custom — see below)*      |

All locators read the `weekmask`, `holidays`, and `bushours` configuration directly from the axis, so they automatically stay in sync with the active `BusdayScale`.

You can also wrap any third-party or custom locator with the base `BusdayLocator`:

```python
import matplotlib.dates as mdates
import busdayaxis

ax.set_xscale("busday", bushours=(9, 17))

# Hourly ticks only within business hours
ax.xaxis.set_major_locator(busdayaxis.HourLocator())

# Every other business day
ax.xaxis.set_major_locator(busdayaxis.DayLocator(interval=2))

# Every Monday that is a business day
ax.xaxis.set_major_locator(busdayaxis.WeekdayLocator(byweekday=mdates.MO))

# Wrap a custom locator
ax.xaxis.set_major_locator(busdayaxis.BusdayLocator(my_custom_locator))
```

#### MidBusdayLocator

`MidBusdayLocator` is a special locator that places one tick at the midpoint of the business session for each business day. It is not a filter wrapper. The tick lies after half of the day's business hours, so it stays in the centre of the day on the axis, also with a lunch break or per-day schedules. In data mode, a day without data gets no tick.

Its primary use is centering day labels inside each session:

```python
ax.set_xscale("busday", bushours=(9, 17))

# Major ticks at session boundaries, minor ticks centred for day labels
ax.xaxis.set_minor_locator(busdayaxis.MidBusdayLocator())
ax.xaxis.set_minor_formatter(mdates.DateFormatter("%a"))
```


### Marking gap boundaries

`mark_gaps` draws a visual indicator at every point where the axis collapses a gap — end of session, overnight, weekend, or holiday. Three styles are available:

```python
busdayaxis.mark_gaps(ax)                        # "vline": thin dashed vertical line (default)
busdayaxis.mark_gaps(ax, style="broken")        # diagonal slash marks at top and bottom
busdayaxis.mark_gaps(ax, style="both")          # vline + slash marks combined
busdayaxis.mark_gaps(ax, color="steelblue", alpha=0.4)  # keyword args forwarded to artists
```

The marks follow the view: after a zoom or pan they are drawn again for the new view. A second call replaces the marks of the first, so each line above gives one set of marks.

### Holidays from an exchange calendar

`holidays_from_exchange` extracts the `holidays=` list from any `exchange_calendars` or `pandas_market_calendars` calendar object — no manual date maintenance needed:

```python
import pandas_market_calendars as mcal   # or: import exchange_calendars as xcals
import busdayaxis

cal = mcal.get_calendar("NYSE")          # or: xcals.get_calendar("XNYS")
holidays = busdayaxis.holidays_from_exchange(cal, "2025-01-01", "2025-12-31")
ax.set_xscale("busday", weekmask=cal.weekmask, holidays=holidays)
```

The holidays are the closed days within the exchange's own trading week (`cal.weekmask`). Pass that week to the scale too: some exchanges trade Sunday to Thursday (`XSAU`, `TASE`), and the default week is Monday to Friday.

## License

MIT

```{toctree}
:hidden:

API <api/index>
Dashboards <dashboards>
Recipes <recipes>
Examples <generated/gallery/index>
```
