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

Each example compares plotnine's `scale_x_datetime` (top, off-time shaded) with `scale_x_busday` (below). The data move only in business time, so the off-time is a flat plateau on the calendar axis. The examples are in the gallery, with their code.

## Remove weekends

Hourly prices that do not move on Saturday and Sunday. `scale_x_busday(BusdayMap())` leaves the weekends out.

![Remove weekends](../generated/gallery/plotnine/images/mkd_glr_plot_1_remove_weekend_001.png)

Code: [Remove weekends](../generated/gallery/plotnine/plot_1_remove_weekend.md).

## Business hours

15-minute prices that move only from 09:00 to 17:00. The nights and the weekend take most of the calendar axis; `scale_x_busday` leaves them out, and its ticks count business days.

![Business hours](../generated/gallery/plotnine/images/mkd_glr_plot_2_business_hours_001.png)

Code: [Business hours](../generated/gallery/plotnine/plot_2_business_hours.md).

## Lunch break and holiday

Trading 09:00-12:00 and 13:30-17:00, with Monday 20 January a holiday. Every pause is a plateau on the calendar axis; `scale_x_busday` leaves them all out, and its ticks skip the holiday.

![Lunch break and holiday](../generated/gallery/plotnine/images/mkd_glr_plot_3_lunch_and_holiday_001.png)

Code: [Lunch break and holiday](../generated/gallery/plotnine/plot_3_lunch_and_holiday.md).

## Gaps in the data

No data at night, at the weekend and on Thursday 9 January (a trading halt). plotnine draws straight lines across the missing time. Data mode (`BusdayMap(data=df["time"])`) cuts each gap down to one step; with `spacing="equal"` every data point gets the same width.

![Gaps in the data](../generated/gallery/plotnine/images/mkd_glr_plot_4_data_gaps_001.png)

Code: [Gaps in the data](../generated/gallery/plotnine/plot_4_data_gaps.md).

## Facets and zoom

With `facet_wrap(..., scales="free_x")` each panel gets the ticks of its own range. A zoom with `coord_cartesian(xlim=...)` gets hour ticks.

![Facets and zoom](../generated/gallery/plotnine/images/mkd_glr_plot_5_facets_and_zoom_001.png)

Code: [Facets and zoom](../generated/gallery/plotnine/plot_5_facets_and_zoom.md).

## Limits

- The concise labels leave out what all ticks share (for example "2025-Jan"). A transform cannot show this offset text; put it in the axis name.
- `scale_x_datetime(trans=busday_trans(...))` gives the same ticks, but plotnine warns that the transform of a specialised scale changed. Use `scale_x_busday`.
- At the exact right edge of the view, plotnine keeps a tick that Matplotlib leaves out.
- A timedelta (for example in `expand`) counts as business time: one hour is one business hour.
- Only the x axis: there is no `scale_y_busday`.
