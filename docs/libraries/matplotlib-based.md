# seaborn, pandas, mplfinance, Prophet

These libraries draw on Matplotlib axes, so the busday scale applies without an adapter. Set the scale on the axes after the library has drawn. The tests in `tests/test_works_with.py` check, for each library, that Fri 17:00 and Mon 09:00 share one position with `bushours=(9, 17)`.

## seaborn

Works.

```python
sns.lineplot(data=df, x="time", y="price", hue="stock", ax=ax)
ax.set_xscale("busday", bushours=(9, 17))
```

If you set the scale first, seaborn computes in axis coordinates and maps the values back. A point at a closed boundary then returns as the next opening time (Fri 17:00 as Mon 09:00). The point is drawn at the same position.

Example: [seaborn](../generated/gallery/other_libraries/plot_seaborn.md).

## pandas `.plot`

Needs a flag when the index has a regular frequency (`index.freq` is set, for example from `pd.date_range(..., freq="h")`). Then pandas plots periods, not dates. Pass `x_compat=True`. An index without a frequency needs no flag.

```python
series.plot(ax=ax, x_compat=True)
ax.set_xscale("busday", bushours=(9, 17))
```

Example: [pandas](../generated/gallery/other_libraries/plot_pandas.md).

## mplfinance

Needs a flag: `show_nontrading=True`. Without it, mplfinance plots row numbers, not dates. Pass your own axes (`ax=`, external axes) and set the scale after `mpf.plot`. If you set it before, Matplotlib gets the axis limits wrong, as for `Axes.vlines` (see the known limitations). mplfinance sizes the candles from calendar time; give their width in days.

```python
mpf.plot(
    df,
    type="candle",
    ax=ax,
    volume=ax_vol,
    show_nontrading=True,
    update_width_config={"candle_width": 0.6 / 24, "volume_width": 0.6 / 24},
)
for a in (ax, ax_vol):
    a.set_xscale("busday", bushours=(9, 17))
```

Example: [mplfinance](../generated/gallery/other_libraries/plot_mplfinance.md).

## Prophet

Works. `model.plot` returns a Matplotlib figure. For the plotly figure of `plot_plotly`, use [`busdayaxis.plotly.rangebreaks`](plotly.md).

```python
fig = model.plot(forecast)
fig.axes[0].set_xscale("busday", bushours=(9, 17))

fig = plot_plotly(model, forecast)
busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
fig.update_xaxes(rangebreaks=bplotly.rangebreaks(busday_map, start, end))
```

Example: [Prophet](../generated/gallery/other_libraries/plot_prophet.md).
