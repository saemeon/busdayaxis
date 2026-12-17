# plotly

`busdayaxis.plotly` turns a `BusdayMap` into plotly axis settings. It returns plain dicts and does not import plotly; install plotly yourself.

Two routes:

- **Date axis with `rangebreaks`** (plotly's own way). `rangebreaks(busday_map, start, end)` cuts the off-time out of plotly's date axis. Time stays to scale. `tickvals(busday_map, start, end)` adds the busdayaxis ticks and labels.
- **Numeric axis.** Plot `busday_map.to_busday(dates)` on a linear axis and label it with `tickvals(busday_map, start, end, numeric=True)`. Use it for `spacing="equal"`, for `scattergl`, and for long data, where rangebreaks are slow.

Each example below compares plotly's plain date axis with busdayaxis. The scripts are in `examples_plotly/`; run one to rewrite its chart.

## Remove weekends

Hourly prices that do not move on Saturday and Sunday. On plotly's date axis each weekend is a flat plateau (shaded). `rangebreaks(BusdayMap())` cuts the weekends out.

<iframe src="../../assets/libraries/plotly/plot_1_remove_weekend.html" width="100%" height="560" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples_plotly/plot_1_remove_weekend.py"
    ```

## Business hours

15-minute prices that move only from 09:00 to 17:00. On plotly's date axis the nights and the weekend are plateaus that take most of the width. busdayaxis cuts them out and labels the axis with its own ticks (`tickvals`).

<iframe src="../../assets/libraries/plotly/plot_2_business_hours.html" width="100%" height="560" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples_plotly/plot_2_business_hours.py"
    ```

## Lunch break and holiday

Trading 09:00-12:00 and 13:30-17:00, with Monday 20 January a holiday. Every pause is a plateau on plotly's date axis; busdayaxis cuts them all out.

<iframe src="../../assets/libraries/plotly/plot_3_lunch_and_holiday.html" width="100%" height="560" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples_plotly/plot_3_lunch_and_holiday.py"
    ```

## Gaps in the data

No data on Thursday 9 January (a trading halt), and none at night or at the weekend. plotly draws straight lines across the missing time. Data mode (`BusdayMap(data=dates)`) cuts out what the data leaves out; each gap keeps one step. With `spacing="equal"` every data point gets the same width, on a numeric axis.

<iframe src="../../assets/libraries/plotly/plot_4_data_gaps.html" width="100%" height="780" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples_plotly/plot_4_data_gaps.py"
    ```

## Limits

- plotly hides data points that fall inside a break, and leaves the line open there. Pass `connectgaps=True` to the trace to close it.
- Ticks are fixed: they do not change when you zoom.
- plotly.js before 4.3.1 hides the plot when rangebreaks overlap (plotly.js issue 7270). `rangebreaks` never writes overlapping breaks, so it needs `start` and `end` for any schedule other than "weekends only" or "nights only".
