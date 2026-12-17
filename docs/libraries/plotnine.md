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

Each example shows a problem people have with time-series plots, on plotnine's `scale_x_datetime` (top, off-time shaded), and the fix with `scale_x_busday` (below), on the same data. The examples are in the gallery, with their code.

## Weekends show as flat plateaus

Hourly prices that do not move at the weekend. On the calendar axis each weekend is a flat plateau. `scale_x_busday(BusdayMap())` leaves the weekends out.

![Weekends show as flat plateaus](../generated/gallery/plotnine/images/mkd_glr_plot_1_remove_weekend_001.png)

Code: [plot_1_remove_weekend](../generated/gallery/plotnine/plot_1_remove_weekend.md).

## Nights take most of the width

15-minute prices that move only from 09:30 to 16:00. The nights and the weekend take most of the calendar axis. `BusdayMap(bushours=(9.5, 16))` leaves them out; a session that opens at a half hour works as well.

![Nights take most of the width](../generated/gallery/plotnine/images/mkd_glr_plot_2_business_hours_001.png)

Code: [plot_2_business_hours](../generated/gallery/plotnine/plot_2_business_hours.md).

## Holidays still show next to the weekends

Hourly prices around Christmas and New Year 2024/25, on NYSE trading days. Without the weekends, the holidays (25 December, 1 January, 9 January) are still plateaus. `holidays_from_exchange` reads them from the exchange calendar, and `BusdayMap(holidays=...)` leaves them out.

![Holidays still show next to the weekends](../generated/gallery/plotnine/images/mkd_glr_plot_3_holidays_001.png)

Code: [plot_3_holidays](../generated/gallery/plotnine/plot_3_holidays.md).

## Gaps in the data drawn as long lines

No data at night, at the weekend and on Thursday 9 January (a trading halt). plotnine draws straight lines across the missing time. Data mode (`BusdayMap(data=df["time"])`) cuts each gap down to one step; with `spacing="equal"` every data point gets the same width, and the axis keeps its date labels.

![Gaps in the data drawn as long lines](../generated/gallery/plotnine/images/mkd_glr_plot_4_data_gaps_001.png)

Code: [plot_4_data_gaps](../generated/gallery/plotnine/plot_4_data_gaps.md).

## Limits

- The concise labels leave out what all ticks share (for example "2025-Jan"). A transform cannot show this offset text; put it in the axis name.
- `scale_x_datetime(trans=busday_trans(...))` gives the same ticks, but plotnine warns that the transform of a specialised scale changed. Use `scale_x_busday`.
- At the exact right edge of the view, plotnine keeps a tick that Matplotlib leaves out.
- A timedelta (for example in `expand`) counts as business time: one hour is one business hour.
- Only the x axis: there is no `scale_y_busday`.
