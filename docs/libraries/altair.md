# Altair

`busdayaxis.altair` puts a busday axis into Altair (Vega-Lite). Altair is imported only when you call `x`; install Altair yourself.

Vega-Lite has no time axis that leaves out time. The route of `busdayaxis`:

- Add a column of axis positions, `busday_map.to_busday(dates)`, and plot it on a quantitative axis. Pan and zoom work.
- `x(busday_map, field, start, end)` returns the `alt.X`: the tick positions of `BusdayMap.ticks` as `axis.values`, a `labelExpr` that gives each its label, and the offset text as axis title. `axis` and `scale` give the same as plain dicts, for your own `alt.X` or `alt.Y`.
- Keep the dates in another column, for tooltips (`"date:T"`).

Each example below compares Altair's temporal axis with busdayaxis. Drag a busdayaxis chart to pan, scroll to zoom. The scripts are in `examples_altair/`; run one to rewrite its chart.

## Remove weekends

Hourly prices that do not move on Saturday and Sunday. On Altair's temporal axis each weekend is a flat plateau (shaded). On the busday axis of `BusdayMap()` the weekends are gone.

<iframe src="../../assets/libraries/altair/plot_1_remove_weekend.html" width="100%" height="520" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples_altair/plot_1_remove_weekend.py"
    ```

## Business hours

15-minute prices that move only from 09:00 to 17:00. On Altair's temporal axis the nights and the weekend are plateaus that take most of the width. busdayaxis cuts them out, with its own ticks and labels.

<iframe src="../../assets/libraries/altair/plot_2_business_hours.html" width="100%" height="520" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples_altair/plot_2_business_hours.py"
    ```

## Lunch break and holiday

Trading 09:00-12:00 and 13:30-17:00, with Monday 20 January a holiday. Every pause is a plateau on Altair's temporal axis; busdayaxis cuts them all out.

<iframe src="../../assets/libraries/altair/plot_3_lunch_and_holiday.html" width="100%" height="520" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples_altair/plot_3_lunch_and_holiday.py"
    ```

## Gaps in the data

No data on Thursday 9 January (a trading halt), and none at night or at the weekend. Altair draws straight lines across the missing time. Data mode (`BusdayMap(data=dates)`) cuts out what the data leaves out; each gap keeps one step. With `spacing="equal"` every data point gets the same width.

<iframe src="../../assets/libraries/altair/plot_4_data_gaps.html" width="100%" height="760" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples_altair/plot_4_data_gaps.py"
    ```

## The ordinal workaround

The usual way to leave out time in Altair is an ordinal axis of date strings (altair issue 1904). The gaps are gone, but every entry is a label, and pan and zoom do not work: scale bindings need a continuous scale. busdayaxis gives the same shape on a quantitative axis, with sparse labels, and pan and zoom.

<iframe src="../../assets/libraries/altair/plot_5_ordinal_workaround.html" width="100%" height="600" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples_altair/plot_5_ordinal_workaround.py"
    ```

## Limits

- Ticks are fixed: they do not change when you zoom. Ticks outside the view disappear, and no new ticks appear, so zoomed in far, the axis can show one tick or none.
- The x values are business-time positions, not dates. Selections and filters on x work in positions; use the date column for anything that needs dates.
