# plotly

`busdayaxis.plotly` turns a `BusdayMap` into plotly axis settings. It returns plain dicts and does not import plotly; install plotly yourself.

Two routes:

- **Date axis with `rangebreaks`** (plotly's own way). `rangebreaks(busday_map, start, end)` cuts the off-time out of plotly's date axis. Time stays to scale. `tickvals(busday_map, start, end)` adds the busdayaxis ticks and labels.
- **Numeric axis.** Plot `busday_map.to_busday(dates)` on a linear axis and label it with `tickvals(busday_map, start, end, numeric=True)`. Use it for `spacing="equal"`, for `scattergl`, and for long data, where rangebreaks are slow.

## Ticks on zoom

`tickvals` labels the axis once. To label the axis again after each zoom and pan, pass the script of `zoom_ticks(busday_map, start, end)` to plotly. It works on both routes:

```python
script = bplotly.zoom_ticks(busday_map, dates)
fig.show(post_script=script)                  # or fig.write_html(path, post_script=script)
```

The script picks the tick frequency for the view as `BusdayMap.ticks` does, and labels the ticks as it does. Python computes the ticks of each frequency over the whole range, so the page grows with the range: about 0.2 MB for a month of 30-minute ticks, below 1 MB for ten years.

- The default renderer of JupyterLab and VS Code runs no scripts. Use `fig.show(renderer="browser", post_script=script)`, or show `fig.to_html(post_script=script)` with `IPython.display.HTML`.
- Dash runs no `post_script`. There, call `tickvals` in a callback on the graph's `relayoutData`.
- A frequency with more than 5000 ticks over the range is left out. Zoomed in further, the finest frequency stays.

## Examples

The [plotly examples](../generated/gallery/index.md#plotly) in the gallery compare the library's own axis (off-time shaded) with busdayaxis, on the same data.

## Alternatives

plotly's own `rangebreaks` cut weekends, hours and listed dates out of a date axis, and work well for these. busdayaxis does not replace them: `rangebreaks(busday_map, ...)` writes them for you from a calendar (holidays, lunch breaks, per-day hours) or from the gaps in your data, so one `BusdayMap` gives the same axis as in Matplotlib and the other libraries. If a fixed weekend and night break is all you need, plain `rangebreaks` are enough.

## Limits

- plotly hides data points that fall inside a break, and leaves the line open there. Pass `connectgaps=True` to the trace to close it. A point at the close stays visible: each break starts 1 ms after the close.
- WebGL traces (`scattergl`) ignore rangebreaks. plotly express draws `px.line` and `px.scatter` with WebGL when the data has more than 1000 rows, and the chart is then empty. Pass `render_mode="svg"`, or use the numeric axis.
- `tickvals` ticks are fixed: they do not change when you zoom. See [Ticks on zoom](#ticks-on-zoom).
- plotly.js before 4.3.1 hides the plot when rangebreaks overlap (plotly.js issue 7270). `rangebreaks` never writes overlapping breaks, so it needs `start` and `end` for any schedule other than "weekends only" or "nights only".

## API

::: busdayaxis.plotly
    options:
      show_source: false
      members:
        - rangebreaks
        - tickvals
        - zoom_ticks
