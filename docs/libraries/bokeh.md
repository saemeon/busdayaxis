# Bokeh and hvPlot

`busdayaxis.bokeh` labels a Bokeh axis of business time. Bokeh has no date axis with gaps (bokeh issue 11593), so plot `busday_map.to_busday(dates)` on Bokeh's linear axis and label it with the busdayaxis ticks. The same works in hvPlot and HoloViews, which draw with Bokeh. Install Bokeh (and hvPlot) yourself.

Two routes, both for `p.xaxis.update(**...)`:

- **Fixed ticks.** `fixed_ticker(busday_map, start, end)` returns plain values: the tick positions (Bokeh makes a `FixedTicker`), their labels (`major_label_overrides`) and the offset text as the axis label. It does not import Bokeh.
- **Ticks that follow pan and zoom.** `zoom_ticker(busday_map, start, end)` returns a `CustomJSTicker` and a `CustomJSTickFormatter`. Python computes the ticks and labels of every tick frequency over the range; in the browser, the ticker picks the frequency for the visible range, as `BusdayMap.ticks` does.

For the real date in the hover, add a column of dates to the data source and show it with a datetime formatter.

```python
from bokeh.plotting import figure
import busdayaxis
from busdayaxis import bokeh as bbokeh

busday_map = busdayaxis.BusdayMap(bushours=(9, 17))
p = figure()
p.line(busday_map.to_busday(dates), values)  # business time on a linear axis
p.xaxis.update(**bbokeh.zoom_ticker(busday_map, dates[0], dates[-1]))
```

## hvPlot and HoloViews

Plot a column of business time as x. For fixed ticks, pass `xticks=bbokeh.xticks(busday_map, start, end)`, the `(position, label)` pairs of the HoloViews `xticks` option, and the offset text `busday_map.ticks(start, end).offset` as `xlabel`. For ticks that follow zoom, set `zoom_ticker` on the Bokeh axis in a hook:

```python
def busday_axis(plot, element):
    plot.state.xaxis.update(**bbokeh.zoom_ticker(busday_map, start, end))


frame.hvplot.line(x="x", y="price", hover_cols=["date"]).opts(hooks=[busday_axis])
```

`hover_cols=["date"]` shows the real date; the hover also shows the position x.

## Example

<iframe src="../../assets/libraries/bokeh.html" width="100%" height="1300" style="border: none"></iframe>

```python
--8 < --"examples_bokeh/bokeh_busday.py"
```

## Limits

- `zoom_ticker` covers `start` to `end` only: outside, the axis has no ticks.
- A frequency with more than `limit` ticks over the range is left out. Zoomed in further, the ticks stay at the finest frequency kept.
- The labels are those of the whole range. Where a tick opens the view, its label can differ from `BusdayMap.ticks` for the view alone. The axis label stays the offset text of the whole range.
- Years, months and days are counted in ticks, so near a threshold the chosen frequency can differ from `BusdayMap.ticks`. With one or two ticks in view, the formatter can choose the labels of another frequency.
- `fixed_ticker` and `xticks` give fixed ticks: they do not change when you zoom.
