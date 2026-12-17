# dygraphs

`busdayaxis.dygraphs` gives a busday x axis to [dygraphs](https://github.com/saemeon/dygraphs), the Python wrapper of the dygraphs JavaScript library. It returns keyword arguments for `Dygraph.axis("x", ...)` and does not import dygraphs; install it yourself (`pip install dygraphs`).

dygraphs has no date axis with breaks, so the route is a numeric axis:

- Plot `busday_map.to_busday(dates)` as the x values.
- `axis(busday_map, dates)` gives a JavaScript `ticker` with the busdayaxis ticks, a `value_formatter` that shows the real date in the legend, and the offset text (the year or date the tick labels leave out) as the axis label.

```python
from dygraphs import Dygraph

import busdayaxis
from busdayaxis import dygraphs as bdygraphs

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
chart = Dygraph({"x": busday_map.to_busday(dates).tolist(), "price": prices})
chart.axis("x", **bdygraphs.axis(busday_map, dates))
```

The ticks follow zoom. `axis` computes the ticks of the full range at several frequencies (`ZOOM_FREQS`: years down to 5 minutes). When the view changes, the ticker takes the finest of these levels whose ticks in view fit the axis width (dygraphs' `pixelsPerLabel`). With `freq=` the ticks are fixed.

Each example below shows one problem people have with time axes, on dygraphs' own axis first (off-time shaded), and the fix with busdayaxis below, on the same data. Drag across a chart to zoom, double-click to reset, or use the range selector under the busdayaxis chart. The scripts are in `examples/dygraphs/`, and the [examples gallery](../generated/gallery/index.md) shows them too.

## Remove weekends

Problem: every weekend shows as a flat plateau or a long straight line. Hourly prices that do not move on Saturday and Sunday. On dygraphs' date axis each weekend is a flat plateau (shaded). With busdayaxis the weekends are gone.

<iframe src="../../generated/gallery/dygraphs/images/mkd_glr_plot_dygraphs_1_remove_weekend_001.html" width="100%" height="560" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/dygraphs/plot_dygraphs_1_remove_weekend.py"
    ```

## Business hours

Problem: on an intraday chart the nights and the weekend take most of the width. 15-minute prices that move only from 09:00 to 17:00. On dygraphs' date axis the nights and the weekend are plateaus that take most of the width. busdayaxis cuts them out. Zoom into one day: the ticks change from days to hours and minutes.

<iframe src="../../generated/gallery/dygraphs/images/mkd_glr_plot_dygraphs_2_business_hours_001.html" width="100%" height="560" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/dygraphs/plot_dygraphs_2_business_hours.py"
    ```

## Lunch break and holiday

Problem: once the weekends are gone, holidays (and the lunch break) still show. Trading 09:00-12:00 and 13:30-17:00, with Monday 20 January a holiday. Every pause is a plateau on dygraphs' date axis; busdayaxis cuts them all out.

<iframe src="../../generated/gallery/dygraphs/images/mkd_glr_plot_dygraphs_3_lunch_and_holiday_001.html" width="100%" height="560" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/dygraphs/plot_dygraphs_3_lunch_and_holiday.py"
    ```

## Gaps in the data

Problem: gaps in the data itself are drawn as long straight lines. No data on Thursday 9 January (a trading halt), and none at night or at the weekend. dygraphs draws straight lines across the missing time (shaded). Data mode (`BusdayMap(data=dates)`) cuts out what the data leaves out; each gap keeps one step. With `spacing="equal"` every data point gets the same width.

<iframe src="../../generated/gallery/dygraphs/images/mkd_glr_plot_dygraphs_4_data_gaps_001.html" width="100%" height="820" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/dygraphs/plot_dygraphs_4_data_gaps.py"
    ```

## Plot against the row number

Problem: tick labels land on odd times once the off-time is cut. A common way to cut the off-time in dygraphs is to plot against the row number and label each tick with the date of its row. The gaps are gone, but the ticks fall on round row numbers: their times shift from day to day (14:00, then 11:00 and 16:00), and no tick marks where a day starts. busdayaxis puts its ticks on day starts and round hours.

<iframe src="../../generated/gallery/dygraphs/images/mkd_glr_plot_dygraphs_5_row_number_001.html" width="100%" height="560" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/dygraphs/plot_dygraphs_5_row_number.py"
    ```

## Limits

- The axis label (the offset text) is the one for the full range. It does not change when you zoom.
- The zoom levels are computed for the full range in Python and written into the page. Levels with more than `max_ticks` ticks are left out, so on long data the finest levels may be missing. The legend table has one date per data point.
- The legend shows the date of the nearest data point, from a table, not from an inverse map in JavaScript.
- Synchronised charts (`Dygraph(group=...)`) share the x range; this works only if all charts use the same `BusdayMap`.
