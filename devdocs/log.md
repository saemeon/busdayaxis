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
