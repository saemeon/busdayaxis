# Log

Append-only. Format: `## [YYYY-MM-DD] decision|done|finding|revisit | title`.

## [2026-10-16] finding | Review after v0.3.0
A multi-model review listed 9 bug groups (most reported with a repro, not yet re-checked), 4 design and cleanup points and 5 tooling points. They are the ROADMAP items "Bugs from the 2026-10 review", "Design cleanup" and "Tooling".

## [2026-10-20] finding | v0.3.0 broke the API without warning
v0.3.0 made `keep_midnight_ticks` keyword-only without a `DeprecationWarning`; v0.3.1 restored the positional form, deprecated. With `stage: beta`, an API change keeps the old form working with a warning that names the replacement, and removes it only in a later release.

## [2026-11-16] decision | Migrated to the toolkit conventions
Done with `/project-setup migrate` (toolkit spec §7, §8, §12). Labels: `hub: toolkit`, `kind: library`, `stage: beta`, `naming reference: matplotlib`. New: ROADMAP.md, `devdocs/log.md`, `devdocs/memory.md`, `devdocs/architecture.md`, `.claude/settings.json` with `autoMemoryEnabled: false`, `.python-version` 3.13 (`requires-python >=3.10` stays; owner decision 2026-11-15), `MANIFEST.in` (dev files out of the sdist).
CLAUDE.md stays local only (gitignored since a1e6fd0; owner: busdayaxis does not push CLAUDE.md); `devdocs/` and ROADMAP.md are committed. The local CLAUDE.md is rewritten from 101 to 26 lines; the old text is in `tmp/CLAUDE_2026-11-15.md` (main checkout, ignored). `.gitignore` un-ignores `.python-version` and ignores `tmp/`. Its code map went to `devdocs/architecture.md`, gotchas to `devdocs/memory.md`, "Open points" to ROADMAP.md.
Dropped: the deprecation policy (covered by `stage: beta` and `rules/python.md` Labels; the incident is logged above); "the maintainer commits" and the memory file `user-commits-themselves.md` (global "Commit only when I ask").
Not part of this migration: tooling to spec §9 (one toolkit item for all repos).

## [2026-11-16] done | Tooling baseline
Toolkit item "Tooling baseline".
- prek config from pytemplate (builtin hooks, ruff-pre-commit v0.17.5 with `ruff-check --fix` and `ruff-format`, ty).
- ruff: full library rules; `--fix` only (owner: the rest is fixed by later edits): 145 → 133 errors.
- ty: 0 diagnostics.
- Tests run in copies outside the repo, before (main) and after (branch): 247 passed → 247 passed.

## [2026-12-17] decision | Data mode of the busday scale
Owner's choice 2026-12-17 (asked from snbplt, whose Gallery Portal export uses a discontinuous time axis): design C with `data="auto"`. `BusdayScale(..., data=None | array-like | "auto", spacing="time" | "equal", maxgap=None)`, keyword-only.
- Explicit settings apply first, then the data gaps are cut in business time. In data mode the weekmask defaults to all seven days.
- Gap: a step > `maxgap`, default 1.5 × the typical step. Typical step = upper quartile of the steps (`method="lower"`), not the median: with 30-minute mornings and hourly afternoons, the median counts every hourly step as a gap.
- A gap keeps one typical step of width; half of it on each side stays to scale, the middle is cut out, so a bar centred on a data point keeps its shape (with the old even shrink, a Friday bar lost two thirds of its right half).
- `"auto"` is a snapshot when the scale is set (lines, collections, bars by centre; shared axes included; `mark_gaps` artists skipped). Refresh at draw time was not built (no clean Matplotlib hook).
- Day-level ticks inside a gap move to the next data point (one tick per position); finer ticks inside a gap are dropped. `mark_gaps` marks each data gap once, and drops session closes inside a data gap.
- Not covered: `MidBusdayLocator` ignores the data gaps. No row in `tests/test_invariants.py`: its reference is `np.busday_count` and knows no data gaps; `tests/test_data_mode.py` has hand-worked values instead.

## [2026-12-17] decision | Neutral core BusdayMap
Owner's choice 2026-12-17: option 2+3 (neutral core, then adapters for plotly and others), on branch `dev` (PR #5). `BusdayMap` in `_core.py` holds the schedule, the calendar and the data knots once; `to_busday`, `from_busday`, `filter_ticks`, `snap_to_data`, `gaps`. `_core.py` imports numpy only (AST test). `BusdayScale` keeps its API and builds a `BusdayMap`; `BusdayTransform` and `InvertedBusdayTransform` now take the map. The axis copies (`_bushours`, `_busday_kwargs`) stay for now.
Check: the 29 gallery figures render pixel-identical before and after the move (renders of `git archive HEAD` against the working tree).

## [2026-12-17] decision | Neutral ticks and labels follow matplotlib.dates
Owner 2026-12-17: labels as "auto + override" (`freq=`, `fmt=`); keep the existing Matplotlib locators and default formatter for now; the neutral approach should work as `mdates` does. Read `AutoDateLocator.get_locator`, `ConciseDateFormatter.format_ticks` (matplotlib 3.10.8).
Same as mdates: the frequency loop (first frequency with >= `minticks` units, then the first interval with `num <= interval * (maxticks - 1)`), the interval tables for years, months, hours, minutes and seconds, multiples since midnight, maxticks defaults, and ConciseDateFormatter's formats, zero formats, offset formats and level rule (tested against `ConciseDateFormatter` on calendar ticks).
Different, for business time:
- Days and hours count business days (`np.busday_count`) and business hours (span of `to_busday` x 24), not calendar time. This answers the roadmap bug "Auto tick spacing" for the new locator; the old `AutoDateLocator` wrapper is unchanged.
- DAILY steps through business days, anchored on Monday 1970-01-05, intervals [1, 2, 5, 10, 20] instead of month days [1, 2, 4, 7, 14]: even spacing on the axis.
- Year and month starts on an off-day move to the next business day (`busday_offset(roll="forward")`) instead of being dropped.
- Intraday ticks get a day-start tick (00:00, drawn at the session open; in data mode moved to the first data point of the day), which carries the day label, as midnight does on a plain axis.
- Labels: the first tick in a new month or day counts as its start (a business axis rarely has a tick on the 1st or at 00:00). The locator passes its level to the formatter, since rolled-forward year ticks would confuse the level detection.
- No MICROSECONDLY level.

