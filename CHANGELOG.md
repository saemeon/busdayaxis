# Changelog

## [Unreleased]

## [0.4.1] — 2026-12-28

### Fixed

- Data mode with daily data stamped 00:00: the day before a data gap now gets
  its daily tick.

## [0.4.0] — 2026-12-18

### Added

- Docs page, tests and gallery examples ("Other libraries on Matplotlib") for
  libraries that draw on Matplotlib axes: seaborn, pandas `.plot`, mplfinance
  and Prophet (also
  `prophet.plot.plot_plotly` with `busdayaxis.plotly.rangebreaks`). pandas
  needs `x_compat=True` for a regular index (with or without `freq`); mplfinance
  needs `show_nontrading=True`. No code change was needed.
- Data mode: `ax.set_xscale("busday", data="auto")` leaves out the time
  without data, taken from the plotted artists (or from `data=dates`).
  `spacing="equal"` gives every entry the same width, as on a discontinuous
  time axis; `maxgap` sets the smallest step that counts as a gap. Works
  together with `bushours`, `weekmask`, `holidays` and `busdaycal`. A day
  tick stands on the first data point of its day, so daily closes at 17:30
  get one tick on each close. With `spacing="equal"`, an hour tick closer
  than half a tick step to a day tick is dropped, as with `spacing="time"`.
  Ticks every n days count only days with data, so a holiday does not put
  two ticks next to each other. A tick closer to its neighbour than half
  the median tick distance (a day that a gap cuts short) is dropped.
- `BusdayMap`: the business-time map without a plotting library.
  `BusdayMap(...).to_busday(dates)` gives axis positions for any library;
  `from_busday`, `ticks` and `gaps` give the rest. `BusdayScale` uses
  it, and `BusdayScale.busday_map` returns it.
- `BusdayMap.ticks(start, end, freq=None, fmt=None)`: tick dates, axis
  positions and labels for any plotting library. It works as Matplotlib's
  `AutoDateLocator` and `ConciseDateFormatter` do, but counts business days
  and business hours, so ticks are evenly spaced. `BusdayAutoLocator` and
  `BusdayConciseFormatter` use it on a Matplotlib busday axis; they are the
  scale's default ticks and labels (see Changed).
