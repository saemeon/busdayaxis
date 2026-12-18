# Matplotlib

The busday scale and its locators, for Matplotlib and for the libraries that draw on Matplotlib axes. For other plotting libraries, see [BusdayMap](busdaymap.md) and the library pages.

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

If you set the scale first, seaborn computes in axis coordinates and maps the values back. A point at a closed boundary then returns as the next opening time (Fri 17:00 as Mon 09:00). The point is drawn at the same position.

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

Needs a flag: `show_nontrading=True`. Without it, mplfinance plots row numbers, not dates. Pass your own axes (`ax=`, external axes) and set the scale after `mpf.plot`. If you set it before, Matplotlib gets the axis limits wrong, as for `Axes.vlines` (see [known limitations](../generated/gallery/matplotlib_internals/plot_9d_known_limitations.rst)). Problem shown: gaps in the data itself (a trading halt, a day without data), left out with data mode.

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

The default ticks of the busday scale are `BusdayAutoLocator` and `BusdayConciseFormatter`: they count business time, and they are the ticks `busdayaxis` gives the other libraries. A date formatter that a library sets itself stays; mplfinance sets one. For the busday labels there, set the formatter after the scale:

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
