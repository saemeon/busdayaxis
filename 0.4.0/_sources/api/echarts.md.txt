# ECharts

`busdayaxis.echarts` cuts the off-time out of an [ECharts](https://echarts.apache.org) 6 time axis with axis breaks. It returns plain option dicts and does not import ECharts or pyecharts. It works with [pyecharts](https://github.com/pyecharts/pyecharts) 2.1 or later and with any host that takes an ECharts option.

ECharts 6 has axis breaks: an interval with `gap: 0` takes no space on the axis. ECharts has no weekmask, no repeating break and no holiday calendar, so every night and weekend needs its own break. `busdayaxis.echarts` writes these breaks from a `BusdayMap`:

- `breaks(busday_map, start, end)`: the `breaks` of a time axis, one per collapsed interval (nights, weekends, holidays, lunch breaks and, in data mode, the data gaps). Breaks are sorted and never overlap.
- `axis(busday_map, start, end)`: the whole `xAxis` option. It adds the breaks, hides ECharts' break marks and puts the busdayaxis ticks on the axis (`customValues`, with a JavaScript `formatter` for the labels). Use it for more than a few breaks: ECharts labels both edges of every break, and with a hundred breaks these labels pile up.

```python
from pyecharts.charts import Line
from pyecharts.commons.utils import JsCode

import busdayaxis
from busdayaxis import echarts as becharts

busday_map = busdayaxis.BusdayMap(bushours=[(9.5, 12), (13.5, 17)])
chart = Line().add_xaxis(dates).add_yaxis("price", prices)
chart.set_global_opts(
    xaxis_opts=becharts.axis(busday_map, dates, js_code=JsCode)
)
```

`js_code` wraps the formatter so that the host writes it as JavaScript, not as a string. For pyecharts it is `JsCode`; leave it out to get the JavaScript source as a string. Dates are strings `"YYYY-MM-DD HH:MM:SS"` by default: ECharts reads them in the browser's time zone, as it reads date strings in the data. For data in epoch milliseconds, pass `epoch_ms=True` and set `useUTC: true`.

## Examples

[ECharts examples](../generated/gallery/echarts/index.rst)

## Alternatives

Without `busdayaxis.echarts`, you list ECharts' breaks one by one. The other common route is a category axis of date strings: every data point gets the same width.

## Limits

- `breaks` needs ECharts 6 (pyecharts 2.1 or later). `axis` needs ECharts 6.1 or later: on 6.0.0 its label formatter stops the chart from drawing (ECharts issue 21343, fixed in 6.1.0). pyecharts' default host and Panel 1.11 serve 6.0.0; load ECharts from jsDelivr instead (see the last item). Breaks are not available on category axes.
- The ticks of `axis` are fixed: they do not follow dataZoom. ECharts' own ticks would follow zoom, but with breaks it labels every break edge.
- ECharts draws a data point inside a break at the break's position. Leave out the points in collapsed time: a point there has the same position as the times one second before and after it. Keep `(busday_map.to_busday(dates - s) < pos) | (busday_map.to_busday(dates + s) > pos)`, with `pos = busday_map.to_busday(dates)` and `s = np.timedelta64(1, "s")`; this keeps the points at a close and at an open.
- `breaks` keeps time proportional, so it cannot give `spacing="equal"`. For equal spacing, plot `busday_map.to_busday(dates)` on a value axis.
- The dataZoom slider and its percentages count calendar time, not business time.
- `axis` returns its label formatter as JavaScript source in a string. NiceGUI's `ui.echart` runs a string as JavaScript only under a key that starts with `":"`, so rename the key: `x_axis["axisLabel"][":formatter"] = x_axis["axisLabel"].pop("formatter")`. With pyecharts, pass `js_code=JsCode` to `axis` and use `ui.echart.from_pyecharts(chart)`.
- pyecharts loads ECharts from `assets.pyecharts.org` by default. On 2026-12-17 that host served an expired certificate, and the charts stayed empty. To load the newest ECharts 6 from jsDelivr, set `CurrentConfig.ONLINE_HOST = "https://cdn.jsdelivr.net/npm/echarts@6/dist/"` before you create the chart.

## API

```{eval-rst}
.. automodule:: busdayaxis.echarts
   :members: breaks, axis
```
