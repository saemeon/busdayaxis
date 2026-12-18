# Memory

Gotchas, quirks and "deliberate, not a bug". Curated: rewrite entries as things change. Under about 100 lines.

- `BusdayScale.__init__` has no `axis` parameter (matplotlib 3.11 deprecates it). `_accept_legacy_axis` still accepts a leading Axis or None, for older matplotlib and for `BusdayScale(ax.xaxis, ...)` calls.
- Give numpy datetimes a unit (`np.datetime64("NaT", "us")`): numpy 2.5 deprecates the generic unit.
- `examples/plot_0_*.py` and `plot_7_under_the_hood.py` save to `../docs/assets/`. Run from `examples/`, they overwrite tracked PNGs.
- Docs are Sphinx (dirhtml builder, so URLs stay `/api/plotly/`). Pages are MyST Markdown; docstrings and the gallery text are reST. In a MyST page, autodoc directives need an `{eval-rst}` block, else their reST output shows as text without a warning.
- Sphinx-Gallery: a sub-gallery needs a `GALLERY_HEADER.rst`; example file names must be unique across all sub-galleries; an example with one code block shows its output above the code.
- `tools/gallery_html.py` writes chart pages next to the gallery images and copies them to the build at `build-finished` (Sphinx copies only images a page shows). The iframe paths assume the dirhtml builder.
- `data="auto"` takes its snapshot in `set_default_locators_and_formatters`, which Matplotlib calls before `get_transform()` (`Axis._set_scale`, then `_update_transScale`). If that order changes, the axis transform misses the data.
