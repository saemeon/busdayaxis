# Altair

`busdayaxis.altair` puts a busday axis into Altair (Vega-Lite). Altair is imported only when you call `x`; install Altair yourself.

Vega-Lite has no time axis that leaves out time. The route of `busdayaxis`:

- Add a column of axis positions, `busday_map.to_busday(dates)`, and plot it on a quantitative axis. Pan and zoom work.
- `x(busday_map, start, end, field=...)` returns the `alt.X`: the tick positions of `BusdayMap.ticks` as `axis.values`, a `labelExpr` that gives each its label, and the offset text as title (a chained `.title(...)` replaces it). `axis` and `scale` give the same as plain dicts, for your own `alt.X` or `alt.Y`.
- Keep the dates in another column, for tooltips (`"date:T"`).

## Examples

The [Altair examples](../generated/gallery/index.md#altair) in the gallery compare the library's own axis (off-time shaded) with busdayaxis, on the same data.

## Alternatives

Vega-Lite has no time scale that leaves time out; its scales for dates are `time` and `utc`. The usual workaround is an ordinal axis of date strings: every data point gets the same width, and the labels are hard to control. We found no other package for this (December 2026).

## Limits

- Ticks are fixed: they do not change when you zoom. Ticks outside the view disappear, and no new ticks appear, so zoomed in far, the axis can show one tick or none.
- The x values are business-time positions, not dates. Selections and filters on x work in positions; use the date column for anything that needs dates.
- A chained `.axis(...)` or `.scale(...)` on the result of `x` replaces the whole axis or scale, and the busday ticks or domain are lost. Add properties to the dicts instead: `alt.X("pos:Q", axis=alt.Axis(**baltair.axis(...), labelAngle=-45), scale=alt.Scale(**baltair.scale(...)))`.

## API

::: busdayaxis.altair
    options:
      show_source: false
      members:
        - x
        - axis
        - scale
