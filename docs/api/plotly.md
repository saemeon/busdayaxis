# plotly

`busdayaxis.plotly` turns a `BusdayMap` into plotly axis settings. It returns plain dicts and does not import plotly; install plotly yourself.

Two routes:

- **Date axis with `rangebreaks`** (plotly's own way). `rangebreaks(busday_map, start, end)` cuts the off-time out of plotly's date axis. Time stays to scale. `tickvals(busday_map, start, end)` adds the busdayaxis ticks and labels.
- **Numeric axis.** Plot `busday_map.to_busday(dates)` on a linear axis and label it with `tickvals(busday_map, start, end, numeric=True)`. Use it for `spacing="equal"`, for `scattergl`, and for long data, where rangebreaks are slow.

## Examples

The [plotly examples](../generated/gallery/index.md#plotly) in the gallery compare the library's own axis (off-time shaded) with busdayaxis, on the same data.

## Alternatives

plotly's own `rangebreaks` cut weekends, hours and listed dates out of a date axis, and work well for these. busdayaxis does not replace them: `rangebreaks(busday_map, ...)` writes them for you from a calendar (holidays, lunch breaks, per-day hours) or from the gaps in your data, so one `BusdayMap` gives the same axis as in Matplotlib and the other libraries. If a fixed weekend and night break is all you need, plain `rangebreaks` are enough.

## Limits

- plotly hides data points that fall inside a break, and leaves the line open there. Pass `connectgaps=True` to the trace to close it. A point at the close stays visible: each break starts 1 ms after the close.
- WebGL traces (`scattergl`) ignore rangebreaks. plotly express draws `px.line` and `px.scatter` with WebGL when the data has more than 1000 rows, and the chart is then empty. Pass `render_mode="svg"`, or use the numeric axis.
- Ticks are fixed: they do not change when you zoom.
- plotly.js before 4.3.1 hides the plot when rangebreaks overlap (plotly.js issue 7270). `rangebreaks` never writes overlapping breaks, so it needs `start` and `end` for any schedule other than "weekends only" or "nights only".

## API

::: busdayaxis.plotly
    options:
      show_source: false
      members:
        - rangebreaks
        - tickvals
