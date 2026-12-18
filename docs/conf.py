"""Sphinx configuration of the busdayaxis documentation.

Build with ``sphinx-build -W -b dirhtml docs docs/_build/dirhtml``. The
dirhtml builder keeps the URLs of the old mkdocs site (``/api/plotly/``).
"""

import os
import sys
from pathlib import Path

import busdayaxis

DOCS = Path(__file__).parent
# tools/gallery_html.py is both a Sphinx extension and the gallery scraper.
sys.path.insert(0, str(DOCS.parent / "tools"))
# The pyqtgraph examples draw Qt windows: no screen needed, none opens.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

project = "busdayaxis"
author = "Simon Niederberger"
copyright = "2026, Simon Niederberger"
release = busdayaxis.__version__
version = ".".join(release.split(".")[:3])

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.mathjax",
    "numpydoc",
    "myst_parser",
    "sphinx_gallery.gen_gallery",
    "sphinx_copybutton",
    "gallery_html",
]

exclude_patterns = ["_build", "generated/gallery/**/*.ipynb"]
# Single backticks in docstrings and gallery text are code, as in Markdown.
default_role = "py:obj"

# Pages
myst_enable_extensions = ["dollarmath"]
myst_heading_anchors = 3

# API pages
autodoc_member_order = "bysource"
autodoc_typehints = "none"
numpydoc_show_class_members = False
numpydoc_class_members_toctree = False

# Gallery
sphinx_gallery_conf = {
    # One gallery per library. Sphinx-Gallery finds folders one level deep
    # only, so Matplotlib's topic folders need a gallery of their own;
    # docs/examples.md lists the galleries.
    "examples_dirs": [
        "../examples/matplotlib",
        "../examples/plotly",
        "../examples/altair",
        "../examples/bokeh",
        "../examples/bqplot",
        "../examples/dygraphs",
        "../examples/echarts",
        "../examples/plotnine",
        "../examples/pyqtgraph",
    ],
    "gallery_dirs": [
        "generated/gallery/matplotlib",
        "generated/gallery/plotly",
        "generated/gallery/altair",
        "generated/gallery/bokeh",
        "generated/gallery/bqplot",
        "generated/gallery/dygraphs",
        "generated/gallery/echarts",
        "generated/gallery/plotnine",
        "generated/gallery/pyqtgraph",
    ],
    "subsection_order": [
        "../examples/matplotlib/weekends_holidays",
        "../examples/matplotlib/business_hours",
        "../examples/matplotlib/ticks",
        "../examples/matplotlib/data_gaps",
        "../examples/matplotlib/chart_types",
        "../examples/matplotlib/financial",
        "../examples/matplotlib/other_libraries",
        "../examples/matplotlib/internals",
    ],
    "within_subsection_order": "FileNameSortKey",
    "filename_pattern": "/plot_",
    # Helper modules of the examples start with an underscore.
    "ignore_pattern": r"__init__\.py|(^|/)_",
    # plotly, Bokeh, Altair, dygraphs, bqplot and ECharts charts go into
    # iframes, pyqtgraph windows into PNGs (tools/gallery_html.py).
    "image_scrapers": ("matplotlib", "gallery_html.scraper"),
    "capture_repr": (),
    "remove_config_comments": True,
    "download_all_examples": False,
    "show_memory": False,
    "write_computation_times": False,
}

# Theme
html_theme = "pydata_sphinx_theme"
html_title = "busdayaxis"
html_baseurl = "https://saemeon.github.io/busdayaxis/"
html_show_sourcelink = False
html_theme_options = {
    "github_url": "https://github.com/saemeon/busdayaxis",
    "navbar_align": "left",
    "secondary_sidebar_items": ["page-toc"],
    "show_toc_level": 2,
    "navigation_with_keys": False,
    # One folder per version on the documentation branch; the deploy script
    # writes switcher.json at its root (tools/deploy_docs.py).
    "switcher": {
        "json_url": "https://saemeon.github.io/busdayaxis/switcher.json",
        "version_match": os.environ.get("DOCS_VERSION", "dev"),
    },
    "navbar_end": ["version-switcher", "theme-switcher", "navbar-icon-links"],
    "check_switcher": False,
}
