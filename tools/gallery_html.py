"""Embed interactive charts in the Sphinx-Gallery pages.

A Sphinx extension (``docs/conf.py`` lists it in ``extensions``) and the
gallery's image scraper ``gallery_html.scraper``.

The scraper takes the chart that ends a code block, as a notebook shows it:
a plotly figure, a Bokeh layout, an Altair chart, a dygraphs chart, a
Jupyter widget (bqplot), a pyecharts chart, an ``HTMLPage`` (the dygraphs
pages), or an ``IPython.display.HTML`` page (a plotly page with a script).
It writes the chart to a standalone HTML file next to the gallery images and
embeds the file in an iframe. A pyqtgraph widget (a Qt window, not HTML)
becomes a PNG image instead; ``docs/conf.py`` draws Qt offscreen.

Sphinx copies only the images that a page shows, so the extension copies the
HTML files to the build when the build ends.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

# pyecharts' default host for the ECharts script had an expired certificate
# (2026-12-17); jsDelivr serves the same ECharts 6 build.
ECHARTS_HOST = "https://cdn.jsdelivr.net/npm/echarts@6/dist/"

# The dirhtml builder puts each example page in its own folder, one level
# below the gallery's images folder.
# bqplot takes its colours from JupyterLab's theme variables; a page outside
# JupyterLab has none, and the plot area turns black. JupyterLab's light theme.
JUPYTER_THEME = """<style>:root {
  --jp-layout-color0: white;
  --jp-layout-color1: white;
  --jp-layout-color2: #eeeeee;
  --jp-content-font-color1: rgba(0, 0, 0, 0.87);
  --jp-content-font-color2: rgba(0, 0, 0, 0.54);
  --jp-border-color0: #bdbdbd;
  --jp-border-color1: #e0e0e0;
  --jp-border-width: 1px;
}</style>
"""

# An iframe of the chart's own height, when the chart knows it.
IFRAME_FIXED = (
    '<iframe src="../{src}" width="100%" height="{height}" style="border: none">'
    "</iframe>"
)

# Else the iframe starts small and grows to its content once the chart has drawn.
IFRAME = (
    '<iframe src="../{src}" width="100%" height="300" style="border: none" '
    'onload="const f = this; new ResizeObserver(() => f.style.height = '
    "f.contentDocument.documentElement.scrollHeight + 'px')"
    '.observe(f.contentDocument.body)"></iframe>'
)

RAW = "\n.. raw:: html\n\n    {}\n\n"


def to_html(chart: object) -> tuple[str, int | None] | None:
    """Return a standalone HTML page for *chart* and its height in pixels.

    The height is None if the chart does not know it; None for no chart.
    """
    if type(chart).__name__ == "HTMLPage":
        return chart.html, None  # type: ignore[attr-defined]
    package = type(chart).__module__.split(".")[0]
    if package == "IPython" and type(chart).__name__ == "HTML":
        page = str(chart.data)  # type: ignore[attr-defined]
        # A plotly page grows without end in an iframe that grows to its
        # content (see below): use the figure's height.
        found = re.search(r'"layout":\{.*?"height":(\d+)', page)
        return page, int(found.group(1)) + 20 if found else None
    if package == "plotly" and hasattr(chart, "to_html"):
        # plotly adds a hidden SVG for text sizes that grows with the page, so
        # an iframe that grows to its content grows without end.
        height = (chart.layout.height or 450) + 20  # type: ignore[attr-defined]
        html = chart.to_html(include_plotlyjs="cdn", full_html=True)  # type: ignore[attr-defined]
        return html, height
    if package == "bokeh":
        from bokeh.embed import file_html
        from bokeh.models import LayoutDOM
        from bokeh.resources import CDN

        if isinstance(chart, LayoutDOM):
            return file_html(chart, CDN), None
    if package == "pyecharts" and hasattr(chart, "render_embed"):
        chart.js_host = ECHARTS_HOST  # type: ignore[attr-defined]
        height = int(str(chart.height).removesuffix("px")) + 20  # type: ignore[attr-defined]
        return chart.render_embed(), height  # type: ignore[attr-defined]
    if package == "dygraphs" and hasattr(chart, "to_html"):
        # to_html draws 400 px high unless told: use Dygraph(..., height=...).
        height = getattr(chart, "_height", None) or 400
        return chart.to_html(height=height), None  # type: ignore[attr-defined]
    if package == "altair" and hasattr(chart, "to_html"):
        return chart.to_html(), None  # type: ignore[attr-defined]
    if package in ("bqplot", "ipywidgets"):
        import io

        from ipywidgets import Widget
        from ipywidgets.embed import embed_minimal_html

        if isinstance(chart, Widget):
            # The widget state, without a kernel: Python callbacks do not run.
            page = io.StringIO()
            embed_minimal_html(page, views=[chart], title="bqplot")
            html = page.getvalue().replace("</head>", JUPYTER_THEME + "</head>", 1)
            return html, None
    return None


def is_pyqtgraph(chart: object) -> bool:
    """Return True if *chart* is a pyqtgraph widget with a scene to export."""
    package = type(chart).__module__.split(".")[0]
    return package == "pyqtgraph" and hasattr(chart, "scene")


def to_png(chart: Any, path: Path) -> None:
    """Write the pyqtgraph widget *chart* to *path*, at twice its size."""
    from pyqtgraph import exporters
    from pyqtgraph.Qt import QtWidgets

    # Let the layout settle (axis labels set while drawing move the plots).
    for _ in range(3):
        QtWidgets.QApplication.processEvents()
    exporter = exporters.ImageExporter(chart.scene())
    exporter.parameters()["width"] = 2 * int(chart.width())
    exporter.export(str(path))


# The charts shown so far, per example: a chart that ends two code blocks
# shows once. Keep the charts themselves, not their ids, which Python reuses.
_shown: dict[str, list[object]] = {}


def scraper(block: Any, block_vars: dict[str, Any], gallery_conf: Any) -> str:
    """Return the reST that shows the chart that ends *block*."""
    from sphinx_gallery.scrapers import figure_rst

    chart = block_vars["example_globals"].get("___")
    charts = _shown.setdefault(block_vars["src_file"], [])
    if chart is None or any(chart is c for c in charts):
        return ""
    if is_pyqtgraph(chart):
        charts.append(chart)
        path = Path(next(block_vars["image_path_iterator"]))
        to_png(chart, path)
        return figure_rst([str(path)], gallery_conf["src_dir"])
    page = to_html(chart)
    if page is None:
        return ""
    html, height = page
    charts.append(chart)
    images = Path(block_vars["image_path_iterator"].image_path).parent
    stem = Path(block_vars["src_file"]).stem
    path = images / f"sphx_glr_{stem}_{len(charts):03d}.html"
    path.write_text(html, encoding="utf-8")
    src = f"images/{path.name}"
    if height is None:
        return RAW.format(IFRAME.format(src=src))
    return RAW.format(IFRAME_FIXED.format(src=src, height=height))


def copy_pages(app: Any, exception: Exception | None) -> None:
    """Copy the chart pages of the gallery to the build."""
    if exception is not None:
        return
    source = Path(app.srcdir)
    galleries = app.config.sphinx_gallery_conf["gallery_dirs"]
    if isinstance(galleries, str):
        galleries = [galleries]
    for gallery in galleries:
        for page in (source / gallery).rglob("images/sphx_glr_*.html"):
            target = Path(app.outdir) / page.relative_to(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(page, target)


def setup(app: Any) -> dict[str, Any]:
    """Register the copy of the chart pages with Sphinx."""
    app.connect("build-finished", copy_pages)
    return {"parallel_read_safe": True}
