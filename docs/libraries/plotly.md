# plotly

`busdayaxis.plotly` turns a `BusdayMap` into plotly axis settings. It returns plain dicts and does not import plotly; install plotly yourself.

Two routes:

- **Date axis with `rangebreaks`** (plotly's own way). `rangebreaks(busday_map, start, end)` cuts the off-time out of plotly's date axis. Time stays to scale. `tickvals(busday_map, start, end)` adds the busdayaxis ticks and labels.
- **Numeric axis.** Plot `busday_map.to_busday(dates)` on a linear axis and label it with `tickvals(busday_map, start, end, numeric=True)`. Use it for `spacing="equal"`, for `scattergl`, and for long data, where rangebreaks are slow.

Each example below compares plotly's plain date axis with busdayaxis. The scripts are in `examples/plotly/`, and the [examples gallery](../generated/gallery/index.md) shows them too.

## Remove weekends

Hourly prices that do not move on Saturday and Sunday. On plotly's date axis each weekend is a flat plateau (shaded). `rangebreaks(BusdayMap())` cuts the weekends out.

<iframe src="../../generated/gallery/plotly/images/mkd_glr_plot_plotly_1_remove_weekend_001.html" width="100%" height="520" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/plotly/plot_plotly_1_remove_weekend.py"
    ```

## Business hours

15-minute prices that move only from 09:00 to 17:00. On plotly's date axis the nights and the weekend are plateaus that take most of the width. busdayaxis cuts them out and labels the axis with its own ticks (`tickvals`).

<iframe src="../../generated/gallery/plotly/images/mkd_glr_plot_plotly_2_business_hours_001.html" width="100%" height="520" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/plotly/plot_plotly_2_business_hours.py"
    ```

## Lunch break and holiday

Trading 09:00-12:00 and 13:30-17:00, with Monday 20 January a holiday. Every pause is a plateau on plotly's date axis; busdayaxis cuts them all out.

<iframe src="../../generated/gallery/plotly/images/mkd_glr_plot_plotly_3_lunch_and_holiday_001.html" width="100%" height="520" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/plotly/plot_plotly_3_lunch_and_holiday.py"
    ```

## Gaps in the data

No data on Thursday 9 January (a trading halt), and none at night or at the weekend. plotly draws straight lines across the missing time. Data mode (`BusdayMap(data=dates)`) cuts out what the data leaves out; each gap keeps one step. With `spacing="equal"` every data point gets the same width, on a numeric axis.

<iframe src="../../generated/gallery/plotly/images/mkd_glr_plot_plotly_4_data_gaps_001.html" width="100%" height="770" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/plotly/plot_plotly_4_data_gaps.py"
    ```

## Session opens at a half hour

A market open at 09:30. The usual recipe, an hour pattern with bounds `[16, 9]`, cuts whole hours and leaves an empty half hour every morning (shaded). `BusdayMap(bushours=(9.5, 16))` cuts exactly the closed time.

<iframe src="../../generated/gallery/plotly/images/mkd_glr_plot_plotly_5_half_hour_open_001.html" width="100%" height="770" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/plotly/plot_plotly_5_half_hour_open.py"
    ```

## Tick labels on a cut axis

With rangebreaks, plotly still places its ticks in calendar time: a weekly tick can name a Sunday or a holiday, dates that are not on the axis. `tickvals` puts the ticks on business days: the first business day of each week.

<iframe src="../../generated/gallery/plotly/images/mkd_glr_plot_plotly_6_tick_labels_001.html" width="100%" height="520" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/plotly/plot_plotly_6_tick_labels.py"
    ```

## Limits

- plotly hides data points that fall inside a break, and leaves the line open there. Pass `connectgaps=True` to the trace to close it.
- Ticks are fixed: they do not change when you zoom.
- plotly.js before 4.3.1 hides the plot when rangebreaks overlap (plotly.js issue 7270). `rangebreaks` never writes overlapping breaks, so it needs `start` and `end` for any schedule other than "weekends only" or "nights only".
