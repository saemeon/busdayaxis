# Bokeh and hvPlot

`busdayaxis.bokeh` labels a Bokeh axis of business time. Bokeh has no date axis with gaps, so plot `busday_map.to_busday(dates)` on Bokeh's linear axis and label it with the busdayaxis ticks. The same works in hvPlot and HoloViews, which draw with Bokeh. Install Bokeh (and hvPlot) yourself.

Two routes, both for `p.xaxis.update(**...)`:

- **Ticks that follow pan and zoom.** `zoom_ticker(busday_map, start, end)` returns a `CustomJSTicker` and a `CustomJSTickFormatter`. Python computes the ticks and labels of every tick frequency over the range; in the browser, the ticker picks the frequency for the visible range, as `BusdayMap.ticks` does.
- **Fixed ticks.** `fixed_ticker(busday_map, start, end)` returns plain values: the tick positions (Bokeh makes a `FixedTicker`), their labels (`major_label_overrides`) and the offset text as the axis label. It does not import Bokeh.

For the real date in the hover, add a column of dates to the data source and show it with a datetime formatter.

Each example below shows a problem people have with time series in Bokeh or hvPlot: first as they see it, on the plain axis (the off-time shaded), then with busdayaxis on the same data. Pan and zoom the busdayaxis plots: their ticks follow, except in the lunch-break example. The scripts are in `examples/bokeh/`, and the [examples gallery](../generated/gallery/index.md) shows them too.

## Remove weekends

On a price chart, every weekend shows as a flat plateau that takes two sevenths of the width. Top: hourly prices on Bokeh's date axis. Bottom: busdayaxis plots `BusdayMap().to_busday(dates)` and leaves the weekends out.

<iframe src="../../generated/gallery/bokeh/images/mkd_glr_plot_bokeh_1_remove_weekend_001.html" width="100%" height="510" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/bokeh/plot_bokeh_1_remove_weekend.py"
    ```

## Business hours

On an intraday chart, the nights and the weekend take most of the width. Top: 15-minute prices, trading 09:00 to 17:00, on Bokeh's date axis. Bottom: busdayaxis leaves the off-hours out; zoom in to see hourly ticks.

<iframe src="../../generated/gallery/bokeh/images/mkd_glr_plot_bokeh_2_business_hours_001.html" width="100%" height="510" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/bokeh/plot_bokeh_2_business_hours.py"
    ```

## Holiday and lunch break

A chart cleaned of weekends still shows exchange holidays, and an intraday chart the lunch break. Top: trading 09:00-12:00 and 13:30-17:00, with Monday 20 January a holiday, on Bokeh's date axis. Bottom: busdayaxis leaves out the holiday with the weekend, and the lunch breaks. The ticks here are fixed (`fixed_ticker`).

<iframe src="../../generated/gallery/bokeh/images/mkd_glr_plot_bokeh_3_lunch_and_holiday_001.html" width="100%" height="510" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/bokeh/plot_bokeh_3_lunch_and_holiday.py"
    ```

## Gaps in the data

Gaps in the data itself (nights, a weekend, a trading halt) are drawn as long straight lines. And people want every data point to get the same width, as on a category axis, but keep pan, zoom and date labels. Top: prices every 30 minutes in the morning and every hour in the afternoon, with no data on Thursday 9 January, on Bokeh's date axis. Middle: data mode (`BusdayMap(data=dates)`) leaves out the gaps the data shows; each keeps one step. Bottom: with `spacing="equal"` every data point gets the same width; pan and zoom work, and the ticks follow.

<iframe src="../../generated/gallery/bokeh/images/mkd_glr_plot_bokeh_4_data_gaps_001.html" width="100%" height="760" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/bokeh/plot_bokeh_4_data_gaps.py"
    ```

## hvPlot: skip the missing data

hvPlot draws gaps in the data as long lines, and has no option to skip them. Top: the data of the previous example in hvPlot. Below: plot a column of business time from `BusdayMap(data=dates, spacing="equal")` as x, so every data point gets the same width. For fixed ticks, pass `xticks=bbokeh.xticks(busday_map, start, end)` (the `(position, label)` pairs of the HoloViews `xticks` option) and the offset text as `xlabel`. For ticks that follow zoom, set `zoom_ticker` on the Bokeh axis in a hook. `hover_cols=["date"]` shows the real date; the hover also shows the position x.

<iframe src="../../generated/gallery/bokeh/images/mkd_glr_plot_bokeh_5_hvplot_001.html" width="100%" height="760" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/bokeh/plot_bokeh_5_hvplot.py"
    ```

## Date labels on an axis without gaps

The usual way to drop the gaps in Bokeh is to plot against the row number and write the dates into the labels. Bokeh then puts ticks at round row numbers, so the labels land on arbitrary times (Wed 13:45), and zoomed in, ticks between two rows show bare numbers. Top: that workaround. Bottom: busdayaxis on the same data, with ticks at day starts and round business hours that follow zoom.

<iframe src="../../generated/gallery/bokeh/images/mkd_glr_plot_bokeh_6_tick_labels_001.html" width="100%" height="510" style="border: none"></iframe>

??? example "Code"

    ```python
    --8<-- "examples/bokeh/plot_bokeh_6_tick_labels.py"
    ```

## Limits

- `zoom_ticker` covers `start` to `end` only: outside, the axis has no ticks.
- A frequency with more than `limit` ticks over the range is left out. Zoomed in further, the ticks stay at the finest frequency kept.
- The labels are those of the whole range. Where a tick opens the view, its label can differ from `BusdayMap.ticks` for the view alone. The axis label stays the offset text of the whole range.
- Years, months and days are counted in ticks, so near a threshold the chosen frequency can differ from `BusdayMap.ticks`. With one or two ticks in view, the formatter can choose the labels of another frequency.
- `fixed_ticker` and `xticks` give fixed ticks: they do not change when you zoom.
