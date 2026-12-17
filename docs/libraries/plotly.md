# plotly

`busdayaxis.plotly` turns a `BusdayMap` into plotly axis settings. It returns plain dicts and does not import plotly; install plotly yourself.

Two routes:

- **Date axis with `rangebreaks`** (plotly's own way). `rangebreaks(busday_map, start, end)` cuts the off-time out of plotly's date axis. Time stays to scale. `tickvals(busday_map, start, end)` adds the busdayaxis ticks and labels.
- **Numeric axis.** Plot `busday_map.to_busday(dates)` on a linear axis and label it with `tickvals(busday_map, start, end, numeric=True)`. Use it for `spacing="equal"`, for `scattergl`, and for long data, where rangebreaks are slow.

## Example

<iframe src="../../assets/libraries/plotly.html" width="100%" height="1500" style="border: none"></iframe>

```python
--8<-- "examples_plotly/plotly_busday.py"
```

## Limits

- Ticks are fixed: they do not change when you zoom.
- plotly.js before 4.3.1 hides the plot when rangebreaks overlap (plotly.js issue 7270). `rangebreaks` never writes overlapping breaks, so it needs `start` and `end` for any schedule other than "weekends only" or "nights only".
