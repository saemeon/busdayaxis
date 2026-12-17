# Altair

`busdayaxis.altair` puts a busday axis into Altair (Vega-Lite). Altair is imported only when you call `x`; install Altair yourself.

Vega-Lite has no time axis that leaves out time. The route of `busdayaxis`:

- Add a column of axis positions, `busday_map.to_busday(dates)`, and plot it on a quantitative axis. Pan and zoom work.
- `x(busday_map, field, start, end)` returns the `alt.X`: the tick positions of `BusdayMap.ticks` as `axis.values`, a `labelExpr` that gives each its label, and the offset text as axis title. `axis` and `scale` give the same as plain dicts, for your own `alt.X` or `alt.Y`.
- Keep the dates in another column, for tooltips (`"date:T"`).

Each example below shows a problem people have with time axes in Altair: first Altair's temporal axis, with the empty time shaded, then the fix with busdayaxis on the same data. Drag a busdayaxis chart to pan, scroll to zoom. The scripts are in `examples/altair/`, and the [examples gallery](../generated/gallery/index.md) shows them too.

## Weekends as flat plateaus

On an hourly price chart every weekend is a flat plateau two days wide, although nothing happens. `BusdayMap()` leaves the weekends out.

<iframe src="../../generated/gallery/altair/images/mkd_glr_plot_altair_1_remove_weekend_001.html" width="100%" height="520" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/altair/plot_altair_1_remove_weekend.py"
    ```

## Nights take most of the width

On an intraday chart the nights and the weekend take most of the width, and the trading hours are squeezed between plateaus. `BusdayMap(bushours=(9, 17))` leaves them out, with ticks and labels in business time.

<iframe src="../../generated/gallery/altair/images/mkd_glr_plot_altair_2_business_hours_001.html" width="100%" height="520" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/altair/plot_altair_2_business_hours.py"
    ```

## Holidays next to the weekends

Daily closes over the turn of the year still show the exchange holidays as plateaus, next to the weekends. `BusdayMap(holidays=...)` leaves them out; `busdayaxis.holidays_from_exchange` gives the dates of an exchange.

<iframe src="../../generated/gallery/altair/images/mkd_glr_plot_altair_3_holidays_001.html" width="100%" height="520" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/altair/plot_altair_3_holidays.py"
    ```

## Gaps in the data

No data at night, at the weekend and on Thursday 9 January (a trading halt). Altair draws long straight lines across the missing time. Data mode, `BusdayMap(data=dates)`, leaves out what the data leaves out; each gap keeps one step.

<iframe src="../../generated/gallery/altair/images/mkd_glr_plot_altair_4_data_gaps_001.html" width="100%" height="520" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/altair/plot_altair_4_data_gaps.py"
    ```

## Equal width per data point, with pan and zoom

People want every data point to take the same width, as on a category axis. The usual workaround in Altair is an ordinal axis of date strings (middle): the gaps are gone, but every entry is a label, and pan and zoom no longer work, because scale bindings need a continuous scale. `BusdayMap(data=dates, spacing="equal")` on a quantitative axis gives equal width, sparse date labels, and pan and zoom (bottom).

<iframe src="../../generated/gallery/altair/images/mkd_glr_plot_altair_5_ordinal_workaround_001.html" width="100%" height="830" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/altair/plot_altair_5_ordinal_workaround.py"
    ```

## Limits

- Ticks are fixed: they do not change when you zoom. Ticks outside the view disappear, and no new ticks appear, so zoomed in far, the axis can show one tick or none.
- The x values are business-time positions, not dates. Selections and filters on x work in positions; use the date column for anything that needs dates.
