# Matplotlib

The busday scale and its locators, for Matplotlib and for the libraries that draw on Matplotlib axes. For other plotting libraries, see [BusdayMap](busdaymap.md) and the library pages.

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