## [2026-12-17] decision | plotly adapter: rangebreaks first, numeric axis too
Owner 2026-12-17: "rangebreaks first, since this is kind of the way meant by plotly itself ... but yes numeric also." `busdayaxis.plotly` returns plain dicts and imports no plotly.
- Patterns only when one kind of break covers the schedule (weekly off-days alone, or daily off-hours alone). Weekend and night patterns together overlap, and plotly.js before 4.3.1 then hides the plot (issue 7270, fixed by PR 8167 in 4.3.1; plotly 7.2.0 bundles plotly.js 4.1.1). Every other schedule gets explicit `bounds` of two dates per collapsed interval, merged so they never overlap; that needs a range (`start`, `end`; in data mode the data's).
- Rangebreaks are proportional: `spacing="equal"` is refused there, and goes the numeric route.
- On a date axis a day tick (00:00) lies in cut-out time, where plotly hides ticks; `tickvals` puts it at `from_busday(position)`, the session open.
- Facts from plotly's reference and set_convert.js: day of week counts from Sunday = 0, bounds `[a, b)`; hour bounds take floats and wrap midnight; bounds without pattern are dates.

## [2026-12-17] decision | plotnine adapter: a mizani transform and scale_x_busday
`busdayaxis.plotnine` on branch `claude/adapter-plotnine-f15cd1` (built on `dev`). Read plotnine 0.15.9 and mizani 0.14.6.
- What plotnine passes: `transform` gets data columns (pandas Series, maybe tz-aware), limits (tuples of Timestamps or datetimes, also from `coord_cartesian(xlim=...)`) and breaks (numpy datetime64). `inverse` gets floats. `breaks` gets the inverse of the expanded view (our datetime64). `format` gets the inverse of the transformed breaks: a day tick (00:00) comes back as the session open, so labels match ticks by axis position, not by date. `diff_type_to_num` gets timedeltas (`expand`).
- Names: `busday_trans`, lower case as mizani names transforms (`datetime_trans`); mizani registers it, so `trans="busday"` works (default `BusdayMap()`). `scale_x_busday`, as plotnine names scales and as the Matplotlib scale is called; it returns `scale_x_continuous(trans=...)`, so no extra class. R's bdscale calls it `scale_x_bd`.
- `scale_x_datetime(trans=busday_trans(...))` works, with the same ticks, but plotnine warns that the transform of a specialised scale changed. `scale_x_busday` uses `scale_x_continuous`, which does not warn.
- `breaks` overrides mizani's `trans.breaks`, which clips limits to `domain` by comparison. `domain` holds datetimes so that mizani puts minor breaks halfway in business time.
- A timedelta counts as business time: one hour is one business hour (axis unit: 24 business hours).
- Free-scale facets deep-copy the scale, and with it the transform and its last ticks.
- Gallery: plotnine figures are not in pyplot after `draw()`; the example calls `.show()`, which leaves them open for the mkdocs-gallery scraper.

## [2026-12-17] finding | plotnine adapter: what does not work
- The offset text of `BusdayMap.ticks` (for example "2025-Jan") has no place in a mizani transform; the example puts it in the axis name.
- At the exact right view edge plotnine keeps a tick that Matplotlib leaves out (zoom 2025-01-09 09:00 to 01-10 17:00: plotnine ends with "Jan-13", Matplotlib with "16:00"). Otherwise the ticks match `BusdayMapLocator`/`BusdayMapFormatter`.
- Only x: no `scale_y_busday`.
## [2026-12-17] decision | Bokeh adapter: linear axis of business time, fixed or zoom ticks
Task from the coordinating session: one branch per library, built on `dev`. Demand: bokeh issue 11593 (the maintainer: no gaps on Bokeh date axes; it belongs in a layer that sees the data), hvplot issue 1458 (`skip_missing_data`). `busdayaxis.bokeh`, on branch `claude/adapter-bokeh-447bf1`.
- Route: x = `BusdayMap.to_busday(dates)` on Bokeh's linear axis; hover shows a column of dates.
- Names follow Bokeh's own models: `fixed_ticker` (Bokeh makes a `FixedTicker` from the list of positions; with `major_label_overrides` and the offset text as `axis_label`; plain values, no Bokeh import) and `zoom_ticker` (`CustomJSTicker` + `CustomJSTickFormatter`; imports Bokeh). Both return settings for `p.xaxis.update(**...)`, as `busdayaxis.plotly.tickvals` returns settings for `fig.update_xaxes`. `xticks` is named after the HoloViews option it fills.
- Zoom: Python computes `BusdayMap.ticks(freq=...)` over the whole range for every frequency of the tables in `_core` (`_INTERVALS`), leaving out a frequency with more than `limit` (2000) ticks; at 5000 the example page was 377 KB (1-minute ticks over two weeks), at 2000 it keeps 5-minute ticks. The JavaScript (about 40 lines) chooses as `BusdayMap.ticks` does: coarsest unit with >= `minticks` units in view, then the smallest interval with <= maxticks ticks. Hours and finer use the exact span; years, months and days count ticks, so the choice can differ from `BusdayMap.ticks` near a threshold. The formatter finds the level whose ticks hold the shown ticks as a run (first in the ticker's order; ambiguous only for one or two ticks) and looks up its label. Labels are those of the whole range; the axis label is the offset of the whole range.
- No JS port of the core: tick choice needs business-day counts and data knots, which only Python has. Precomputed levels keep the logic in one place.
- Tests run the ticker and formatter code in node, as BokehJS calls it (skipped without node). hvPlot/HoloViews: `xticks` option and a hook, rendered with `hv.render`.
- Docs: page `docs/libraries/bokeh.md` (shared layout from `dev`). Each example shows one problem people have, first on the plain axis (off-time or data gaps shaded), then with busdayaxis on the same data: weekends (`plot_1`), off-hours (`plot_2`), a holiday next to the weekend and a lunch break (`plot_3`, `fixed_ticker`), gaps in the data and equal width per point with zoom (`plot_4`), hvPlot without a way to skip missing data (`plot_5`), and date labels on the row-number workaround (`plot_6`: ticks at round row numbers land on arbitrary times, and zoomed in show "10.5"; checked in the browser). Each script writes `docs/assets/libraries/bokeh/<name>.html` (BokehJS from the CDN).
- Checked in the browser (example HTML): fixed ticks 06 .. 10, 13 .. 17 with Thu 9 Jan as a gap; in data mode Thu 9 left out; zoomed to one day, hourly ticks Jan-06, 10:00 .. 16:00, Jan-07; hover shows "Mon 06 Jan 14:00".
- Found, not changed: at minute frequencies `BusdayMap.ticks` labels the day tick "00:00" although it is drawn at the session open (`ZERO_FORMATS[4]` is `%H:%M`). Same in every adapter.

## [2026-12-17] decision | Intraday ticks give way to day-start ticks
A day starts where the previous one closed, so a 16:00 tick lies one business hour before the next day's tick and their labels collide (seen in the plotly example). `BusdayMap.ticks` now drops an intraday tick at half a tick step or closer to a day-start tick (`_clear_day_starts`). The step is the median step between intraday ticks, so data mode with `spacing="equal"` works the same way.

## [2026-12-17] decision | Weekly ticks start each calendar week
`BusdayMap.ticks` counted every 5th business day for weekly ticks, so a holiday shifted all later ticks to another weekday (Mon, Tue, Wed ...). When the daily interval is a whole number of weeks (a multiple of the business days per week), the ticks are now the first business day of every n-th calendar week. Seen in the plotly example on tick labels.

## [2026-12-17] done | plotnine examples as comparisons
Owner feedback: one busdayaxis-only example does not convince. `examples/plotnine/plot_1_remove_weekend.py` to `plot_5_facets_and_zoom.py` each stack plotnine's `scale_x_datetime` (off-time shaded with `annotate("rect", ...)`) over `scale_x_busday`, with plot composition (`p1 / p2`, plotnine 0.15). Each script is self-contained: a shared `_compare.py` in the gallery folder would be listed as a gallery entry unless `mkdocs.yml` ignored it.

## [2026-12-17] finding | to_busday steps back at midnight by float noise
`BusdayMap(bushours=(9, 17)).to_busday` gives 00:00 a position about 9e-13 below 23:45 of the day before. Comparing positions with `== 0` splits each night in two; the examples compare with a tolerance (1e-9). Not changed in the core.

## [2026-12-17] done | plotnine examples: one problem each
Owner guidance: an example shows a problem people have, then the fix on the same data. `plot_1_remove_weekend` (weekend plateaus), `plot_2_business_hours` (nights take the width; session 09:30-16:00), `plot_3_holidays` (NYSE holidays 2024/25 remain once the weekends are gone; `holidays_from_exchange`), `plot_4_data_gaps` (long lines across a halt and the nights; data mode, also `spacing="equal"`). Dropped the lunch-break and the facets-and-zoom examples: they showed features, not problems.
## [2026-12-17] decision | Altair adapter: quantitative axis of business time
Demand: altair issue 1904 (a temporal axis cannot leave out time, so users take an ordinal axis and lose pan and zoom), altair 2065, streamlit 4269. Built on `dev` for its own pull request.
- Route: a column of `to_busday(dates)` on a quantitative axis. `axis.values` are the tick positions of `BusdayMap.ticks`; `labelExpr` is `indexof(values, datum.value) < 0 ? '' : labels[indexof(...)]`, with values and labels written by `json.dumps` (exact floats, quotes escaped). Vega passes the given values back unchanged, so the lookup is exact. The offset text is the axis title (none: no title, else Vega-Lite shows the field name).
- Names follow Vega-Lite: `axis` and `scale` return the property dicts; `x` returns the `alt.X` (altair imported inside), as the common case needs both and `type="quantitative"`. A `title` given to `x` replaces the axis title, since the axis title wins in Vega-Lite.
- `scale` turns `zero` off (a quantitative scale starts at zero by default, far from business-day positions) and `nice` off.
- Zoom (`.interactive()`): works; ticks are fixed, those outside the view disappear (Vega drops values outside the domain), no new ticks appear. Documented in `axis`. Checked in the browser pane on `tmp/busday_altair_inline.html`.
- Tests render the spec with vl-convert (new in the `test` group), so the `labelExpr` is evaluated by Vega itself.
- Finding: `to_busday` of a day tick (00:00) gives 4783.99999998, not 4784, so a tick exactly on a hand-set domain edge falls 2e-8 outside and Vega drops it. Domains from `scale` use the same `to_busday`, so they are not affected.
- Examples follow the plotly layout, one problem each (owner: an example shows a problem people have, then the fix on the same data): `plot_1_remove_weekend` (weekend plateaus), `plot_2_business_hours` (nights take the width), `plot_3_holidays` (holidays next to weekends), `plot_4_data_gaps` (lines across missing data), `plot_5_ordinal_workaround` (equal width per point: the ordinal workaround loses pan and zoom, busdayaxis keeps it).
- Finding (core, not changed): in data mode the weekmask is all seven days, so automatic ticks every two days on Mon 6 to Fri 17 Jan give 06, 08, 10, 13, 14, 16 (the Sunday 12 tick moves to Monday 13, next to 14). The examples avoid it: their data-mode ranges are short enough for daily ticks.
## [2026-12-17] decision | dygraphs adapter: numeric axis, ticks that follow zoom
dygraphs (the owner's Python wrapper, on PyPI as `dygraphs` 0.0.14; in the `test` and `doc` groups) has no date axis with breaks, so `busdayaxis.dygraphs.axis(map, dates)` takes the numeric route: x values from `to_busday`, keyword arguments for `Dygraph.axis("x", ...)` as JavaScript strings, no dygraphs import.
- Zoom: dygraphs calls the ticker with the visible range and the axis width. `axis` writes the ticks of the full range at each frequency in `ZOOM_FREQS` (YS .. 5min, at most `max_ticks` each) into the page; the JS takes the finest level whose ticks in view fit `pixels / pixelsPerLabel`. A JS port of the tick choice was not needed. With `freq=` or `zoom=False` there is one level.
- Minute levels span several days here, so the core's minute labels ("00:00" at a day start) are replaced by hour-level labels (`format_ticks(level=HOURLY)`): the day start shows the day.
- Legend: a lookup table of data positions and date strings (by row, else nearest position), not an inverse map in JS.
- The axis label is the offset of the full range; it does not follow zoom.
- Tests run the JavaScript in node (skipped without node).

## [2026-12-17] done | Bugs from the review of dev (four models)
- Default `AutoDateLocator` (released): ticks a week or more apart that fall on an off-day roll forward to the next business day instead of being dropped; closer ticks are dropped as before. The tick dump of all 30 gallery examples is identical before and after.
- Time zones, one rule: time-zone-aware input is read in UTC, as Matplotlib stores it, with a `UserWarning` (`TZ_WARNING`). plotnine followed wall-clock time; it now follows the core. Not wall-clock: the released scale sees only Matplotlib's UTC floats.
- `BusdayMap.ticks`: a day start at minute or second level names the day (it showed "00:00"); day intervals 5, 10, 20 and `freq="W"` count whole weeks of the weekmask (a 7-day week wandered across weekdays); `_clear_day_starts` takes the tick interval as its step (the median of the remaining ticks dropped one-per-day ticks) and uses searchsorted, not an n-by-m matrix.
- `plotly.rangebreaks`: returns `[]` when nothing is cut out. `dygraphs.axis`: ignores NaT; skips a zoom level with more than twice `max_ticks` ticks before computing it (3 years of 5-minute data: peak 1.7 GB before, 0.12 GB after).
- README plotly quick start: daily dates at midnight all fell inside the breaks of `bushours=(9, 17)`, so plotly drew nothing; it now cuts weekends only.

## [2026-12-17] done | Interactive examples in the mkdocs gallery
- `examples_plotly/`, `examples_bokeh/`, `examples_altair/`, `examples_dygraphs/` are now sub-galleries `examples/<library>/`, with files `plot_<library>_<n>_*.py` (mkdocs-gallery needs file names unique across the gallery) and helpers `_compare_<library>.py` (one name per library, or Python reuses the first `_compare` it imports; `ignore_pattern` skips names that start with `_`).
- `tools/gallery_html.py` is a mkdocs hook (puts `tools/` on the import path) and the scraper `gallery_html`: the chart that ends a code block (plotly figure, Bokeh layout, Altair chart, Dygraph, or `HTMLPage` from `_compare_dygraphs`) goes to `images/mkd_glr_<example>_NNN.html` and into an iframe that grows to its content. `ignore_repr_types` keeps their repr off the page.
- The library pages keep their text and embed the HTML the gallery writes; the committed copies in `docs/assets/libraries/` are gone.
- Thumbnails: mkdocs-gallery makes them from Matplotlib figures only. `tools/snapshot_thumbnails.py` takes screenshots with headless Chrome into `docs/assets/thumbs/`; each example names its PNG in `# mkdocs_gallery_thumbnail_path`. Rerun after an example changes.
- Sub-galleries stay in alphabetical order: in mkdocs-gallery 0.10.4 any `subsection_order` recurses without end (its inner `sortkey` calls itself).


## [2026-12-17] decision | Docs: one API page per library, charts only in the gallery
The menu had API, Plotting libraries and Examples side by side, and each library's charts showed twice. Now: API → a short index (`api/index.md`, the section page in Material, so `/api/` still opens), Matplotlib (`api/matplotlib.md`, with the seaborn, pandas, mplfinance and Prophet notes; old `/api/#busdayaxis....` anchors now miss), BusdayMap, and one page per library with its guide, an examples list (linked to the gallery), its limits and its API. `docs/libraries/` is gone; it was never in a release. Options compared: split only the API page (charts twice, library names three times in the menu), or library pages under Reference → Libraries (one level deeper).

## [2026-12-17] done | Matplotlib groups first in the gallery
The gallery sections that use the busday scale come first, each headed "Matplotlib: …": the folders are `0_financial_plots` and `1_other_libraries`, as mkdocs-gallery sorts sub-galleries by folder name (its `subsection_order` is broken in 0.10.4) and cannot nest them. Their page URLs changed. The known-limitations example (non-linear scales and `vlines`) is now `examples/plot_9d_known_limitations.py`, last in the Matplotlib section.

## [2026-12-17] decision | seaborn.objects: set the scale after .plot(), no new API
Checked with seaborn 0.13.2 and Matplotlib 3.10.8.
- `so.Plot(...).on(fig).plot()`, then `ax.set_xscale("busday", ...)` on each axes: works, facets included. Fri 17:00 and Mon 09:00 share one position (`tests/test_works_with.py`).
- A busday scale set before `.on(ax).plot()` is dropped: seaborn sets its own x scale (`get_xscale()` gives `"function"`). A test guards this.
- `so.Continuous(trans=(to_busday, from_busday))`: the transform gets Matplotlib date numbers, not datetimes, and the inverse must return numbers. With wrappers that convert, positions are right, but `BusdayMapLocator` fails (it needs a busday scale on the axis), and calendar locators put ticks into closed time. Not documented as a route.
- A helper (`busdayaxis.seaborn.scale(busday_map)` returning a configured `so.Continuous`) would need a locator that takes a `BusdayMap` directly, a new public argument. Not built; owner to decide.

## [2026-12-17] decision | bqplot adapter: Python ticks, a Python zoom observer
bqplot issue 801 asks for a discontinuous `DateScale`. bqplot has no tick callback in JavaScript, so `busdayaxis.bqplot` plots `to_busday(dates)` on a `LinearScale` and sets `Axis.tick_values` and `Axis.tick_labels` from `BusdayMap.ticks`. `link_zoom` observes `scale.min`/`scale.max` (set by `PanZoom`) and recomputes the ticks in Python. It works in a live kernel only; the static gallery pages keep the ticks of the full range. Not done: a custom bqplot JavaScript scale or axis (a separate npm package to maintain).

## [2026-12-17] finding | bqplot details
- `Axis.tick_labels` is looked up in JavaScript by the tick value as a string: a float key must be written as JavaScript writes it (`14354`, not `14354.0`). `_js_key` does this; a test guards it.
- bqplot 0.13 `Axis` has no `orientation`; use `side="left"`. Passing it gives only a traitlets `DeprecationWarning`.
- One `Lines` mark with 2-D x and `fill="inside"` drew some boxes but not the weekend box in the gallery; one mark per box draws all.
- mkdocs-gallery re-runs an example only when its own file changes, not when its `_compare_*.py` helper changes: delete `docs/generated/gallery/<lib>/*.md5` to force it.
- `to_datetime64` recurses without end on a list that mixes a string and a time-zone-aware `Timestamp` (pre-existing); `link_zoom` converts *start* and *end* one at a time.

## [2026-12-17] decision | pyqtgraph adapter: an AxisItem subclass, PNGs in the docs
`busdayaxis.pyqtgraph.BusdayAxisItem` subclasses `pyqtgraph.AxisItem` and overrides `tickValues` and `tickStrings`. pyqtgraph calls both in Python on every redraw, so the ticks of `BusdayMap.ticks` follow pan and zoom without precomputed levels (unlike Bokeh and dygraphs).
- Import: the module imports pyqtgraph at the top; a lazy class factory was not worth its cost (worse docs, worse typing). `import busdayaxis` does not import the module, so pyqtgraph stays optional.
- Tick density: `maxticks` = axis length / `label_spacing` (80 px), `minticks` = min(5, that). One tick level; no minor ticks.
- Offset text: set as the axis label when it changes (`show_offset=False` keeps the user's label). Set inside the paint call, it moves the layout once; the scraper processes Qt events before the export.
- Views beyond 1678-2261 are clipped to the calendar of `BusdayMap` (beyond it `from_busday` gives NaT).
- Readouts: `datetime_at(x)` (`from_busday` of one position, None outside the calendar). pyqtgraph has no data-transform hook, so x values stay in business days.
- Docs: pyqtgraph is a Qt app. `tools/gallery_html.py` sets `QT_QPA_PLATFORM=offscreen` in `on_config` and exports a `GraphicsLayoutWidget` that ends a code block to `images/mkd_glr_<example>_NNN.png` (`ImageExporter`, twice the size), shown with an `<img>`. `snapshot_thumbnails.py` copies these PNGs as thumbnails. The examples' `show()` runs the Qt event loop unless offscreen, so a run from a terminal opens the window.
- Finding: the map's positions differ from exact sums by about 2e-8 days; a view edge exactly on a tick can drop it. Tests use a 1e-6 margin.

## [2026-12-17] decision | ECharts adapter: axis breaks plus busdayaxis ticks
Prototype (ECharts 6.1.0 from jsDelivr, pyecharts 2.1.0, in the in-app browser): `xAxis.breaks` with `gap: 0` on a `time` axis cuts out nights, a lunch break, the weekend, a holiday and a 09:30 open correctly. A year of 15-minute data (7,453 points, 513 breaks) renders in about 78 ms; a zoom takes about 3 ms. So `busdayaxis.echarts` takes the break route, not the numeric route (value axis on `to_busday`).
- ECharts labels both edges of every break and has no option to turn that off (`breakTicks: 'only_break'` is internal). With hundreds of breaks the axis has only these labels and the plot layout collapses; the zig-zag break marks fill the plot. So `axis(map, start, end)` hides `breakArea` and sets `axisTick`/`axisLabel.customValues` from `BusdayMap.ticks` (at the session open, as `plotly.tickvals`), with a JS formatter that looks the label up. These ticks do not follow dataZoom; `breaks` alone keeps ECharts' own ticks for short ranges.
- Break bounds and tick values are local date strings by default: ECharts reads date strings in the browser's time zone, as it reads string data. `epoch_ms=True` gives numbers, for numeric data with `useUTC: true`. The formatter's table keys are local date strings; tests run it in node under three time zones.
- pyecharts JSON-escapes `JsCode` source, so double quotes and backslashes break it: labels are percent-encoded and decoded in JS. `js_code=` takes the host's wrapper (pyecharts `JsCode`); without it the formatter is a plain string.
- `breaks` reuses the private `_cut_out` and `_view` of `busdayaxis.plotly` (no plotly import there), rather than moving them into the core.
- Finding: ECharts draws a point inside a break at the break's position, so the examples leave out points in collapsed time. dataZoom percentages count calendar time.
- Finding: pyecharts' default asset host (assets.pyecharts.org) served an expired certificate on 2026-12-17; the scraper sets the chart's `js_host` to jsDelivr.

## [2026-12-17] decision | Highcharts adapter: breaks from a BusdayMap
- `busdayaxis.highcharts.breaks` gives `xAxis.breaks`; Highcharts Stock's ordinal axis already hides time without data but gives every point the same width, and `repeat` breaks cannot express holidays or data gaps. The adapter adds these two.
- Weekly schedule as `repeat` breaks (any range, few breaks); holidays and gaps as explicit breaks minus the repeats, so the list never overlaps. Highcharts would merge overlaps itself (its `setAxisTranslation` counts in/out edges), but a clean list is easier to check and matches the plotly adapter.
- Labels without JavaScript: `labels.format` with a chain of `{#eq value ms}label{/eq}` blocks. A JS formatter would need a wrapper that evaluates JS strings (highcharts-core `CallbackFunction`, NiceGUI `:` keys).
- The examples are plain HTML pages with the options dict, not highcharts-stock objects: no Python dependency for the docs, and the same dict goes to any route. highcharts-stock is a test dependency only, to check it accepts the dicts.
- The examples load Highcharts Stock from jsDelivr (`npm/highcharts@13`), not code.highcharts.com: the latter answers 403 without a Referer header, so pages opened from disk and the headless thumbnail run get no chart.
- Licence: Highcharts JS is commercial, free for non-commercial use; the docs page says so. Nothing of Highcharts is in the repo or the package.

## [2026-12-17] decision | plotly second; API pages link the gallery, not each example
plotly is the second library after Matplotlib: it comes directly after Matplotlib in the API nav, the API index, the README and the overview, and its gallery folder is `examples/2_plotly` (sub-galleries sort by folder name). The API pages no longer list each example; one link points to the library's section of the gallery.

## [2026-12-17] decision | Dashboards: a docs page, no adapter
Dash, Streamlit, Panel and NiceGUI show the charts of plotly, Altair, Bokeh, Matplotlib, ECharts and Highcharts, so busdayaxis needs no module for them. `docs/dashboards.md` gives one snippet per dashboard with the existing adapters, and the points to look out for. Every snippet ran headless in a throwaway environment (dash 4.5.2, streamlit 1.68.0, streamlit-bokeh 3.10.1, panel 1.11.2, nicegui 4.2.0, nicegui-highcharts 3.5.0, anywidget 0.11.0), checked in a browser.
- Streamlit 1.68 removed `st.bokeh_chart`; Bokeh goes through the `streamlit-bokeh` component. `st.line_chart` has no axis settings (only `x_label`, `y_label`), so it cannot show a busday axis.
- NiceGUI `ui.altair` needs `anywidget`. `ui.echart` runs a value as JavaScript only under a key that starts with `":"`; the ECharts formatter of `echarts.axis` is moved to `":formatter"`. `ui.highchart` with the default chart type needs `extras=["broken-axis"]`; without it Highcharts ignores the breaks.
- The NiceGUI snippet uses `busdayaxis.echarts` and `busdayaxis.highcharts` from their adapter branches; the page does not link their API pages until they are on `dev`.


## [2026-12-17] decision | One data set per scene across the libraries
The library examples of one scene use the same data: remove weekends, business hours, lunch break and holiday, gaps in the data (plotly's dates, schedule and seed). Highcharts 1 and plotnine 1, 2 and 4 were changed to match; plotnine 2 now uses `bushours=(9, 17)`, the half-hour open has its own plotly example. Two keep their own data on purpose: ECharts 3 opens at 09:30 (it also shows the half-hour open), and Bokeh 4 mixes 30-minute and hourly steps (uneven data for `spacing`).

## [2026-12-17] decision | Highcharts: keep the adapter, no live demos
Highsoft's EULA (shop.highcharts.com/license-eula, checked 2026-12-17) allows free use only for personal and educational use; it counts non-profits as commercial use, and allows its CDN only for personal and educational use (1,000 requests a day). A public docs site that loads Highcharts is outside that. So `busdayaxis.highcharts` stays (MIT, writes option dicts, includes and loads nothing of Highcharts), the gallery examples `examples/highcharts/` are removed (in git history), and `highcharts-stock` (a proprietary licence on PyPI) is no longer in the dependency groups; its one test skips without it. The API page states the licence; the earlier text wrongly said non-profits were free.

## [2026-12-17] decision | Alternatives section on each API page
A search for existing solutions per library (local note `tmp/review_2026-12-17/prior_art.md`) found none that the adapters duplicate. plotly `rangebreaks`, Highcharts Stock's ordinal axis and repeating breaks, finplot (pyqtgraph, candlesticks) and mplfinance cover parts. Each API page now has an "Alternatives" section that names them, and says when they are enough.

## [2026-12-17] decision | Adapters never import each other
An adapter builds on the core only. `_view` and `_cut_out` (the collapsed time between two dates), which the ECharts and Highcharts adapters imported from `busdayaxis.plotly`, moved to `_core.py`. `tests/test_layers.py` checks that no adapter imports another. A case where sharing between adapters makes sense needs the owner's approval first.

## [2026-12-17] decision | busdayaxis.seaborn.Busday, a scale for seaborn.objects
seaborn.objects sets its own x scale on the axes, so a busday scale had to be set after `.plot()`, on each axes. `Busday` is a subclass of `so.Temporal` for `.scale(x=...)`, the native place in seaborn.objects: its `_get_scale` returns a `BusdayScale`, which seaborn sets on every axes (facets included), and its `_get_transform` is the busday transform, as seaborn maps coordinates back with the axis transform. It takes the parameters of `set_xscale("busday", ...)`, keyword-only; `data="auto"` uses the values seaborn passes to the scale. `.tick()` and `.label()` have no effect. It overrides private seaborn methods (`_setup`, `_get_transform`, `_get_scale`); `tests/test_seaborn.py` guards their signatures. Tested with seaborn 0.13.2.

## [2026-12-17] decision | Names of the BusdayMap tick classes; Matplotlib as an extra
`BusdayMapLocator` and `BusdayMapFormatter` (unreleased) are now `BusdayAutoLocator` and `BusdayConciseFormatter`: named by behaviour, as Matplotlib's `AutoDateLocator` and `ConciseDateFormatter`, and not to be confused with the released `BusdayLocator`. `BusdayMap` and `plotly.rangebreaks`/`tickvals` keep their names. Matplotlib moved from the dependencies to the extra `busdayaxis[matplotlib]`: the core and the adapters for other libraries need only numpy. With Matplotlib installed, `import busdayaxis` loads the Matplotlib part and registers the scale as before; without it, the Matplotlib names raise an `ImportError` that names the extra (`tests/test_optional_matplotlib.py`). An environment that got Matplotlib only through busdayaxis loses it on upgrade; the release note must say so.

## [2026-12-17] decision | BusdayMap ticks are the scale's default
`set_xscale("busday")` now sets `BusdayAutoLocator` and `BusdayConciseFormatter`, which measure the view in business time (the owner chose this over an opt-in flag). The old default, `busdayaxis.AutoDateLocator` with `AutoDateFormatter`, picked its interval from the calendar span: a day with a lunch break got one tick, six weeks skipped a week (`tmp/ticks_default_vs_busdaymap.png`). A `BusdayLocator` or `DateFormatter` on the axis before `set_xscale` is kept, as before; so mplfinance's own `DateFormatter` stays, and its example sets the formatter. The ticks of every figure change: nothing raises, and the release note must say so. The two regression tests of the old default now set `busdayaxis.AutoDateLocator` explicitly; two new tests pin the new default (a tick each Monday over eight weeks, each business day over two).

## [2026-12-17] decision | Data mode: weekmask from the data, gap limit for irregular steps
Two wrong outputs from the package review (`tmp/review_2026-12-17/package_review.md`). (1) Daily data with missing days kept its weekends: the data-mode weekmask was all seven days, and the missing days (two-day steps) raised the gap limit above the weekend step. The default weekmask in data mode is now Monday to Friday, plus Saturday or Sunday if the data has a point on it; so the calendar leaves out a weekend without data, and the gap rule handles the rest. With `data="auto"` the scale builds its map again once the data is known. A close at the end of a data gap (Tue 17:00 = Wed 09:00) is now part of that gap for `gaps()`. (2) Trades at random times were cut into pieces: about 12% of exponential steps exceed 1.5 times the upper quartile. The limit is now the larger of `1.5 * q75` and `q75 * (q75 / q25) ** 1.5`, an upper fence in log space: for regular steps (q25 = q75) it stays 1.5 * q75; for exponential steps it is about 7.6 * q75. Regression tests in `tests/test_data_mode.py`, both seen failing on the old code.

## [2026-12-17] done | Release blockers from the package review
The busday scale warns for time-zone-aware data (read from the axis units, as Matplotlib converts the dates to UTC numbers before the scale sees them). `holidays_from_exchange` moved to `_holidays.py` and works without Matplotlib. The CHANGELOG no longer calls the new ticks opt-in and has a Changed section for the Matplotlib extra and the default ticks. The package description and keywords name the other libraries.

## [2026-12-17] decision | Month names only on ticks that open the month
The adapter reviews (`tmp/adapter_review_2026-12-17/SUMMARY.md`) found that the concise labels put a bare month name on the first tick of each month, also when that tick is mid-month: weekly ticks labelled 17 Feb "Feb", which reads as 1 Feb. Matplotlib's `ConciseDateFormatter` shows the day number there and names the month nowhere. Now a bare month name stands only on a tick that opens the month: the 1st, or in `BusdayMap.ticks` the first business day (`_opens_month`, passed as `starts`). Another first tick in a new month shows month and day ("Feb-17"); the same holds for years at month level ("2025-Oct"). The first tick also gets both units when the ticks cross a month or year, so January in a Jan-Mar view is named. Hour ticks keep their rule: the first tick of a new day names the day.

## [2026-12-17] done | busdaycal copyable; pandas period warning
A `numpy.busdaycalendar` cannot be pickled, so a map, scale or `Busday` holding one could not be copied: every plotnine plot with `busdaycal=` failed, and such Matplotlib figures could not be pickled (v0.3.1 too). `split_busdaycal` keeps its weekmask and holidays instead. The scale now warns when pandas plotted the axis as periods (a regular index plotted without `x_compat=True`, with or without `freq`); the axis then showed 2009.

## [2026-12-17] decision | One signature for the library modules
The owner approved five rules for the unreleased library modules. (1) The range is `start=None, end=None`: two dates, or the plotted dates as `start` with no `end`, or nothing in data mode; `_core._range` does it once and raises one message, `RANGE_ERROR`. (2) `altair.x` takes `field` by keyword, after `start` and `end`. (3) `freq` and `fmt` wherever labels are made; pyqtgraph's `BusdayAxisItem` gained `freq`. (4) `minticks` and `maxticks` reach `BusdayMap.ticks` in every module that calls it. (5) The size limit of the zoom levels is `limit` in Bokeh and dygraphs (was `max_ticks` in dygraphs). `dygraphs.axis` keeps `dates` (the legend needs every point). Tests: `tests/test_range_rule.py`.

## [2026-12-18] decision | Axis title: the user's title, then the offset
The library modules overwrote the user's axis title with the offset text. The owner chose `title=` plus the offset: every function that sets an axis title takes `title=None`; None gives the offset alone, a title gives `"{title}, {offset}"` (or the title alone if there is no offset). `_core._title` does it once. bqplot `link_zoom` keeps the title on zoom; `altair.x` moved to the same rule (before, a title replaced the offset). Options not taken: a title that replaces the offset; docs only.

## [2026-12-18] done | Adapter bugs from the review of 2026-12-17
All bugs on the ROADMAP list are fixed, each with a regression test seen failing on the old code. plotly: each break starts 1 ms after the close (plotly hides `[start, end)`), checked in headless Chrome (27 of 27 points drawn, was 25); WebGL (px over 1000 rows) documented. Altair: `tickCount` keeps all ticks in layered charts (checked with vl-convert); the offset is the channel title, so a chained `.title()` replaces it; chained `.axis()`/`.scale()` documented. ECharts and Highcharts read numbers as epoch ms (`_core._from_numbers`); other modules refuse numbers; ECharts 6.1 named as the minimum for `axis()`. bqplot: `link_zoom` clips the view to 1678-2261, ignores NaN, refuses a `DateScale`. pyqtgraph: a view end at a close reads as that day; when pyqtgraph drops an edge label, the other ticks are labelled again at the same frequency (`BusdayMap._freq`), so the year or day moves to the offset; the label row is kept from the start (checked with the reviewer's scripts). plotnine: `date_breaks`/`date_labels` name `freq`/`fmt`; `xlim()` documented. seaborn: positional arguments to `Busday` raise. Axis titles: see the decision of the same day.

## [2026-12-18] done | Use-case examples and a Recipes page
New gallery section `examples/3_use_cases/`: a Gantt chart in working days (plotly `px.timeline`), a heatmap by business hour (`pcolormesh`), time on the y axis, a trend line fitted in business time (plotnine `geom_smooth`), a histogram with equal business-time bins (seaborn; the scale must be set before `histplot`) and gap marks (plotly, both routes). New page `docs/recipes.md`: dates on hover (plotly, Bokeh, Altair, bqplot, pyqtgraph), positions back to dates, and gap marks from `BusdayMap.gaps()` per library. `tests/test_recipes.py` runs every block of the page. Checked: the images; plotly hover on the numeric axis in headless Chrome. Not checked in a browser: the Bokeh, Altair and bqplot tooltips. `mark_gaps` has no y-axis option, so the y-axis example has no gap marks.

## [2026-12-18] finding | Zoom-following ticks in plotly: prototype
Prototype in local `tmp/zoom_ticks/`: Python computes the ticks of 18 levels over the whole range; on `plotly_relayout` about 30 lines of JS pick the finest level with at most 10 ticks in view. Checked in headless Chrome at four zoom ranges: the ticks follow the zoom and the positions are right. Differences from `BusdayMap.ticks`: the level choice (needs `_freq` in JS), the concise labels (need `format_ticks` in JS, as they depend on the view), and the tick at the session close. Page size 1008 kB for 6 months of 30-minute data, 547 kB of it the 5-minute level. A full port of the tick rules would be about 500 lines of JS with a few kB of payload. Decision left to the owner (ROADMAP).

## [2026-12-18] done | Safe fixes and MidBusdayLocator before the release
Commit 895ca45. `bushours` raises for a week without business hours and for a weekday given twice, and takes `"24:00"` and numpy numbers. `mark_gaps` takes `lw=`/`c=`. The README images come from `tools/readme_images.py`; the examples no longer save files. mkdocs pinned below 2; the setuptools dynamic version removed (`uv build` no longer warns, the version stays `0.3.1.post122`). `MidBusdayLocator` (owner approved the visible change): the tick lies after half of the day's business hours (09:00-12:00 + 13:00-17:00: 13:30, before 13:00 at 0.43 of the width); without a lunch break the ticks are the same; in data mode a day without data gets no tick. Hand-calculated tests, seen failing on the old code.

## [2026-12-18] done | A tick at the session close at the right edge of the view
Owner chose option B. The wrapped locators (`HourLocator`, `MinuteLocator`, ...) dropped every session close, as it shares its position with the next open; at the right edge of the view no open follows, so the end of the session had no tick (`HourLocator(byhour=[9, 13, 17])` to Tue 17:00 ended at 13:00). A close now gets its tick if it is at or after the view's right edge in business time and no kept tick has its position. Between days and at a lunch close nothing changes. Not changed: `busdayaxis.AutoDateLocator` (picks its own hours) and the default `BusdayAutoLocator` (core ticks shared by all library modules; the pyqtgraph edge rule depends on them). Two old tests asserted no close tick at the edge; updated.

## [2026-12-18] decision | set_xscale replaces a formatter set before it: not a bug, documented
Checked: `ConciseDateFormatter`, `FuncFormatter` and the `date.converter="concise"` formatter set before `set_xscale("busday")` become `BusdayConciseFormatter`; a `DateFormatter` set before, and any formatter set after, is kept. Matplotlib's own scales replace formatters the same way (`FuncFormatter`, then `set_xscale("log")` gives `LogFormatterSciNotation`), and the scale cannot tell a formatter the user set from one Matplotlib set when plotting dates. Owner chose to document it (BusdayScale Notes, docs/index.md); no code change.

## [2026-12-18] done | holidays_from_exchange scans the calendar's own week
Owner chose option A. Found with `XSAU` (Sunday to Thursday), March 2025: the old code (`pd.bdate_range`) returned the four ordinary Fridays as holidays and missed Sunday 30 March (Eid). It now scans `calendar.weekmask` (both libraries give a form numpy reads), Monday to Friday if the calendar has none. XSAU March: 27, 30, 31; NYSE 2025: unchanged (11 days). Affected calendars: XSAU, TASE, the FX calendars and 24/7. Docs say to pass `weekmask=cal.weekmask` too. A function that returns both week and holidays (`exchange_schedule`) is left for after the release.

## [2026-12-18] done | BusdayLocator.set_tzinfo ignores the time zone and warns
Owner chose option A. `set_tzinfo(New York)` made the base locator place candidates in New York time while the scale reads wall-clock time: `HourLocator(byhour=[10, 12, 14])` gave only 15:00. `tz=` was already ignored. Now `set_tzinfo` keeps UTC and warns unless the zone is None or UTC. Neither Matplotlib nor pandas calls `set_tzinfo` on a locator, so only a user's own call warns. This closes group 2 of the release review (visible-behaviour bugs of the released scale).

## [2026-12-18] done | plotly: ticks that follow zoom and pan (route A)
Owner chose route A and the shape `zoom_ticks(map, start, end, ...) -> str`, a script for plotly's `post_script`. Python computes the ticks of each frequency (years down to minutes) over the range, with their positions, dates and day-start flags; the script picks the frequency as `BusdayMap._freq` does and makes the concise labels from the dates with the core's format strings. Found while testing: (1) a tick in the last hour of a session is dropped next to the following day start, but a view that ends before that day start has it: each level carries these "hidden" ticks, shown only when their day start is not in the view; (2) on a date axis with rangebreaks, plotly misplaces tick values given as numbers: the script gives date strings, as `tickvals` does. Checks: node tests against `BusdayMap.ticks` (fixed views, 60 random views per map and axis type, data mode); headless Chrome with real plotly, 10 views on both axis types, all equal. A frequency with more than 5000 ticks over the range is left out. Script size 0.2 MB for a month of business hours, below 1 MB for ten years; build time up to 1.5 s. HTML renderers only; Dash needs a `relayoutData` callback with `tickvals` (documented, not built).

## [2026-12-18] done | Gallery examples are self-contained
Owner's preference: longer examples that run on their own after copy and paste, over shared helper modules. Every example of plotly, Altair, Bokeh/hvPlot, bqplot, dygraphs, ECharts and pyqtgraph, and the Gantt use case, now shows the busdayaxis chart first and the library's own axis (off-time shaded) after it, each in its own cell; the `_compare_*.py` helpers are in `tmp/removed_example_helpers/`. `tests/test_examples_self_contained.py` fails if an example imports a module of `examples/`. dygraphs charts are now one per cell; the gallery tool embeds them at the height given to `Dygraph(..., height=...)`. Checks: 700 tests pass; every changed example runs; strict docs build passes, each page has its expected number of charts. The thumbnails were remade (busdayaxis chart first) but are not committed.

## [2026-12-18] decision | Docs: Sphinx instead of mkdocs
mkdocs-gallery is no longer maintained and fails on Python 3.14 (`ast.Str`). Owner's choices: pydata-sphinx-theme; pages stay Markdown through MyST; API through autodoc and numpydoc; the chart scraper `tools/gallery_html.py` ported (iframes; pyqtgraph as PNG), not `_repr_html_` capture, which puts the JavaScript of several libraries in one page and cannot show pyqtgraph; the same nav, and the same URLs through the dirhtml builder; mkdocs removed at once. Versions: `tools/deploy_docs.py` keeps mike's layout on the `documentation` branch (a folder per version, `latest/`, `versions.json`) and writes `switcher.json` for the theme's version menu. The docstrings were Markdown inside numpydoc (fences, one table, one link); owner chose to convert them to reST. Docs CI on Python 3.14 (72 of 72 examples run, no warnings).

## [2026-12-18] revisit | Example text to reST after the example inlining
The 71 examples and the gallery READMEs are Markdown; Sphinx-Gallery reads reST, so the build fails with `-W` until they are converted. Owner chose to convert after the example inlining (main checkout) is merged, to avoid conflicts. The converter is in the side-session notes folder (`examples_md_to_rst.py`): it underlines titles, turns fences into `.. code-block::`, links into reST links, single backticks into double, `# mkdocs_gallery_thumbnail_path` into `# sphinx_gallery_thumbnail_path`, and each `README.md` into `GALLERY_HEADER.rst`. Checked on a converted copy: the build passes with `-W`, all 72 example pages show their charts.

||||||| 06b4f37

## [2026-12-18] done | Example text in reST, gallery in two levels by library
After the merge of the self-contained examples from `dev`, the converter turned the example text and the gallery READMEs into reST (`GALLERY_HEADER.rst`); ruff ignores D205 for `examples/**`, as the titles are underlined. Owner chose structure A of three (A by library on two levels, B by problem, C one level regrouped). Sphinx-Gallery finds folders one level deep only, so `examples/` holds three galleries: `matplotlib/` (weekends_holidays, business_hours, ticks, data_gaps, financial, other_libraries, internals), `libraries/` (plotly first, then the other libraries) and `use_cases/`; `docs/examples.md` joins them. The order of the folders is set in `subsection_order`; the `0_` to `3_` prefixes are gone. Gallery page URLs changed (for example `/generated/gallery/libraries/plotly/...`); the 0.3.1 docs keep their own folder. Checks: `sphinx-build -W` passes, 72 of 72 examples run, every example page shows its chart, no thumbnail is a placeholder, the sidebar opens to the example.

## [2026-12-18] decision | Gallery: one list of libraries
Owner's review of the two-level structure: Matplotlib is not a group of its own; the examples list the libraries. Each library is now its own gallery (`examples/<library>/`), in the order Matplotlib, plotly, Altair, Bokeh, bqplot, dygraphs, ECharts, plotnine, pyqtgraph; `docs/examples.md` lists them. Matplotlib keeps its topic folders, seaborn/pandas/mplfinance/Prophet stay a folder under it (owner's choice). Use cases is gone (owner's choice): Gantt chart and gap marks to plotly (renamed `plot_plotly_8_*`, `plot_plotly_9_*`, thumbnails renamed with them), trend line to plotnine, histogram to the seaborn folder (`plot_seaborn_histogram.py`), heatmap and time on the y axis to a new Matplotlib folder, Other chart types. Their titles lost the library suffix. Checks: `sphinx-build -W` passes, 72 of 72 examples run, every example page shows its chart, no placeholder thumbnail.

## [2026-12-18] decision | Gallery: one overview page of all examples
Owner wants one page with the thumbnails of all examples instead of the Examples link page. Options shown: Sphinx-Gallery's own index of one gallery (Matplotlib's topics become top-level folders, as folders nest one level only), or one gallery per library plus a page of `minigallery` directives. Owner chose the native one gallery. `examples/` is one gallery again; the Matplotlib topics are `examples/matplotlib_<topic>/`, titled "Matplotlib: ...", ordered first by `subsection_order`; `docs/examples.md` is gone. Library URLs stay (`/generated/gallery/plotly/...`). Checks: `sphinx-build -W` passes, 72 of 72 examples run, the overview shows 72 thumbnails under 16 headings.


## [2026-12-18] done | Gallery thumbnails in the shape of the thumbnail box
`tools/snapshot_thumbnails.py` trims the white margin and pads each thumbnail to 10:7, the shape of Sphinx-Gallery's thumbnail box. plotly and dygraphs charts fill the page width: the script draws them again in a window of 10:7 (at least 560 px wide, so titles stay whole). Altair, Bokeh, bqplot and ECharts charts have a fixed width: a narrow window cuts them off, so they keep the wide screenshot. Sphinx-Gallery copies a thumbnail again only when the example changes: move `docs/generated` aside before the build. bqplot charts show a black plot area without axes in headless Chrome (also in the old thumbnails); the browser draws them correctly.

## [2026-12-18] decision | The default bushours stays (0, 24)
Owner chose to keep `(0, 24)` as the default, not `None`. An empty week (`bushours=[]` or zero total weight) raises `ValueError` since 895ca45, so `None` would only rename the default and change the signature of the released API.

## [2026-12-18] finding | Tests on the newest Matplotlib and numpy
`uv run --frozen --isolated --with 'matplotlib>=3.11' --with 'numpy>=2.5' pytest -W error::DeprecationWarning -W error::PendingDeprecationWarning` (Matplotlib 3.11.2, numpy 2.5.5, pandas 3.0.1, seaborn 0.13.2): 701 passed, 4 failed, 1 skipped. All four failures are deprecation warnings from third-party code, none from busdayaxis: pandas plotting sets Matplotlib's `locs` attribute (deprecated in 3.11; 2 tests of pandas Periods), and seaborn's objects interface calls `pandas.concat(copy=...)` (deprecated in pandas 3; 2 tests). Without `-W error` the four pass.

## [2026-12-18] done | Open faults checked
`mark_gaps`: the seam where two intervals touch was a bug in `BusdayMap.gaps` (fixed, 64376e0). Marks that do not follow zoom and a second call that adds a second set are reproduced; both change released behaviour, so they wait for the owner. bqplot thumbnails: bqplot takes its colours from JupyterLab theme variables, which a standalone page lacks, so the live gallery pages were black too; the gallery tool now defines JupyterLab's light-theme values (05d1008). `devdocs/architecture.md`: the Highcharts examples note corrected (994f5ce).

## [2026-12-18] done | mark_gaps follows the view
Owner chose option (b). `mark_gaps` keeps its marks in a `_GapMarks` object on the axes (`_busdayaxis_gap_marks`); an `xlim_changed` callback draws them again for the new view, and removes them once the x axis no longer uses the busday scale. A second call replaces the marks; the returned list is updated in place. The marks are now `Line2D` objects added with `add_line`: `ax.plot` (the old slash marks) asks Matplotlib to autoscale, and a redraw inside autoscaling then recursed without end. Side effect: `style="broken"` no longer widens the x view (it did through that autoscaling). Checks: three new tests (zoom out from 3 to 10 closes and in to 2, a second call, a switch to the linear scale), seen failing on the old code; no redraw loop over four draws for each style; the vline figure is pixel-identical to the old one; 708 tests pass; strict Sphinx build passes.

## [2026-12-18] decision | Lock bumped to Matplotlib 3.11
Owner chose (b): `uv.lock` has Matplotlib 3.11.2 (3.10.9 on Python 3.10, which 3.11 no longer supports) and numpy 2.5.5; no second CI job. The pytest settings do not turn warnings into errors, so the four third-party deprecation warnings (pandas plotting, seaborn objects) do not fail CI. plotnine 0.15.9 cannot show a composition of plots (`p / q`) on Matplotlib 3.11 (`AttributeError` in `Gcf.set_active`, also without busdayaxis); a single plot's `.show()` works. So the plotnine examples show their comparison charts one after another (owner choice). Checks: 708 passed on Python 3.13 and 3.10; ty clean; strict Sphinx build passes with 0 warnings. Revisit: a stacked comparison again, once plotnine fixes `.show()` of compositions.

## [2026-12-18] decision | Dashboards page dropped
Owner: it is clear that charts can go into a dashboard, so the Dashboards tab added little. Most of it was general dashboard knowledge or repeated the library pages. The two notes specific to busdayaxis moved to the library pages: NiceGUI's `":"` key for the ECharts label formatter (`docs/api/echarts.md`, Limits) and `extras=["broken-axis"]` for `ui.highchart` (`docs/api/highcharts.md`, Limits). The landing page keeps one sentence on Dash, Streamlit, Panel and NiceGUI. The page never reached `main`, so no redirect. The old page is in `tmp/removed_docs/` (local). This replaces the decision of 2026-12-17 on a dashboards page.

## [2026-12-18] decision | plotly compact breaks wait for plotly.js 4.3.1
Measured in Chromium: hourly prices, 9–17, holidays; current explicit breaks against three compact breaks (weekend pattern, night pattern, holiday values). First draw 1 year 18 → 15 ms, 3 years 62 → 33 ms, 10 years (23,428 points, 2,604 breaks) 410 → 170 ms; zoom the same. With plotly.js 4.3.1 every point sits on the same pixel (0.000 px). With plotly.js 4.1.1, which plotly 7.2.0 (newest) bundles, the compact breaks draw but misplace points by up to 10 px in the full view. Owner decision: no opt-in parameter now; build it, chosen automatically from the installed plotly's plotly.js version, once a plotly release bundles 4.3.1.
