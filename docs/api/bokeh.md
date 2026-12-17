# Bokeh and hvPlot

`busdayaxis.bokeh` labels a Bokeh axis of business time. Bokeh has no date axis with gaps, so plot `busday_map.to_busday(dates)` on Bokeh's linear axis and label it with the busdayaxis ticks. The same works in hvPlot and HoloViews, which draw with Bokeh. Install Bokeh (and hvPlot) yourself.

Two routes, both for `p.xaxis.update(**...)`:

- **Ticks that follow pan and zoom.** `zoom_ticker(busday_map, start, end)` returns a `CustomJSTicker` and a `CustomJSTickFormatter`. Python computes the ticks and labels of every tick frequency over the range; in the browser, the ticker picks the frequency for the visible range, as `BusdayMap.ticks` does.
- **Fixed ticks.** `fixed_ticker(busday_map, start, end)` returns plain values: the tick positions (Bokeh makes a `FixedTicker`), their labels (`major_label_overrides`) and the offset text as the axis label. It does not import Bokeh.

For the real date in the hover, add a column of dates to the data source and show it with a datetime formatter.

## Examples

The [Bokeh and hvPlot examples](../generated/gallery/index.md#bokeh-and-hvplot) in the gallery compare the library's own axis (off-time shaded) with busdayaxis, on the same data.

## Alternatives

Bokeh has no axis that leaves time out. Its documentation plots against the row number and writes the dates as fixed labels (`major_label_overrides`), so the labels do not change when you zoom. hvPlot has an open request for this ([hvplot issue 1458](https://github.com/holoviz/hvplot/issues/1458)). We found no other package for this (December 2026).

## Limits

- `zoom_ticker` covers `start` to `end` only: outside, the axis has no ticks.
- A frequency with more than `limit` ticks over the range is left out. Zoomed in further, the ticks stay at the finest frequency kept.
- The labels are those of the whole range. Where a tick opens the view, its label can differ from `BusdayMap.ticks` for the view alone. The axis label stays the offset text of the whole range.
- Years, months and days are counted in ticks, so near a threshold the chosen frequency can differ from `BusdayMap.ticks`. With one or two ticks in view, the formatter can choose the labels of another frequency.
- `fixed_ticker` and `xticks` give fixed ticks: they do not change when you zoom.

## API

::: busdayaxis.bokeh
    options:
      show_source: false
      members:
        - fixed_ticker
        - zoom_ticker
        - xticks
