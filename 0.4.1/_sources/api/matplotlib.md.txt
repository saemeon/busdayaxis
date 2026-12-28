# Matplotlib

The busday scale and its locators, for Matplotlib and for the libraries that draw on Matplotlib axes. For other plotting libraries, see [BusdayMap](busdaymap.md) and the library pages.

## Usage

Two equivalent ways set the scale:

### String-based

Pass `"busday"` and the keyword arguments of {py:class}`BusdayScale <busdayaxis.BusdayScale>` to `set_xscale`.

```python
import datetime
import matplotlib.pyplot as plt
import busdayaxis  # registers the scale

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

Pass a `BusdayScale` to `set_xscale`. The class is typed, so IDEs complete its
parameters and show its documentation.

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

`BusdayScale()` and `ax.set_xscale("busday")` both leave out Saturdays and Sundays, and nothing else.

### Custom tick placement

The default ticks are `BusdayAutoLocator` and `BusdayConciseFormatter`. As on Matplotlib's own scales, `set_xscale` sets them. A busday locator, a `DateFormatter` or a `BusdayConciseFormatter` set before `set_xscale` is kept; any other locator or formatter is replaced, so set it after `set_xscale`. For other ticks, `busdayaxis` wraps every standard Matplotlib date locator. Each wrapper takes the ticks of the wrapped locator and drops those on non-business days or outside business hours. A session close shares its position with the next open, so a tick at the close (for example `HourLocator(byhour=17)`) stays only at the right edge of the view.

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

All locators read `weekmask`, `holidays` and `bushours` from the axis, so they follow the active `BusdayScale`.

To wrap any other locator, use the base class `BusdayLocator`:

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

`MidBusdayLocator` places one tick per business day, after half of the day's business hours. It is not a wrapper. The tick stays in the centre of the day on the axis, also with a lunch break or per-day business hours. In data mode, a day without data gets no tick.

Use it to centre the day labels:

```python
ax.set_xscale("busday", bushours=(9, 17))

# Major ticks at session boundaries, minor ticks centred for day labels
ax.xaxis.set_minor_locator(busdayaxis.MidBusdayLocator())
ax.xaxis.set_minor_formatter(mdates.DateFormatter("%a"))
```


### Marking gap boundaries

`mark_gaps` draws a mark at every gap the axis collapses: end of session, night, weekend or holiday. It has three styles:

```python
busdayaxis.mark_gaps(ax)                        # "vline": thin dashed vertical line (default)
busdayaxis.mark_gaps(ax, style="broken")        # diagonal slash marks at top and bottom
busdayaxis.mark_gaps(ax, style="both")          # vline + slash marks combined
busdayaxis.mark_gaps(ax, color="steelblue", alpha=0.4)  # keyword args forwarded to artists
```

The marks follow zoom and pan. A second call replaces the marks of the first.

In data mode (`data=`), `mark_gaps` also marks each data gap: a step between two data points that is longer than `maxgap`. `maxgap` is business time, not calendar time: a float is in units of 24 business hours (one unit of the axis), and a timedelta counts business hours. With `bushours=(9, 17)`, `maxgap=1` is three business days.

### Holidays from an exchange calendar

`holidays_from_exchange` gets the `holidays=` list from an `exchange_calendars` or `pandas_market_calendars` calendar:

```python
import pandas_market_calendars as mcal   # or: import exchange_calendars as xcals
import busdayaxis

cal = mcal.get_calendar("NYSE")          # or: xcals.get_calendar("XNYS")
holidays = busdayaxis.holidays_from_exchange(cal, "2025-01-01", "2025-12-31")
ax.set_xscale("busday", weekmask=cal.weekmask, holidays=holidays)
```

The holidays are the closed days within the exchange's own trading week (`cal.weekmask`). Pass that week to the scale too: some exchanges trade Sunday to Thursday (`XSAU`, `TASE`), and the default week is Monday to Friday.

## Scale
```{eval-rst}
.. autofunction:: busdayaxis.register_scale
```

```{eval-rst}
.. autoclass:: busdayaxis.BusdayScale
   :members:
```

## Locators

```{eval-rst}
.. autoclass:: busdayaxis.AutoDateLocator
   :members:
```

```{eval-rst}
.. autoclass:: busdayaxis.BusdayLocator
   :members:
```

```{eval-rst}
.. autoclass:: busdayaxis.DayLocator
   :members:
```

```{eval-rst}
.. autoclass:: busdayaxis.HourLocator
   :members:
```

```{eval-rst}
.. autoclass:: busdayaxis.MicrosecondLocator
   :members:
```

```{eval-rst}
.. autoclass:: busdayaxis.MidBusdayLocator
   :members:
```

```{eval-rst}
.. autoclass:: busdayaxis.MinuteLocator
   :members:
```

```{eval-rst}
.. autoclass:: busdayaxis.SecondLocator
   :members:
```

```{eval-rst}
.. autoclass:: busdayaxis.WeekdayLocator
   :members:
```

## Default ticks

```{eval-rst}
.. autoclass:: busdayaxis.BusdayAutoLocator
   :members:
```

```{eval-rst}
.. autoclass:: busdayaxis.BusdayConciseFormatter
   :members:
