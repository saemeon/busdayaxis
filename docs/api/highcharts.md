# Highcharts

`busdayaxis.highcharts` turns a `BusdayMap` into Highcharts `xAxis.breaks`. It returns plain dicts and imports nothing from Highcharts. The dicts work wherever a Highcharts options dict goes: the JavaScript library itself, the Python wrappers highcharts-core and highcharts-stock (`HighchartsOptions.from_dict`), NiceGUI's `ui.highchart`, or a page you write yourself.

Highcharts has two routes of its own:

- **Highcharts Stock's ordinal axis** (the default of `Highcharts.stockChart`) gives every data point the same width. Nights, weekends and holidays without data disappear, but time between points is no longer to scale: data that is denser in the morning than in the afternoon stretches the morning.
- **`xAxis.breaks` with `repeat`** cuts out a regular pattern, for example the night every day and the weekend every week. It cannot express holidays, a calendar of trading days, or gaps in the data.

`breaks(busday_map, start, end)` gives both parts. The weekly schedule (off-days, off-hours, lunch breaks, a 09:30 open) comes as breaks with `repeat`: daily if every day is the same, else weekly. Holidays and data gaps come as one break each, between `start` and `end`. Every break has `breakSize: 0`. No two breaks overlap. Time stays to scale.

`tick_positions(busday_map, start, end)` gives `tickPositions` and labels from `BusdayMap.ticks`. Highcharts drops a tick that falls in a break, so its day ticks at 00:00 disappear on an intraday axis; `tick_positions` puts them at the session open.

```python
import busdayaxis
from busdayaxis import highcharts as bhighcharts

busday_map = busdayaxis.BusdayMap(
    bushours=[(9, 12), (13.5, 17)], holidays=["2025-01-20"]
)
start, end = dates[0], dates[-1]
options = {
    "xAxis": {
        "type": "datetime",
        "breaks": bhighcharts.breaks(busday_map, start, end),
        **bhighcharts.tick_positions(busday_map, start, end),
    },
    "series": [{"type": "line", "data": list(zip(bhighcharts.to_ms(dates), y))}],
}
# highcharts-stock: Chart.from_options(HighchartsStockOptions.from_dict(options))
```

Highcharts JS is commercial software. It is free for non-commercial use (personal projects, schools, non-profits); other use needs a licence from Highsoft. busdayaxis does not include or install Highcharts: the adapter writes option dicts only, and the examples load Highcharts from a CDN in your browser.

## Examples

Each example compares Highcharts' own datetime axis (off-time shaded) with busdayaxis, on the same data. The [gallery](../generated/gallery/index.md) shows them, with their code.

- [Remove the weekend](../generated/gallery/highcharts/plot_highcharts_1_remove_weekend.md): Hourly prices on weekdays, around the clock. On Highcharts' datetime axis each weekend is a plateau (shaded). `breaks(BusdayMap())` gives one break that repeats every week; `tick_positions` keeps the ticks on business days.
- [Lunch break and holiday](../generated/gallery/highcharts/plot_highcharts_2_lunch_holiday.md): Trading 09:00-12:00 and 13:30-17:00, with Monday 20 January a holiday. The usual recipe of repeating breaks cuts out lunches, nights and the weekend, but leaves the holiday as a plateau. busdayaxis adds a break for the holiday, and `tick_positions` labels the days.
- [Ordinal axis and uneven data](../generated/gallery/highcharts/plot_highcharts_3_ordinal.md): Prices every 5 minutes in the morning and every 30 minutes in the afternoon. Highcharts Stock's ordinal axis gives the morning six times the width of the afternoon. busdayaxis keeps time to scale.
- [Gaps in the data](../generated/gallery/highcharts/plot_highcharts_4_data_gaps.md): No data on Thursday 9 January (a trading halt). Data mode (`BusdayMap(data=dates)`) cuts out the nights, the weekend and the halt, as far as the data shows them; each gap keeps one step.

## Limits

- `spacing="equal"` is not possible: breaks keep time to scale. For equal spacing, use Highcharts Stock's ordinal axis.
- Holidays and data gaps need a range (`start`, `end`); in data mode it defaults to the data. A long range with many holidays or gaps gives many breaks.
- Highcharts hides data points that fall inside a break.
- Timestamps are wall-clock time read as UTC, Highcharts' default `time.timezone`. Do not set another time zone.
- `tick_positions` gives fixed ticks: they do not change when you zoom. Without it, Highcharts' own ticks follow zoom, but on an intraday axis they lose the ticks at 00:00 (inside a break), and at a weekend they can put two labels at one place (one at each end of the break).
- The labels of `tick_positions` use the `{#eq}` helper of Highcharts format strings, which older Highcharts versions lack (checked with Highcharts 13.1). Breaks need the broken-axis module, which Highcharts Stock includes; with plain Highcharts, load `modules/broken-axis.js`.

## API

::: busdayaxis.highcharts
    options:
      show_source: false
      members:
        - breaks
        - tick_positions
        - to_ms
