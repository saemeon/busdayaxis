# Roadmap
Matplotlib scale that compresses non-business days and off-hours, with business-day-aware locators.

## In progress
## Todo
- [ ] [Release work](#release-work)
## Review
- [ ] [Neutral core, ticks and plotly adapter](#neutral-core-ticks-and-plotly-adapter) (owner)
## Ideas
- README wording: "nearest *preceding* business hour" contradicts its own Mon 08:00 → 09:00 example
- `examples/plotnine/plot_trend_line_plotnine.py` waits on a Matplotlib window when run as a script without `MPLBACKEND=Agg` (the docs build is not affected)
- plotly zoom ticks for Dash: a `relayoutData` callback that calls `tickvals` (documented, not built)

## Topics

#### Neutral core, ticks and plotly adapter
done when: the owner has reviewed PR 5 (branch `dev`) on GitHub and the plotly examples in the docs gallery (`examples/plotly/`) (owner)
- Content: data mode, `BusdayMap`, `BusdayMap.ticks` with `BusdayAutoLocator`/`BusdayConciseFormatter`, `busdayaxis.plotly` (with `zoom_ticks`, 2026-12-18).
- Since 2026-12-18 the docs build with Sphinx and Sphinx-Gallery (pydata theme); the gallery lists one folder per library, Matplotlib's topics first. Build: `.venv/bin/sphinx-build -W -b dirhtml docs <out>`.
- Q: Have you reviewed PR 5 on GitHub and the plotly examples in the docs gallery?
  - why: the item stays in Review until you have looked at it
  - options: done | later | drop
  - proposed: done, after the review

#### Bugs from the 2026-10 review
done when: each subtask is reproduced and fixed with a regression test, or closed as not a bug in `devdocs/log.md`
- The default `bushours` stays `(0, 24)` (owner choice 2026-12-18).
- [x] Auto tick spacing (fixed 2026-12-17: the default ticks are now `BusdayAutoLocator`, which measures business time; comparison `tmp/ticks_default_vs_busdaymap.png`): the default `AutoDateLocator` picks its interval from the calendar span, not the business-time span; short sessions can get zero ticks or uneven spacing (2/4/2/6 business days)
- [x] `MidBusdayLocator` ignores data gaps in data mode (fixed 2026-12-18, 895ca45)
- [x] `MidBusdayLocator` with a lunch break: now the midpoint of business time (fixed 2026-12-18, 895ca45)
- [x] `mark_gaps`: `lw=` raised with `style="broken"`/`"both"` (fixed 2026-12-18, 895ca45)
- [x] `mark_gaps`: a mark where two intervals touch (`[(9,12),(12,17)]`) (fixed 2026-12-18, 64376e0)
- [ ] `mark_gaps`: the marks don't update on zoom or pan (reproduced 2026-12-18: zoomed out from 3 to 10 days, the 3 marks stay)
- [ ] `mark_gaps`: a second call adds a second set of marks (reproduced 2026-12-18)
- Q: How should `mark_gaps` handle zoom and a second call? Both change the behaviour of the released 0.3.1.
  - why: the marks are drawn once, for the view at the time of the call
  - options: (a) mark the gaps of the whole data range at once, and a second call replaces the marks | (b) redraw the marks on each view change (an `xlim_changed` callback), and a second call replaces them | (c) leave it, and document both
  - proposed: (b), as the marks then match any view
- [x] Zero total hours: `bushours=[]` now raises `ValueError` in `__init__` (fixed 2026-12-18, 895ca45)
- [x] Input handling: `"24:00"`, numpy hours and keys accepted; duplicate weekday keys raise (fixed 2026-12-18, 895ca45)
- [x] `holidays_from_exchange` scans the calendar's own week (fixed 2026-12-18, da1b309)
- [x] Settings overwritten: not a bug, as Matplotlib's own scales do the same; documented (2026-12-18, e67be10)
- [x] `BusdayLocator.set_tzinfo(tz)` keeps UTC and warns (fixed 2026-12-18, 93a088c)
- [x] Closing tick: a session close at the right edge of the view gets its tick (fixed 2026-12-18, 3bfcef4)

#### Design cleanup
done when: the subtasks are done and the tests pass
- [ ] Memory: each scale builds a 213k-day calendar table (about 3.4 MB); cache it, or restrict it to the data range
- [ ] Duplicated settings: scale settings are copied onto the `Axis` (`_bushours`, `_busday_kwargs`) and stay after switching back to linear; read `axis._scale` as the single source
- [ ] Leftovers: unused `weights` parameter in the converters and transforms; weekday formula duplicated in `_locator.py` and `_utils.py`; `BusdayLocator` never calls `super().__init__`, so there is no `.tz`

#### Tooling
done when: the subtasks are done, `uv build` gives no warning and CI tests the latest matplotlib
- [x] Docs on Python 3.14: solved by the move to Sphinx-Gallery (2026-12-18); the docs CI job runs on 3.14
- [x] Pin `mkdocs<2`: done (895ca45), then mkdocs was removed with the move to Sphinx
- [x] Remove `[tool.setuptools.dynamic] version` from `pyproject.toml` (895ca45; `uv build` gives no warning)
- [ ] CI tests only the locked matplotlib 3.10.8: bump `uv.lock`, or add a job with the latest versions. On Matplotlib 3.11.2 and numpy 2.5.5: 701 pass; 4 fail only on third-party deprecation warnings (pandas plotting, seaborn objects; log 2026-12-18)
- Q: How should CI test the newest versions?
  - why: busdayaxis is clean on the newest versions, but `-W error` fails on four third-party warnings
  - options: (a) a second CI job with the newest versions that ignores those two warnings | (b) bump `uv.lock` to Matplotlib 3.11 | (c) both
  - proposed: (a), so the lock stays the tested baseline and the new job finds new deprecations early
- [x] Make the `plot_0`/`plot_7` save paths independent of the working directory (`tools/readme_images.py`, 895ca45)
- [x] `devdocs/architecture.md` named a Highcharts examples folder that does not exist (corrected 2026-12-18, 994f5ce)
- [x] bqplot gallery pages had a black plot area: JupyterLab theme colours now defined (fixed 2026-12-18, 05d1008)

#### Release work
done when: each subtask is done with tests, and `sphinx-build -W -b dirhtml docs <out>` passes. Owner decisions 2026-12-17. Source: `tmp/adapter_review_2026-12-17/SUMMARY.md` (local).
- [x] Make `BusdayMap.knots`, `snap_to_data` and `filter_ticks` private; keep `to_busday`, `from_busday`, `ticks`, `gaps`, `with_data` and `highcharts.to_ms` public
- [x] Unify the busdayaxis parts of the adapter signatures: `start` may be the dates array (then `end` is optional); in data mode the extent comes from the map; `freq`/`fmt` and one name for the tick limit everywhere; library vocabulary (`rangebreaks`, `tick_positions`) stays. Five rules approved and built 2026-12-17 (log).
- [x] Fix the adapter bugs: plotly hides points at the session close, px over 1000 rows switches to WebGL; Altair method chaining drops `x()` settings, layered charts thin the ticks, reversed `start`/`end`; ECharts `axis()` crash on 6.0.0 (document 6.1 as minimum), `epoch_ms` numeric `start`/`end` in 1970; bqplot `link_zoom` outside 1678-2262 and on a `DateScale`; bqplot, plotly `tickvals` and dygraphs overwrite the axis title with the offset; pyqtgraph offset names the next day, the year is lost at the edges, offset label set during paint; plotnine `xlim()` replaces the scale silently, `date_breaks`/`date_labels` errors; seaborn `Busday((9, 17))` positional ignored
- [x] Examples (gallery) for use cases that already work: Gantt charts in working days (plotly `px.timeline`, issue 4297), heatmap by business hour, time on the y axis, trend line in business time (plotnine `geom_smooth`), histogram per business hour (seaborn)
- [x] Docs recipes: hover and selections as dates (plotly `customdata` + `hovertemplate`, Bokeh `CustomJSHover`, bqplot `Scatter.names`, pyqtgraph, Altair); marking where time was cut with `BusdayMap.gaps()` in each library, with an example
- [x] Prototype ticks that follow zoom in plotly: the core's tick rules in JS, fed with the schedule as JSON, on `plotly_relayout`. Learn the cost, then decide for the other browser libraries. Built as a ladder of precomputed levels (local `tmp/zoom_ticks/`, log 2026-12-18).
- [x] Zoom-following ticks in plotly, route A (owner choice 2026-12-18): `busdayaxis.plotly.zoom_ticks` returns a `post_script`; it matches `BusdayMap.ticks` in node tests and in headless Chrome (681ea2f). Other browser libraries: not planned.
- [x] Self-contained gallery examples, busdayaxis chart first (owner choice 2026-12-18; c2ae353 to f903a31)
- [x] Docs on Sphinx and Sphinx-Gallery, gallery by library (merged into `dev` 2026-12-18, 0be041e to 026f1d9)
- [ ] CHANGELOG: set the version heading (owner)
- Q: Have you pushed `dev` and set the CHANGELOG version heading?
  - why: the release needs both; only you push
  - options: done | later | drop
  - proposed: done, after the docs review

#### After the release
done when: decided again by the owner; nothing is built yet. Owner decisions 2026-12-17.
- [ ] Candlestick helpers (bar width, 12:00 centre) and candlestick examples per library
- [ ] Live data: extend a data-mode map with new points and return new ticks (Bokeh streaming, Dash, Shiny, pyqtgraph)
- [ ] plotly compact breaks for plotly.js 4.3.1+: two repeating breaks plus holidays, not one break per night
- [ ] Business-calendar grouping: weekly or monthly candles by business week or month; Highcharts `dataGrouping` units and anchor that suit the schedule
- [ ] One shared map for linked charts in data mode (union of dates)
- [ ] plotnine `scale_y_busday`

