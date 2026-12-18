"""Make the gallery thumbnails of the interactive examples.

Sphinx-Gallery makes thumbnails from Matplotlib figures only. For the plotly,
Bokeh, Altair, bqplot, dygraphs and ECharts examples this script takes a
screenshot of each chart with headless Chrome and writes it to
``docs/assets/thumbs/<example>.png``; each example names its
PNG in a ``# sphinx_gallery_thumbnail_path`` comment. The pyqtgraph
examples are PNGs already (``tools/gallery_html.py``): the script uses them.

Each thumbnail has the shape of the gallery's thumbnail box (10:7). A chart is
usually much wider than high, so the script measures the chart, takes the
screenshot again in a window of 10:7 at the chart's height, trims the white
margin and pads to 10:7. Only charts that fill the page width (``RESPONSIVE``)
draw narrower in that window; the others keep their first screenshot.

Build the docs first
(``sphinx-build -b dirhtml docs docs/_build/dirhtml``), as the charts come from
``docs/generated/gallery``. Run again after an example changes. Needs Google
Chrome and a network connection (the charts load their JavaScript from CDNs).

Usage: ``python tools/snapshot_thumbnails.py [chrome]``
"""

import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
GALLERY = ROOT / "docs" / "generated" / "gallery"
OUT = ROOT / "docs" / "assets" / "thumbs"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
# Sphinx-Gallery's thumbnail box (thumbnail_size 400 x 280), at twice its size.
SIZE = (800, 560)
MARGIN = 8  # white pixels kept around the chart
# Libraries whose charts fill the page width. The charts of the other
# libraries have a fixed width: a narrow window cuts them off.
RESPONSIVE = {"dygraphs", "plotly"}
MIN_WIDTH = 560  # a narrower window cuts off the chart titles


def screenshot(chrome: str, html: Path, width: int, height: int) -> Image.Image:
    """Return a screenshot of the top of *html* in a window of the given size."""
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / "shot.png"
        subprocess.run(
            [
                chrome,
                "--headless",
                "--hide-scrollbars",
                f"--user-data-dir={tmp}/profile",
                f"--window-size={width},{height}",
                "--virtual-time-budget=10000",
                f"--screenshot={png}",
                html.as_uri(),
            ],
            check=True,
            capture_output=True,
        )
        return Image.open(png).convert("RGB")


def trim(image: Image.Image) -> Image.Image:
    """Return *image* without its white margin, but for a few pixels."""
    white = Image.new("RGB", image.size, "white")
    box = ImageChops.difference(image, white).convert("L").point(lambda v: v > 16)
    left, top, right, bottom = box.getbbox() or (0, 0, *image.size)
    return image.crop(
        (
            max(left - MARGIN, 0),
            max(top - MARGIN, 0),
            min(right + MARGIN, image.width),
            min(bottom + MARGIN, image.height),
        )
    )


def to_box(image: Image.Image) -> Image.Image:
    """Return *image* padded with white to the shape of SIZE, then resized to it."""
    ratio = SIZE[0] / SIZE[1]
    width = max(image.width, round(image.height * ratio))
    height = max(image.height, round(image.width / ratio))
    canvas = Image.new("RGB", (width, height), "white")
    canvas.paste(image, ((width - image.width) // 2, (height - image.height) // 2))
    return canvas.resize(SIZE, Image.Resampling.LANCZOS)


def chart(chrome: str, html: Path, responsive: bool) -> Image.Image:
    """Return the chart of *html*, drawn as close to 10:7 as it allows."""
    wide = trim(screenshot(chrome, html, 800, 1200))
    width = max(round(wide.height * SIZE[0] / SIZE[1]), MIN_WIDTH)
    if not responsive or width >= wide.width:
        return wide
    return trim(screenshot(chrome, html, width, 1200))


def main() -> None:
    """Make the thumbnail of the first chart of every interactive example."""
    chrome = sys.argv[1] if len(sys.argv) > 1 else CHROME
    OUT.mkdir(parents=True, exist_ok=True)
    # The gallery folders mirror the example folders.
    for script in sorted((ROOT / "examples").rglob("plot_*.py")):
        if "sphinx_gallery_thumbnail_path" not in script.read_text():
            continue  # a Matplotlib example: the gallery makes its thumbnail
        parent = script.parent.relative_to(ROOT / "examples")
        image = GALLERY / parent / "images" / f"sphx_glr_{script.stem}_001"
        html, picture = image.with_suffix(".html"), image.with_suffix(".png")
        if picture.exists():
            thumb = trim(Image.open(picture).convert("RGB"))
        elif html.exists():
            thumb = chart(chrome, html, parent.name in RESPONSIVE)
        else:
            sys.exit(f"{html} is missing: build the docs first.")
        png = OUT / f"{script.stem}.png"
        to_box(thumb).save(png)
        print(png.relative_to(ROOT))


if __name__ == "__main__":
    main()
