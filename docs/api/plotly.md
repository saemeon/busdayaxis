# plotly

`busdayaxis.plotly` turns a `BusdayMap` into plotly axis settings. It returns plain dicts and does not import plotly; install plotly yourself.

Two routes:

- **Date axis with `rangebreaks`** (plotly's own way). `rangebreaks(busday_map, start, end)` cuts the off-time out of plotly's date axis. Time stays to scale. `tickvals(busday_map, start, end)` adds the busdayaxis ticks and labels.
- **Numeric axis.** Plot `busday_map.to_busday(dates)` on a linear axis and label it with `tickvals(busday_map, start, end, numeric=True)`. Use it for `spacing="equal"`, for `scattergl`, and for long data, where rangebreaks are slow.

## Examples

Each example compares the library's own axis (off-time shaded) with busdayaxis, on the same data. The [gallery](../generated/gallery/index.md) shows them, with their code.

- [Remove weekends](../generated/gallery/plotly/plot_plotly_1_remove_weekend.md): Hourly prices that do not move on Saturday and Sunday. On plotly's date axis each weekend is a flat plateau (shaded). `rangebreaks(BusdayMap())` cuts the weekends out.
- [Business hours](../generated/gallery/plotly/plot_plotly_2_business_hours.md): 15-minute prices that move only from 09:00 to 17:00. On plotly's date axis the nights and the weekend are plateaus that take most of the width. busdayaxis cuts them out and labels the axis with its own ticks (`tickvals`).
- [Lunch break and holiday](../generated/gallery/plotly/plot_plotly_3_lunch_and_holiday.md): Trading 09:00-12:00 and 13:30-17:00, with Monday 20 January a holiday. Every pause is a plateau on plotly's date axis; busdayaxis cuts them all out.
- [Gaps in the data](../generated/gallery/plotly/plot_plotly_4_data_gaps.md): No data on Thursday 9 January (a trading halt), and none at night or at the weekend. plotly draws straight lines across the missing time. Data mode (`BusdayMap(data=dates)`) cuts out what the data leaves out; each gap keeps one step. With `spacing="equal"` every data point gets the same width, on a numeric axis.
- [Session opens at a half hour](../generated/gallery/plotly/plot_plotly_5_half_hour_open.md): A market open at 09:30. The usual recipe, an hour pattern with bounds `[16, 9]`, cuts whole hours and leaves an empty half hour every morning (shaded). `BusdayMap(bushours=(9.5, 16))` cuts exactly the closed time.
- [Tick labels on a cut axis](../generated/gallery/plotly/plot_plotly_6_tick_labels.md): With rangebreaks, plotly still places its ticks in calendar time: a weekly tick can name a Sunday or a holiday, dates that are not on the axis. `tickvals` puts the ticks on business days: the first business day of each week.

## Limits

- plotly hides data points that fall inside a break, and leaves the line open there. Pass `connectgaps=True` to the trace to close it.
- Ticks are fixed: they do not change when you zoom.
- plotly.js before 4.3.1 hides the plot when rangebreaks overlap (plotly.js issue 7270). `rangebreaks` never writes overlapping breaks, so it needs `start` and `end` for any schedule other than "weekends only" or "nights only".

## API

::: busdayaxis.plotly
    options:
      show_source: false
      members:
        - rangebreaks
        - tickvals
