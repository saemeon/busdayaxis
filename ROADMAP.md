# Roadmap
Matplotlib scale that compresses non-business days and off-hours, with business-day-aware locators.

## In progress
## Todo
- Before the next release: add `busdayaxis.seaborn.Busday` to the CHANGELOG and set the version heading (the Matplotlib extra, the default ticks and the warnings are in since 2026-12-17). Owner: reminder asked for 2026-12-17.
- Before the release: the topic "Release work (owner decisions 2026-12-17)" below.
- After the release: the topic "After the release (owner decisions 2026-12-17)" below.
## Review
- Neutral core, ticks and plotly adapter (PR 5, branch `dev`): data mode, `BusdayMap`, `BusdayMap.ticks` with `BusdayAutoLocator`/`BusdayConciseFormatter`, `busdayaxis.plotly`. Owner: review on GitHub; open the plotly examples in the docs gallery (`examples/2_plotly/`).
## Ideas
- README wording: "nearest *preceding* business hour" contradicts its own Mon 08:00 → 09:00 example

## Topics

#### Bugs from the 2026-10 review
done when: each subtask is reproduced and fixed with a regression test, or closed as not a bug in `devdocs/log.md`
- [x] Auto tick spacing (fixed 2026-12-17: the default ticks are now `BusdayAutoLocator`, which measures business time; comparison `tmp/ticks_default_vs_busdaymap.png`): the default `AutoDateLocator` picks its interval from the calendar span, not the business-time span; short sessions can get zero ticks or uneven spacing (2/4/2/6 business days)
- [ ] `MidBusdayLocator` ignores data gaps in data mode (found 2026-12-17)
- [ ] `MidBusdayLocator` with a lunch break (unverified): wall-clock midpoint (13:00 for `[(9,12),(13,17)]`), not the midpoint of active time
- [ ] `mark_gaps` (unverified): `lw=` raises with `style="broken"`/`"both"` (use `cbook.normalize_kwargs`); a seam where intervals touch (`[(9,12),(12,17)]`); marks don't update on zoom or pan; a second call duplicates the artists
- [ ] Zero total hours (unverified): `bushours=[]` (or zero total weight) is accepted, then raises `IndexError` at draw time; validate in `__init__`
- [ ] Input handling: `"24:00"` rejected with a misleading message; non-dict `Mapping`s rejected (checked); `np.int64` hours and keys rejected; duplicate weekday keys (`{"Mon": .., 0: ..}`) silently keep the last one
- [ ] `holidays_from_exchange` (unverified): assumes Mon–Fri (`pd.bdate_range`), so Sun–Thu exchanges get every Friday as a holiday
- [ ] Settings overwritten (unverified): `set_xscale("busday")` replaces a formatter or non-busday locator set earlier (e.g. `ConciseDateFormatter`)
- [ ] `BusdayLocator.set_tzinfo(tz)` (found 2026-12-17, unverified): the docstring says `tz=` has no effect, but `set_tzinfo` still passes a later time zone to the base locator
- [ ] Closing tick (unverified): session ends are excluded by `frac < e`, so there is never a tick at the close

#### Design cleanup
done when: the subtasks are done and the tests pass
- [ ] Memory: each scale builds a 213k-day calendar table (about 3.4 MB); cache it, or restrict it to the data range
- [ ] Duplicated settings: scale settings are copied onto the `Axis` (`_bushours`, `_busday_kwargs`) and stay after switching back to linear; read `axis._scale` as the single source
- [ ] Leftovers: unused `weights` parameter in the converters and transforms; weekday formula duplicated in `_locator.py` and `_utils.py`; `BusdayLocator` never calls `super().__init__`, so there is no `.tz`

#### Tooling
done when: the subtasks are done, `uv build` gives no warning and CI tests the latest matplotlib
- [ ] Docs on Python 3.14: `mkdocs-gallery` 0.10.4 uses the removed `ast.Str`; CI works only because it pins 3.13
- [ ] Pin `mkdocs<2` in the `doc` group (2.0 drops plugins)
- [ ] Remove `[tool.setuptools.dynamic] version` from `pyproject.toml` (setuptools-scm warns)
- [ ] CI tests only the locked matplotlib 3.10.8: bump `uv.lock`, or add a job with the latest versions
- [ ] Make the `plot_0`/`plot_7` save paths independent of the working directory

#### Release work (owner decisions 2026-12-17)
done when: each subtask is done with tests, and `mkdocs build --strict` passes. Source: `tmp/adapter_review_2026-12-17/SUMMARY.md` (local).
- [x] Make `BusdayMap.knots`, `snap_to_data` and `filter_ticks` private; keep `to_busday`, `from_busday`, `ticks`, `gaps`, `with_data` and `highcharts.to_ms` public
- [x] Unify the busdayaxis parts of the adapter signatures: `start` may be the dates array (then `end` is optional); in data mode the extent comes from the map; `freq`/`fmt` and one name for the tick limit everywhere; library vocabulary (`rangebreaks`, `tick_positions`) stays. Five rules approved and built 2026-12-17 (log).
- [x] Fix the adapter bugs: plotly hides points at the session close, px over 1000 rows switches to WebGL; Altair method chaining drops `x()` settings, layered charts thin the ticks, reversed `start`/`end`; ECharts `axis()` crash on 6.0.0 (document 6.1 as minimum), `epoch_ms` numeric `start`/`end` in 1970; bqplot `link_zoom` outside 1678-2262 and on a `DateScale`; bqplot, plotly `tickvals` and dygraphs overwrite the axis title with the offset; pyqtgraph offset names the next day, the year is lost at the edges, offset label set during paint; plotnine `xlim()` replaces the scale silently, `date_breaks`/`date_labels` errors; seaborn `Busday((9, 17))` positional ignored
- [x] Examples (gallery) for use cases that already work: Gantt charts in working days (plotly `px.timeline`, issue 4297), heatmap by business hour, time on the y axis, trend line in business time (plotnine `geom_smooth`), histogram per business hour (seaborn)
- [x] Docs recipes: hover and selections as dates (plotly `customdata` + `hovertemplate`, Bokeh `CustomJSHover`, bqplot `Scatter.names`, pyqtgraph, Altair); marking where time was cut with `BusdayMap.gaps()` in each library, with an example
- [x] Prototype ticks that follow zoom in plotly: the core's tick rules in JS, fed with the schedule as JSON, on `plotly_relayout`. Learn the cost, then decide for the other browser libraries. Built as a ladder of precomputed levels (local `tmp/zoom_ticks/`, log 2026-12-18).
- [ ] Decide: zoom-following ticks by route A (precomputed levels, ~150 lines JS, 0.2 to 1 MB per page) or route B (port the tick rules, ~500 lines JS, a few kB), or not before the release. Table in `tmp/zoom_ticks/NOTES.md` (local). Owner: decide.

#### After the release (owner decisions 2026-12-17)
done when: decided again by the owner; nothing is built yet
- [ ] Candlestick helpers (bar width, 12:00 centre) and candlestick examples per library
- [ ] Live data: extend a data-mode map with new points and return new ticks (Bokeh streaming, Dash, Shiny, pyqtgraph)
- [ ] plotly compact breaks for plotly.js 4.3.1+: two repeating breaks plus holidays, not one break per night
- [ ] Business-calendar grouping: weekly or monthly candles by business week or month; Highcharts `dataGrouping` units and anchor that suit the schedule
- [ ] One shared map for linked charts in data mode (union of dates)
- [ ] plotnine `scale_y_busday`