- `busdayaxis.plotly`: the same axis in plotly. `rangebreaks(map, start, end)`
  cuts the collapsed time out of plotly's date axis; `tickvals(map, start,
  end)` labels it with busdayaxis's ticks, also for a numeric axis of
  `map.to_busday(dates)` (equal spacing, `scattergl`). plotly is not a
  dependency.
- `busdayaxis.plotly.zoom_ticks(map, start, end)`: a script for plotly's
  `post_script` that labels the axis again after each zoom and pan, with the
  ticks and labels of `BusdayMap.ticks`.
- `busdayaxis.plotnine`: the same axis in plotnine.
  `scale_x_busday(map)` is a continuous x scale in business time, with the
  ticks and concise labels of `BusdayMap.ticks`; `busday_trans(map)` is the
  mizani transform under it, for `scale_x_continuous(trans=...)`. Zoom
  (`coord_cartesian(xlim=...)`) and facets with free scales get their own
  ticks. plotnine is not a dependency.
- `busdayaxis.altair`: the same axis in Altair / Vega-Lite, which has no time
  axis that leaves out time. Plot `map.to_busday(dates)` on a quantitative
  axis; `x(map, start, end, field=...)` gives the `alt.X` with busdayaxis's ticks
  and labels (`axis` and `scale` give the same as plain dicts). Pan and zoom
  work; the ticks stay fixed on zoom. Altair is not a dependency.
- `busdayaxis.bokeh`: the same axis in Bokeh, hvPlot and HoloViews. Plot
  `map.to_busday(dates)` on a linear axis; `fixed_ticker(map, start, end)`
  labels it with busdayaxis's ticks, `zoom_ticker(map, start, end)` with
  ticks that follow pan and zoom, and `xticks(map, start, end)` gives the
  `xticks` option of HoloViews and hvPlot. Bokeh is not a dependency.
- `busdayaxis.dygraphs`: the same axis in dygraphs (the Python wrapper).
  `axis(map, dates)` gives keyword arguments for `Dygraph.axis("x", ...)`,
  for x values from `map.to_busday(dates)`: a JavaScript ticker with
  busdayaxis's ticks, which follow zoom, a legend with the real dates, and
  the offset text as the axis label. dygraphs is not a dependency.
- `busdayaxis.bqplot`: the same axis in bqplot. Plot `map.to_busday(dates)`
  on a `LinearScale`; `axis(map, start, end)` gives `tick_values`,
  `tick_labels` and the offset text as `label` for `bqplot.Axis`, and
  `link_zoom(axis, map, start, end)` recomputes them on pan and zoom (in a
  live kernel only). bqplot is not a dependency.
- `busdayaxis.pyqtgraph`: the same axis in pyqtgraph. `BusdayAxisItem(map)`
  is a `pyqtgraph.AxisItem` for x values from `map.to_busday(dates)`: its
  ticks come from busdayaxis for the visible range, so they follow pan and
  zoom, and `datetime_at(x)` turns a mouse position back into a datetime.
  pyqtgraph is not a dependency.
- `busdayaxis.echarts`: the same axis in ECharts 6 (pyecharts 2.1 or any
  host of an ECharts option). `breaks(map, start, end)` gives axis breaks
  with `gap: 0` that cut the collapsed time out of a time axis; `axis(map,
  start, end)` gives the whole `xAxis`, with the break marks hidden and
  busdayaxis's ticks and labels. ECharts is not a dependency.
- `busdayaxis.highcharts`: the same axis in Highcharts. `breaks(map, start,
  end)` gives `xAxis.breaks` for a datetime axis: the weekly schedule as
  repeating breaks, holidays and data gaps as one break each, never
  overlapping. `tick_positions(map, start, end)` gives busdayaxis's ticks and
  labels; `to_ms(dates)` gives Highcharts timestamps. Highcharts is not a
  dependency.
- `busdayaxis.seaborn.Busday`: a busday scale for `seaborn.objects`,
  `so.Plot(...).scale(x=Busday(bushours=(9, 17)))`. It takes the arguments of
  `BusdayScale`, as keywords; `data="auto"` takes the data gaps from the
  values drawn in each facet. Classic seaborn functions need no module: set
  the scale on their axes (`ax.set_xscale("busday")`).
- The library modules and `BusdayMap.ticks` take the range the same way:
  `start` and `end`; or the plotted dates as `start`, with no `end`; or
  nothing, for a map in data mode (`dygraphs.axis` takes the plotted dates).
  Where they make fixed ticks, they take `freq`, `fmt`, `minticks` and
  `maxticks`, as `BusdayMap.ticks` does; the ticks that follow zoom choose
  their frequency in the browser (see the API overview). Where they set an
  axis title, `title=` comes before the offset text.
- `BusdayMap` properties `weekmask`, `holidays`, `bushours`, `spacing` and
  `data` (read-only), and a `repr` that shows the settings. `weekmask` and
  `holidays` have the form of `numpy.busdaycalendar`.

### Changed

- `mark_gaps` marks follow the view: after a zoom, a pan or new limits they
  are drawn again for the new view. Before, they stayed where the first view
  put them. A second call now replaces the marks of the first, instead of
  adding a second set. The returned list is updated in place.
- The documentation is built with Sphinx, Sphinx-Gallery and the pydata theme
  instead of mkdocs. Page URLs stay the same; a version menu replaces mike's.
  Docstrings are reST (numpydoc), so `help()` shows `.. code-block::` where it
  showed Markdown fences.
- **Breaking:** Matplotlib is an optional dependency: `pip install
  "busdayaxis[matplotlib]"` for the scale. A new `pip install busdayaxis`
  without Matplotlib has no scale; an environment that has Matplotlib works
  as before. `BusdayMap`, `holidays_from_exchange` and the adapters for
  other libraries need numpy only. Without Matplotlib, the Matplotlib names
  raise an ImportError that says how to install it. With Matplotlib, the
  scale registers itself on import, as before.
- The busday scale's default ticks and labels are `BusdayAutoLocator` and
  `BusdayConciseFormatter`, so ticks are evenly spaced in business time.
  Locators and formatters that you set yourself are kept. To get the old
  ticks, set `busdayaxis.AutoDateLocator()` and Matplotlib's
  `AutoDateFormatter`.

### Fixed

- `bushours` with no business hours in the whole week (`[]`, `(9, 9)`)
  raised an `IndexError` only when the axis was drawn; it now raises a
  `ValueError` at once. A single closed day (`{"Mon": []}`) still works.
- `bushours` now takes `"24:00"` as the end of a day, numpy numbers as hours
  and weekdays, and raises if a weekday is given twice (`{"Mon": ..., 0:
  ...}`); before, the last one was kept without a message.
- `mark_gaps` raised when given a short Matplotlib name such as `lw=` or
  `c=`.
- `mark_gaps` drew a mark where two `bushours` intervals touch
  (`[(9, 12), (12, 17)]` at 12:00), though no time is cut there.
- `mark_gaps(style="broken")` widened the x view: its slash marks made
  Matplotlib autoscale again. The view is now the same as without marks.
- The wrapped locators (`HourLocator`, `MinuteLocator`, ...) never put a
  tick at a session close, also at the right edge of the view, where no
  open follows: `HourLocator(byhour=[9, 13, 17])` on a view that ends at
  17:00 had no tick at the end. The close at the right edge now gets its
  tick. Between two days nothing changes: the close shares its place with
  the next open, which keeps its tick. `busdayaxis.AutoDateLocator` and the
  default ticks are unchanged.
- `BusdayLocator.set_tzinfo(tz)` (and the wrappers such as `HourLocator`)
  passed the time zone on to the base locator, although `tz=` has no
  effect: ticks moved off the business hours (`HourLocator(byhour=[10, 12,
  14])` with New York time gave one tick, at 15:00). It now keeps the
  locator in wall-clock time and warns that a time zone has no effect.
- `holidays_from_exchange` scanned Monday to Friday for every exchange. For
  an exchange that trades Sunday to Thursday (`XSAU`, `TASE`), it returned
  every Friday as a holiday and missed holidays on a Sunday. It now scans
  the calendar's own trading week (`calendar.weekmask`). Pass that week to
  the scale too: `set_xscale("busday", weekmask=cal.weekmask,
  holidays=holidays)`. Calendars with a Monday-to-Friday week give the same
  holidays as before.
- `MidBusdayLocator` put its tick halfway between the first open and the
  last close by the clock. With a lunch break, the tick was then off the
  centre of the day on the axis (09:00 to 12:00 and 13:00 to 17:00: at 13:00,
  0.43 of the day's width). It now puts the tick after half of the day's
  business hours (here 13:30), in the centre. Hours without a lunch break
  give the same ticks as before. In data mode, a day without data gets no
  tick.
- The busday scale now warns when pandas plotted the axis as periods (a
  regular index, with or without `freq`, plotted without `x_compat=True`).
  The axis then showed wrong dates, for example 2009, with no message.
- The busday scale now warns when the plotted dates are time-zone-aware.
  Matplotlib stores them in UTC, so the business hours apply to UTC, not to
  the local time.
- `busdayaxis.AutoDateLocator` (the default tick locator before 0.4.0) left
  whole months without a tick when its ticks a week or more apart (days 1, 8,
  15, 22, or month starts) fell on weekends or holidays. Such a tick now moves to the next
  business day. Ticks closer together, and ticks on business days, are
  unchanged.
- For some opening times (for example 09:05 or 09:50), a tick at the
  session open was dropped and a tick at the close was kept. The business
  hours are now compared in whole microseconds.
- Holidays given as time-zone-aware timestamps moved to the day before
  (Zurich 1 January became 31 December). A holiday now keeps its date in its
  own time zone.
- A session close and the next open got positions one float step apart.
  They now share exactly one position. Functions that aggregate equal x
  values, such as `sns.lineplot` with the scale set first, now join a point
  at the close and one at the next open.
- A weekday that `weekmask` makes a business day but that has no hours in a
  dict `bushours` (`bushours={"Mon": (9, 17)}, weekmask="1111111"` leaves
  Saturday and Sunday without hours) is now closed. Before, it got day ticks
  that shared one position with the next business day's tick. If no business
  day has hours, a `ValueError` is raised.
- `bushours` takes any mapping (for example a `MappingProxyType`), as its
  type hint says; before, only a `dict` was read as weekdays and any other
  mapping raised a misleading `ValueError`.
- `BusdayMap.ticks` (and the modules that pass `minticks` and `maxticks`
  on): a `minticks` above `maxticks` now becomes `maxticks`. Before,
  `ticks(maxticks=3)` kept the default `minticks` of 5 and could give more
  than 3 ticks (7 ticks every 12 hours over 3 business days).
- `busdayaxis.plotly.rangebreaks` with a close at 24:00 and all seven days
  business days (`bushours=(9, 24), weekmask="1111111"`) gave an hour break
  from 24:00 plus 1 ms, which plotly.js ignores: nothing was cut out. The
  break now starts 1 ms after midnight.
- The ticks that follow zoom (`plotly.zoom_ticks`, `bokeh.zoom_ticker`,
  `dygraphs.axis`) leave out a tick frequency by one rule: its estimated
  ticks over the range exceed the module's limit. Before, each module had
  its own rule. `dygraphs.axis` with numbers as `dates` names `dates` in its
  error.

## [0.3.1] — 2026-10-20

### Fixed

- Passing `keep_midnight_ticks` positionally works again, as in 0.2.1, e.g.
  `BusdayLocator(mdates.DayLocator(), True)` or `HourLocator(True)`. It now
  emits a `DeprecationWarning`; use `keep_midnight_ticks=True` instead.
  Non-bool positional arguments are still forwarded to Matplotlib, so
  `HourLocator([9, 12])` keeps working.

## [0.3.0] — 2026-10-16

### Fixed

- Matplotlib 3.11 compatibility: importing `busdayaxis` no longer emits a
  `PendingDeprecationWarning` about the scale's `axis` parameter. Matplotlib
  plans to remove that parameter in 3.15, so this release keeps the package
  working with upcoming Matplotlib versions.
- NumPy 2.5 compatibility: no more `DeprecationWarning` about the "generic"
  datetime unit.
- Plots are no longer shifted or clipped when `rcParams["timezone"]` is set to
  something other than UTC. Datetimes are always treated as naive wall-clock
  time by the scale, the locators, `MidBusdayLocator` and `mark_gaps`, and the
  default tick labels match the plotted values.
- Calling `ax.set_xscale("busday")` *before* plotting dates no longer brings
  back tick marks on weekends and holidays.
- `NaN`/`NaT` x values no longer crash the plot; they leave a gap in the line,
  as on any other Matplotlib scale. Dates outside 1678–2262 are treated the
  same way instead of being placed at wrong positions.
- `holidays=` now accepts a `pandas.DatetimeIndex`, a `pandas.Series`, lists of
  `pandas.Timestamp` and `datetime64` arrays of any unit.
- Sub-second timestamps are no longer rounded to whole seconds, so
  millisecond data and `MicrosecondLocator` work. Converting axis positions
  back to dates (e.g. the cursor readout) is now exact instead of up to one
  second early.
- `HourLocator([9, 12])`, `WeekdayLocator(MO)` and the other locator wrappers
  now accept the same positional arguments as their `matplotlib.dates`
  counterparts. Previously the first argument was silently taken as
  `keep_midnight_ticks`.

### Performance

- Plotting large series is much faster: transforming 1 million points now
  takes about 15 ms instead of about 4 s.

### Changed

- `keep_midnight_ticks` is now keyword-only on all locators, e.g.
  `BusdayLocator(mdates.DayLocator(), keep_midnight_ticks=True)`.
- Locators with an `interval` (e.g. `HourLocator(interval=4)`) may place their
  ticks at different hours than before (e.g. 11:00/15:00 instead of
  10:00/14:00). Matplotlib counts such intervals from the left edge of the
  axis, which was previously computed one second too early. Pass explicit
  values such as `HourLocator(byhour=[10, 14])` for fixed tick positions.
- `BusdayScale` no longer needs the axis as its first argument. Write
  `ax.set_xscale(BusdayScale(bushours=(9, 17)))` instead of
  `BusdayScale(ax.xaxis, bushours=(9, 17))`. The old form still works, so no
  code changes are required.

### Documentation

- New gallery example comparing all business-day-aware tick locators.
- `AutoDateLocator` is now listed in the API reference.
- Class-based examples updated to the new `BusdayScale(...)` form.
- Python 3.14 is now tested.

## [0.2.1] — 2026-03-20

- Switch to MIT license.
- Raise minimum Python to 3.10.
- Add `_version.py` via `setuptools-scm`.
- Add `holidays_from_exchange()` utility.
- Add `mark_gaps()` utility (vline, broken, both).
- Add multi-interval `bushours` (e.g. lunch breaks).

## [0.1.3] — 2026-03-15

- Accept `str` and `datetime.time` for `bushours`.
- Add PEP 561 `py.typed` marker.
- Add type-checking CI job (`ty`).
- Migrate to `uv` for dependency management.
- Improve docs and docstrings.

## [0.1.2] — 2026-03-14

- Fix figure asset paths in docs.
- Add "Under the Hood" transform visualisation.

## [0.1.1] — 2026-03-10

- Fix division by zero when all weekday weights are zero.

## [0.1.0] — 2026-03-10

- `BusdayScale` registered as `"busday"`.
- `bushours`, `weekmask`, `holidays`, `busdaycal` parameters.
- Per-day `bushours` dict for weekday-specific schedules.
- Locator wrappers: `AutoDateLocator`, `DayLocator`, `HourLocator`,
  `MinuteLocator`, `SecondLocator`, `MicrosecondLocator`, `WeekdayLocator`.
- `MidBusdayLocator` for centred day labels.
- MkDocs Material docs with gallery examples.

## [0.0.2] — 2026-03-05

- Initial test suite.

## [0.0.1] — 2026-03-03

- Initial release.
