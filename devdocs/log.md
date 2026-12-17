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

## [2026-12-17] decision | Intraday ticks give way to day-start ticks
A day starts where the previous one closed, so a 16:00 tick lies one business hour before the next day's tick and their labels collide (seen in the plotly example). `BusdayMap.ticks` now drops an intraday tick at half a tick step or closer to a day-start tick (`_clear_day_starts`). The step is the median step between intraday ticks, so data mode with `spacing="equal"` works the same way.

## [2026-12-17] decision | Weekly ticks start each calendar week
`BusdayMap.ticks` counted every 5th business day for weekly ticks, so a holiday shifted all later ticks to another weekday (Mon, Tue, Wed ...). When the daily interval is a whole number of weeks (a multiple of the business days per week), the ticks are now the first business day of every n-th calendar week. Seen in the plotly example on tick labels.
||||||| b142653
## [2026-12-17] finding | Libraries on Matplotlib axes work with the scale as it is
Checked with seaborn 0.13.2, pandas 3.0.1, mplfinance 0.12.10b0, Prophet 1.6.0, Matplotlib 3.10.8 (`tests/test_works_with.py`, examples in `examples/other_libraries/`, page `docs/libraries/matplotlib-based.md`). Each test draws Fri 10 and Mon 13 Jan 2025, 09:00 .. 17:00 hourly, with `bushours=(9, 17)`, and checks that screen x is affine in the hand-counted business hours (Fri 17:00 and Mon 09:00 at one position). No change to the core or the scale was needed.
- seaborn: works, scale set before or after plotting. With the scale set first, seaborn computes in axis coordinates and maps back with the inverse transform, so a point at a collapsed boundary returns as the next session open (Fri 17:00 comes back as Mon 09:00, same screen position). Data values in the line change; the drawing does not.
- pandas `.plot`: works for an index without a frequency. An index with a regular frequency (`index.freq` set) makes pandas plot period ordinals (for `freq="h"`, hours since 1970) through its PeriodConverter: positions are NaN or wrong. `x_compat=True` makes pandas plot dates. A test guards this pandas behaviour.
- mplfinance: works with external axes, `show_nontrading=True` (otherwise it plots row numbers) and the scale set after `mpf.plot`. Set before, the candle and wick collections get data limits in transformed coordinates (Matplotlib's `Collection.get_datalim` on any non-linear scale, log too; the known limitation with `vlines`). mplfinance sizes candles from calendar spacing; the example sets `update_width_config`.
- Prophet: `model.plot` works with the scale set on `fig.axes[0]` after plotting. `plot_plotly` works with `busdayaxis.plotly.rangebreaks`.

## [2026-12-17] finding | Examples per problem; two limits found on the way
The examples in `examples/other_libraries/` now each show one problem and its fix: seaborn, weekends in daily prices; pandas, nights in intraday data; mplfinance, gaps in the data (data mode); Prophet, a forecast across weekends.
- Default ticks stop early on daily data over several weeks: `bdate_range("2025-01-06", "2025-02-14")` on `set_xscale("busday")` at 8 in wide gets ticks 01-08, 01-15, 01-22 and none after. Same on `main` and `dev`, so not from this branch. `BusdayMapLocator` with `BusdayMapFormatter` gives even weekly ticks; the examples use them.
- Data mode reads every vertex of a collection (`_data.collect_values`); only Rectangle patches are read by centre. mplfinance draws candle bodies as a PolyCollection, so with its default wide candles the corners blur the steps and a 4-hour halt is not found. Narrow candles (`update_width_config`) work (`test_mplfinance_data_mode_leaves_out_gaps_in_the_data`).
