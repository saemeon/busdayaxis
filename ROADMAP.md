# Roadmap
Matplotlib scale that compresses non-business days and off-hours, with business-day-aware locators.

## In progress
## Todo
- Before the next release: review the CHANGELOG entries that the adapter branches added (seaborn.objects, bqplot, pyqtgraph, ECharts, Highcharts, dashboards), and add the ones not there yet: Matplotlib is an extra (`busdayaxis[matplotlib]`), `busdayaxis.seaborn.Busday`, `bqplot.axis_ticks` renamed `axis`, the default ticks of the scale are now `BusdayAutoLocator` and `BusdayConciseFormatter` (every figure's ticks change). Owner: reminder asked for 2026-12-17.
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
