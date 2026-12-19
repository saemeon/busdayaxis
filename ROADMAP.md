# Roadmap
Matplotlib scale that compresses non-business days and off-hours, with business-day-aware locators.

## In progress
## Todo
- [ ] [Release work](#release-work)
## Review
- [ ] [Neutral core, ticks and plotly adapter](#neutral-core-ticks-and-plotly-adapter) (owner)
## Ideas
- `examples/plotnine/plot_trend_line_plotnine.py` waits on a Matplotlib window when run as a script without `MPLBACKEND=Agg` (the docs build is not affected)
- plotly zoom ticks for Dash: a `relayoutData` callback that calls `tickvals` (documented, not built)
- plotnine `scale_y_busday`: only if a user asks
- Ticks that follow zoom in Highcharts (`xAxis.tickPositioner`, about half a day) or ECharts (a `dataZoom` script per host, about a day): only if a user asks. Altair: not feasible (log 2026-12-18)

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
- [x] `mark_gaps`: the marks follow zoom and pan, and a second call replaces the marks (owner choice (b), built 2026-12-18)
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
- [ ] Leftovers: ~~unused `weights` parameter in the converters and transforms~~ (removed, review nits 2026-12-19); ~~weekday formula `(days + 3) % 7` written out next to `_core._weekday_from_days`~~ (all places use the helper, 2026-12-19); `BusdayLocator` never calls `super().__init__`, so there is no `.tz`

#### Tooling
done when: the subtasks are done, `uv build` gives no warning and CI tests the latest matplotlib
- [x] Docs on Python 3.14: solved by the move to Sphinx-Gallery (2026-12-18); the docs CI job runs on 3.14
- [x] Pin `mkdocs<2`: done (895ca45), then mkdocs was removed with the move to Sphinx
- [x] Remove `[tool.setuptools.dynamic] version` from `pyproject.toml` (895ca45; `uv build` gives no warning)
- [x] CI tests the newest Matplotlib: `uv.lock` bumped to Matplotlib 3.11.2 and numpy 2.5.5 (owner choice (b), 2026-12-18)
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
- [x] CHANGELOG: version heading 0.4.0 (9fe93e9, 2026-12-18)
- [x] Examples instead of features for four dropped ideas (owner choice 2026-12-18): weekly and monthly candles, new data in data mode, linked charts with one map, plotly candlesticks
- [ ] Release 0.4.0: push `dev`, merge PR 5 into `main`, publish the GitHub release `v0.4.0` (it runs `publish.yml` and the docs deploy) (owner)
- Q: Have you reviewed the docs, pushed `dev` and published the release?
  - why: only you push and release
  - options: done | later | drop
  - proposed: done, after the docs review

#### After the release
done when: a plotly release bundles plotly.js 4.3.1 and the item below is built with tests. Owner decisions 2026-12-17 and 2026-12-18 (log).
- [ ] plotly compact breaks: a weekend pattern, a night pattern and the holidays, not one break per night. Start when a plotly release bundles plotly.js 4.3.1 or newer (7.2.0 bundles 4.1.1). Then `rangebreaks` uses them when the installed plotly's plotly.js is new enough; no new parameter. Measured 2026-12-18 (log).
