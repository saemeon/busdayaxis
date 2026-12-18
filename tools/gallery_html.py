"""Embed interactive charts in the mkdocs-gallery pages.

Used twice by ``mkdocs.yml``: as a mkdocs hook, which puts this folder on the
import path, and as the gallery's image scraper ``gallery_html``.

The scraper takes the chart that ends a code block, as a notebook shows it:
a plotly figure, a Bokeh layout, an Altair chart, a dygraphs chart, a
Jupyter widget (bqplot), a pyecharts chart, an ``HTMLPage`` (the dygraphs
pages), or an ``IPython.display.HTML`` page (a plotly page with a script).
It writes the chart to a standalone HTML file next to the gallery images and
embeds the file in an iframe. A pyqtgraph widget (a Qt
window, not HTML) becomes a PNG image instead; the build draws Qt offscreen.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import Any

from mkdocs.plugins import event_priority

#: Types whose repr the gallery must not print under the chart.
REPR_TYPES = (
    "plotly|bokeh|altair|dygraphs|bqplot|ipywidgets|pyecharts|HTMLPage"
    "|GraphicsLayoutWidget|IPython"
)

# pyecharts' default host for the ECharts script had an expired certificate
# (2026-12-17); jsDelivr serves the same ECharts 6 build.
ECHARTS_HOST = "https://cdn.jsdelivr.net/npm/echarts@6/dist/"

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

# A PNG of a Qt window, drawn at twice its size for sharp text.
IMG = '<img src="../{src}" width="{width}" alt="pyqtgraph window">'


@event_priority(100)
def on_config(config: Any) -> None:
    """Make this module importable before the gallery plugin loads its scrapers."""
    folder = str(Path(__file__).parent)
    if folder not in sys.path:
        sys.path.insert(0, folder)
    # The pyqtgraph examples draw Qt windows: no screen needed, none opens.
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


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
            return page.getvalue(), None
    return None


def is_pyqtgraph(chart: object) -> bool:
    """Return True if *chart* is a pyqtgraph widget with a scene to export."""
    package = type(chart).__module__.split(".")[0]
    return package == "pyqtgraph" and hasattr(chart, "scene")


def to_png(chart: Any, path: Path) -> int:
    """Write the pyqtgraph widget *chart* to *path*; return its width in pixels."""
    from pyqtgraph import exporters
    from pyqtgraph.Qt import QtWidgets

    # Let the layout settle (axis labels set while drawing move the plots).
    for _ in range(3):
        QtWidgets.QApplication.processEvents()
    width = int(chart.width())
    exporter = exporters.ImageExporter(chart.scene())
    exporter.parameters()["width"] = 2 * width
    exporter.export(str(path))
    return width


def gallery_html(block: tuple, script: Any, **kwargs: Any) -> str:
    """Write the chart that ends *block* to an HTML file and return its iframe."""
    chart = script.run_vars.example_globals.get("___")
    # Keep the charts themselves, not their ids, which Python reuses.
    shown = script.gallery_conf.setdefault("_gallery_html_shown", {})
    charts = shown.setdefault(str(script.src_py_file), [])
    if any(chart is c for c in charts):
        return ""
    images = script.gallery.generated_dir / "images"
    stem = Path(script.src_py_file).stem
    if is_pyqtgraph(chart):
        charts.append(chart)
        images.mkdir(parents=True, exist_ok=True)
        path = images / f"mkd_glr_{stem}_{len(charts):03d}.png"
        width = to_png(chart, path)
        src = path.relative_to(script.gallery.generated_dir).as_posix()
        return IMG.format(src=src, width=width)
    page = to_html(chart)
    if page is None:
        return ""
    html, height = page
    charts.append(chart)
    images.mkdir(parents=True, exist_ok=True)
    path = images / f"mkd_glr_{stem}_{len(charts):03d}.html"
    path.write_text(html, encoding="utf-8")
    src = path.relative_to(script.gallery.generated_dir).as_posix()
    if height is None:
        return IFRAME.format(src=src)
    return IFRAME_FIXED.format(src=src, height=height)


def _get_sg_image_scraper() -> Any:
    """Return the scraper; mkdocs-gallery calls this to load it by name."""
    return gallery_html
