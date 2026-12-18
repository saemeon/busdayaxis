"""Make the gallery thumbnails of the interactive examples.

Sphinx-Gallery makes thumbnails from Matplotlib figures only. For the plotly,
Bokeh, Altair, bqplot, dygraphs and ECharts examples this script takes a
screenshot of each chart with headless Chrome and writes it to
``docs/assets/thumbs/<example>.png``; each example names its
PNG in a ``# sphinx_gallery_thumbnail_path`` comment. The pyqtgraph
examples are PNGs already (``tools/gallery_html.py``): the script copies them.

Build the docs first
(``sphinx-build -b dirhtml docs docs/_build/dirhtml``), as the charts come from
``docs/generated/gallery``. Run again after an example changes. Needs Google
Chrome and a network connection (the charts load their JavaScript from CDNs).

Usage: ``python tools/snapshot_thumbnails.py [chrome]``
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GALLERY = ROOT / "docs" / "generated" / "gallery"
OUT = ROOT / "docs" / "assets" / "thumbs"
# The gallery folders mirror the example folders.
FOLDERS = ["libraries", "use_cases"]
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def snapshot(chrome: str, html: Path, png: Path) -> None:
    """Write a screenshot of the top of *html* to *png*."""
    png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(
            [
                chrome,
                "--headless",
                "--hide-scrollbars",
                f"--user-data-dir={profile}",
                "--window-size=800,560",
                "--virtual-time-budget=10000",
                f"--screenshot={png}",
                html.as_uri(),
            ],
            check=True,
            capture_output=True,
        )


def main() -> None:
    """Take a screenshot of the first chart of every interactive example."""
    chrome = sys.argv[1] if len(sys.argv) > 1 else CHROME
    for folder in FOLDERS:
        for script in sorted((ROOT / "examples" / folder).rglob("plot_*.py")):
            if "sphinx_gallery_thumbnail_path" not in script.read_text():
                continue  # a Matplotlib example: the gallery makes its thumbnail
            parent = script.parent.relative_to(ROOT / "examples")
            image = GALLERY / parent / "images" / f"sphx_glr_{script.stem}_001"
            html, picture = image.with_suffix(".html"), image.with_suffix(".png")
            png = OUT / f"{script.stem}.png"
            if picture.exists():
                shutil.copyfile(picture, png)
            elif html.exists():
                snapshot(chrome, html, png)
            else:
                sys.exit(f"{html} is missing: build the docs first.")
            print(png.relative_to(ROOT))


if __name__ == "__main__":
    main()
