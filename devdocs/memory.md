# Memory

Gotchas, quirks and "deliberate, not a bug". Curated: rewrite entries as things change. Under about 100 lines.

- `BusdayScale.__init__` has no `axis` parameter (matplotlib 3.11 deprecates it). `_accept_legacy_axis` still accepts a leading Axis or None, for older matplotlib and for `BusdayScale(ax.xaxis, ...)` calls.
- Give numpy datetimes a unit (`np.datetime64("NaT", "us")`): numpy 2.5 deprecates the generic unit.
- `examples/plot_0_*.py` and `plot_7_under_the_hood.py` save to `../docs/assets/`. Run from `examples/`, they overwrite tracked PNGs.
- mkdocs-gallery 0.10.4: any `subsection_order` recurses without end, so sub-galleries stay alphabetical; example file names must be unique across all sub-galleries; a sub-gallery needs a `README.md`.
- Docs CI pins Python 3.13: `mkdocs-gallery` 0.10.4 uses the removed `ast.Str`, so `mkdocs build` fails on 3.14.
- `data="auto"` takes its snapshot in `set_default_locators_and_formatters`, which Matplotlib calls before `get_transform()` (`Axis._set_scale`, then `_update_transScale`). If that order changes, the axis transform misses the data.
