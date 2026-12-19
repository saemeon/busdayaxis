"""Make the two README images from their gallery examples.

Runs ``examples/matplotlib_weekends_holidays/plot_0_remove_weekend.py`` and
``examples/matplotlib_internals/plot_7_under_the_hood.py`` and saves their figures to
``docs/assets/``. Run it from any folder after one of the two examples changes.

Usage: ``python tools/readme_images.py``
"""

import runpy
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
IMAGES = {
    "matplotlib_weekends_holidays/plot_0_remove_weekend.py": "remove_weekend.png",
    "matplotlib_internals/plot_7_under_the_hood.py": "under_the_hood.png",
}


def main() -> None:
    """Run each example and save its figure as the README image."""
    for script, image in IMAGES.items():
        plt.close("all")
        runpy.run_path(str(ROOT / "examples" / script), run_name="__main__")
        out = ROOT / "docs" / "assets" / image
        plt.savefig(out, dpi=300)
        print(out.relative_to(ROOT))


if __name__ == "__main__":
    main()
