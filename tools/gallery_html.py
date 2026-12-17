"""Embed interactive charts in the mkdocs-gallery pages.

Used twice by ``mkdocs.yml``: as a mkdocs hook, which puts this folder on the
import path, and as the gallery's image scraper ``gallery_html``.

The scraper takes the chart that ends a code block, as a notebook shows it:
a plotly figure, a Bokeh layout, an Altair chart, a dygraphs chart, a
pyecharts chart, or an ``HTMLPage``. It writes the chart to a standalone HTML
file next to the gallery images and embeds the file in an iframe.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from mkdocs.plugins import event_priority

#: Types whose repr the gallery must not print under the chart.
REPR_TYPES = "plotly|bokeh|altair|dygraphs|pyecharts|HTMLPage"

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


@event_priority(100)
def on_config(config: Any) -> None:  # noqa: ANN401
    """Make this module importable before the gallery plugin loads its scrapers."""
    folder = str(Path(__file__).parent)
    if folder not in sys.path:
        sys.path.insert(0, folder)


def to_html(chart: object) -> tuple[str, int | None] | None:
    """Return a standalone HTML page for *chart* and its height in pixels.

    The height is None if the chart does not know it; None for no chart.
    """
    if type(chart).__name__ == "HTMLPage":
        return chart.html, None  # type: ignore[attr-defined]
    package = type(chart).__module__.split(".")[0]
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
    if package in ("altair", "dygraphs") and hasattr(chart, "to_html"):
        return chart.to_html(), None  # type: ignore[attr-defined]
    return None


def gallery_html(block: tuple, script: Any, **kwargs: Any) -> str:  # noqa: ANN401
    """Write the chart that ends *block* to an HTML file and return its iframe."""
    chart = script.run_vars.example_globals.get("___")
    # Keep the charts themselves, not their ids, which Python reuses.
    shown = script.gallery_conf.setdefault("_gallery_html_shown", {})
    charts = shown.setdefault(str(script.src_py_file), [])
    if any(chart is c for c in charts):
        return ""
    page = to_html(chart)
    if page is None:
        return ""
    html, height = page
    charts.append(chart)
    images = script.gallery.generated_dir / "images"
    images.mkdir(parents=True, exist_ok=True)
    stem = Path(script.src_py_file).stem
    path = images / f"mkd_glr_{stem}_{len(charts):03d}.html"
    path.write_text(html, encoding="utf-8")
    src = path.relative_to(script.gallery.generated_dir).as_posix()
    if height is None:
        return IFRAME.format(src=src)
    return IFRAME_FIXED.format(src=src, height=height)


def _get_sg_image_scraper() -> Any:  # noqa: ANN401
    """Return the scraper; mkdocs-gallery calls this to load it by name."""
    return gallery_html