```

## Utilities

```{eval-rst}
.. autofunction:: busdayaxis.mark_gaps
```

## seaborn, pandas, mplfinance, Prophet

These libraries (and seaborn's objects interface, `seaborn.objects`) draw on Matplotlib axes, so the busday scale applies without an adapter. Set the scale on the axes after the library has drawn. The tests in `tests/test_works_with.py` check, for each library, that Fri 17:00 and Mon 09:00 share one position with `bushours=(9, 17)`.

### seaborn

Works. Problem shown: weekends in a daily price chart, drawn as straight lines.

```python
sns.lineplot(data=df, x="date", y="close", hue="stock", ax=ax)
ax.set_xscale("busday")
```

If you set the scale first, seaborn computes in axis coordinates and maps the values back. A point at a close then comes back as the next open (Fri 17:00 as Mon 09:00), at the same position. Functions that aggregate equal x values, such as `sns.lineplot`, then join the two into one point with their mean.

Example: [seaborn](../generated/gallery/matplotlib_other_libraries/plot_seaborn.rst).

### seaborn.objects

Use the scale `busdayaxis.seaborn.Busday` in `.scale(x=...)`, like `so.Temporal`. seaborn then sets the busday scale on every axes it draws, facets included. It takes the parameters of `set_xscale("busday", ...)`; with `data="auto"` it takes the data gaps from the values seaborn passes it. Problem shown: nights and a weekend in an intraday chart, drawn as straight lines.

```python
from busdayaxis.seaborn import Busday

so.Plot(df, x="time", y="price").add(so.Line()).scale(x=Busday(bushours=(9, 17)))
```

Ticks and labels are those of the busday scale: `.tick()` and `.label()` have no effect. `Busday` overrides private methods of seaborn's scales; it is tested with seaborn 0.13.2. Without the adapter, set the scale on each axes after `.plot()`: `so.Plot` sets its own x scale and drops a busday scale set before.

```{eval-rst}
.. automodule:: busdayaxis.seaborn
   :members:
```

Example: [seaborn.objects](../generated/gallery/matplotlib_other_libraries/plot_seaborn_objects.rst).

### pandas `.plot`

Pass `x_compat=True`. For a regular index (business days or hourly data, with or without `index.freq`) pandas plots periods, not dates, and the busday axis then shows the wrong dates; the scale warns when it gets periods. For other indexes the flag changes nothing. Problem shown: nights and weekends in an intraday chart, drawn as plateaus.

```python
series.plot(ax=ax, x_compat=True)
ax.set_xscale("busday", bushours=(9, 17))
```

Example: [pandas](../generated/gallery/matplotlib_other_libraries/plot_pandas.rst).

### mplfinance

Pass `show_nontrading=True`. Without it, mplfinance plots row numbers, not dates. Pass your own axes (`ax=`, external axes) and set the scale after `mpf.plot`. If you set it before, Matplotlib gets the axis limits wrong, as for `Axes.vlines` (see [known limitations](../generated/gallery/matplotlib_internals/plot_9d_known_limitations.rst)). Problem shown: gaps in the data itself (a trading halt, a day without data), left out with data mode.

```python
mpf.plot(
    df,
    type="candle",
    ax=ax,
    show_nontrading=True,
    update_width_config={"candle_width": 0.6 / 24},  # in days
)
ax.set_xscale("busday", data="auto")
```

mplfinance sizes candles from calendar time; give them a narrow width. Data mode reads the corners of each candle, so wide candles hide the gaps.

Example: [mplfinance](../generated/gallery/matplotlib_other_libraries/plot_mplfinance.rst).

### Prophet

Works. `model.plot` returns a Matplotlib figure, or draws on the axes you pass with `ax=`. For the plotly figure of `plot_plotly`, use [`busdayaxis.plotly.rangebreaks`](plotly.md). Problem shown: a forecast drawn across weekends.

```python
model.plot(forecast, ax=ax)
ax.set_xscale("busday")

fig = plot_plotly(model, forecast)
fig.update_xaxes(rangebreaks=bplotly.rangebreaks(busdayaxis.BusdayMap()))
```

Example: [Prophet](../generated/gallery/matplotlib_other_libraries/plot_prophet.rst).

### Ticks

The default ticks (`BusdayAutoLocator`, `BusdayConciseFormatter`) count business time; `busdayaxis` gives the other libraries the same ticks. A date formatter that a library sets itself stays; mplfinance sets one. For the busday labels there, set the formatter after the scale:

```python
ax.set_xscale("busday")
ax.xaxis.set_major_formatter(busdayaxis.BusdayConciseFormatter())
```

## Alternatives

- Matplotlib's own recipe ([custom tick formatter for time series](https://matplotlib.org/stable/gallery/ticks/date_index_formatter.html)) plots against the row number and formats the ticks as dates. It removes every gap in the data, but other data with real dates cannot share the axis.
- mplfinance with `show_nontrading=False` (its default) does the same for candlestick charts.
- pandas leaves weekends out for a series with `freq="B"`, but not holidays or business hours.
- brokenaxes and break_axes cut out a few ranges that you list by hand.
- exchange_calendars and pandas_market_calendars give trading days and hours, but no axis; they can give busdayaxis its holidays ([Holidays from Exchange Calendar](../generated/gallery/matplotlib_weekends_holidays/plot_1b_holidays_from_exchange.rst)).
