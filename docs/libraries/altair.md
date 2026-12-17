# Altair

`busdayaxis.altair` puts a busday axis into Altair (Vega-Lite). Altair is imported only when you call `x`; install Altair yourself.

Vega-Lite has no time axis that leaves out time. The usual workaround is an ordinal axis of date strings: the gaps are gone, but every entry gets the same width, every entry is a label, and pan and zoom do not work (scale bindings need a continuous scale).

The route of `busdayaxis`:

- Add a column of axis positions, `busday_map.to_busday(dates)`, and plot it on a quantitative axis. Pan and zoom work.
- `x(busday_map, field, start, end)` returns the `alt.X`: the tick positions of `BusdayMap.ticks` as `axis.values`, a `labelExpr` that gives each its label, and the offset text as axis title. `axis` and `scale` give the same as plain dicts, for your own `alt.X` or `alt.Y`.
- Keep the dates in another column, for tooltips (`"date:T"`).

## Example

<iframe src="../../assets/libraries/altair.html" width="100%" height="1000" style="border: none"></iframe>

```python
--8<-- "examples_altair/altair_busday.py"
```

## Limits

- Ticks are fixed: they do not change when you zoom. Ticks outside the view disappear, and no new ticks appear, so zoomed in far, the axis can show one tick or none.
- The x values are business-time positions, not dates. Selections and filters on x work in positions; use the date column for anything that needs dates.
