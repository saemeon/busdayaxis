# plotnine

`busdayaxis.plotnine` gives plotnine a continuous x scale in business time. Install plotnine yourself.

One route: a mizani transform.

- **`scale_x_busday(busday_map)`** is the ready scale. It is `scale_x_continuous(trans=busday_trans(busday_map))`; other keyword arguments (`name`, `limits`, `expand`) go to `scale_x_continuous`.
- **`busday_trans(busday_map)`** is the transform under it: datetimes go to `BusdayMap.to_busday` and back with `from_busday`. Breaks and labels come from one `BusdayMap.ticks` call over the view, so they are the ticks and concise labels that busdayaxis gives Matplotlib. `trans="busday"` also works, with `BusdayMap()` (weekends left out).

```python
import busdayaxis
from busdayaxis.plotnine import scale_x_busday
from plotnine import aes, geom_line, ggplot

busday_map = busdayaxis.BusdayMap(bushours=(9, 17), holidays=["2025-01-08"])
ggplot(df, aes("time", "price")) + geom_line() + scale_x_busday(busday_map)
```

Zoom (`coord_cartesian(xlim=...)`, with datetimes) and facets with free scales get the ticks of their own range.

## Examples

The [plotnine examples](../generated/gallery/index.md#plotnine) in the gallery compare the library's own axis (off-time shaded) with busdayaxis, on the same data.

## Alternatives

plotnine has no date scale that leaves time out. In R, the package bdscale does this for ggplot2. We found no other Python package for this (December 2026).

## Limits

- The concise labels leave out what all ticks share (for example "2025-Jan"). A transform cannot show this offset text; put it in the axis name.
- `scale_x_datetime(trans=busday_trans(...))` gives the same ticks, but plotnine warns that the transform of a specialised scale changed. Use `scale_x_busday`.
- At the exact right edge of the view, plotnine keeps a tick that Matplotlib leaves out.
- `xlim()` and `lims()` add a new x scale, which replaces the busday scale; plotnine only warns. Pass `limits=` to `scale_x_busday`, or zoom with `coord_cartesian(xlim=...)`.
- The tick frequency and the label format are `freq=` and `fmt=`, not `date_breaks=` and `date_labels=`.
- A timedelta (for example in `expand`) counts as business time: one hour is one business hour.
- Only the x axis: there is no `scale_y_busday`.

## API

::: busdayaxis.plotnine
    options:
      show_source: false
      members:
        - scale_x_busday
        - busday_trans
