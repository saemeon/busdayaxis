# Memory

Gotchas, quirks and "deliberate, not a bug". Curated: rewrite entries as things change. Under about 100 lines.

- `BusdayScale.__init__` has no `axis` parameter (matplotlib 3.11 deprecates it). `_accept_legacy_axis` still accepts a leading Axis or None, for older matplotlib and for `BusdayScale(ax.xaxis, ...)` calls.
- Give numpy datetimes a unit (`np.datetime64("NaT", "us")`): numpy 2.5 deprecates the generic unit.
- Docs are Sphinx (dirhtml builder, so URLs stay `/api/plotly/`). Pages are MyST Markdown; docstrings and the gallery text are reST. In a MyST page, autodoc directives need an `{eval-rst}` block, else their reST output shows as text without a warning.
- Sphinx-Gallery: a folder needs a `GALLERY_HEADER.rst`; example file names must be unique across all galleries; an example with one code block shows its output above the code. It finds folders one level deep only, so `examples/` is one gallery with one folder per Matplotlib topic (`matplotlib_*`) and per library; its index is the overview of all examples.
- A folder header's title is underlined with `-`, a gallery root's with `=`: the gallery index includes the folder headers, and titles at the root's level split the page, so the sidebar loses the folders.
- Put `# sphinx_gallery_thumbnail_path` inside a code cell: alone between the docstring and a `# %%` cell, it leaves an empty code block.
- `tools/gallery_html.py` writes chart pages next to the gallery images and copies them to the build at `build-finished` (Sphinx copies only images a page shows). The iframe paths assume the dirhtml builder.
- `data="auto"` takes its snapshot in `set_default_locators_and_formatters`, which Matplotlib calls before `get_transform()` (`Axis._set_scale`, then `_update_transScale`). If that order changes, the axis transform misses the data.
