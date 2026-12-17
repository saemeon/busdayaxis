# ECharts

`busdayaxis.echarts` cuts the off-time out of an [ECharts](https://echarts.apache.org) 6 time axis with axis breaks. It returns plain option dicts and does not import ECharts or pyecharts. It works with [pyecharts](https://github.com/pyecharts/pyecharts) 2.1 or later (`pip install pyecharts`) and with any host that takes an ECharts option.

ECharts 6 has axis breaks: an interval with `gap: 0` takes no space on the axis. ECharts has no weekmask, no repeating break and no holiday calendar, so you have to list every night and weekend yourself. `busdayaxis.echarts` writes that list from a `BusdayMap`:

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
    xaxis_opts=becharts.axis(busday_map, dates[0], dates[-1], js_code=JsCode)
)
```

`js_code` wraps the formatter so that the host writes it as JavaScript, not as a string. For pyecharts it is `JsCode`; leave it out to get the JavaScript source as a string. Dates are strings `"YYYY-MM-DD HH:MM:SS"` by default: ECharts reads them in the browser's time zone, as it reads date strings in the data. For data in epoch milliseconds, pass `epoch_ms=True` and set `useUTC: true`.

## Examples

Each example compares the library's own axis (off-time shaded) with busdayaxis, on the same data. The [gallery](../generated/gallery/index.md) shows them, with their code.

- [Remove weekends](../generated/gallery/echarts/plot_echarts_1_remove_weekend.md): Hourly prices that do not move on Saturday and Sunday. On ECharts' time axis each weekend is a flat plateau (shaded). `breaks(BusdayMap(), start, end)` writes the breaks that cut the weekends out.
- [Business hours](../generated/gallery/echarts/plot_echarts_2_business_hours.md): 15-minute prices that move only from 09:00 to 17:00. The nights and the weekend take most of the width on ECharts' time axis. `axis(...)` cuts them out and labels the axis with the busdayaxis ticks.
- [Lunch break, holiday and half-hour open](../generated/gallery/echarts/plot_echarts_3_lunch_and_holiday.md): Trading 09:30-12:00 and 13:30-17:00, with Monday 20 January a holiday. busdayaxis writes one break per pause, and its ticks skip the holiday.
- [Gaps in the data](../generated/gallery/echarts/plot_echarts_4_data_gaps.md): No data on Thursday 9 January (a trading halt), and none at night or at the weekend. ECharts draws straight lines across the missing time. Data mode (`BusdayMap(data=dates)`) cuts out what the data leaves out; each gap keeps one step.
- [Many breaks: tick labels](../generated/gallery/echarts/plot_echarts_5_many_breaks.md): Three months of half-hourly prices with a lunch break: 125 breaks. With breaks alone, ECharts' labels at the break edges pile up into a black band. `axis` shows the busdayaxis ticks instead.

## Limits

- Needs ECharts 6 (pyecharts 2.1 or later). Breaks are not available on category axes.
- The ticks of `axis` are fixed: they do not follow dataZoom. ECharts' own ticks would follow zoom, but with breaks it labels every break edge.
- ECharts draws a data point inside a break at the break's position. Leave out the points in collapsed time (for example `busday_map.from_busday(busday_map.to_busday(dates)) == dates`).
- `breaks` keeps time proportional, so it cannot give `spacing="equal"`. For equal spacing, plot `busday_map.to_busday(dates)` on a value axis.
- The dataZoom slider and its percentages count calendar time, not business time.
- pyecharts loads ECharts from `assets.pyecharts.org` by default. On 2026-12-17 that host served an expired certificate, and the charts stayed empty. Setting `CurrentConfig.ONLINE_HOST = "https://cdn.jsdelivr.net/npm/echarts@6/dist/"` before you create the chart loads the same ECharts build from jsDelivr.

## API

::: busdayaxis.echarts
    options:
      show_source: false
      members:
        - breaks
        - axis
