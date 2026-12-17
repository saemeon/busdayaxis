"""busdayaxis without Matplotlib: the core and the other adapters still work."""

import subprocess
import sys
import textwrap

import pytest

# A fresh interpreter in which `import matplotlib` fails.
BLOCK = """
import sys
from importlib.abc import MetaPathFinder

class _NoMatplotlib(MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name == "matplotlib" or name.startswith("matplotlib."):
            raise ImportError(f"No module named {name!r} (blocked)")
        return None

sys.meta_path.insert(0, _NoMatplotlib())
"""


def _run(code: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-c", BLOCK + textwrap.dedent(code)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_core_and_adapters_work_without_matplotlib():
    result = _run(
        """
        import sys
        import numpy as np
        import busdayaxis
        from busdayaxis import altair, bokeh, bqplot, dygraphs, echarts, plotly

        bmap = busdayaxis.BusdayMap(bushours=(9, 17))
        fri, mon = bmap.to_busday(
            np.array(["2025-01-10T17:00", "2025-01-13T09:00"], dtype="datetime64[us]")
        )
        assert np.isclose(fri, mon)
        assert plotly.rangebreaks(bmap, "2025-01-06", "2025-01-17")
        assert "matplotlib" not in sys.modules
        print("ok")
        """
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "ok"


@pytest.mark.parametrize(
    "statement", ["busdayaxis.BusdayScale", "from busdayaxis import mark_gaps"]
)
def test_matplotlib_names_say_how_to_install_it(statement):
    code = (
        statement if statement.startswith("from") else f"import busdayaxis\n{statement}"
    )
    result = _run(code)
    assert result.returncode != 0
    assert "pip install 'busdayaxis[matplotlib]'" in result.stderr


def test_unknown_names_still_raise_attribute_error():
    result = _run("import busdayaxis\nbusdayaxis.no_such_name")
    assert "AttributeError" in result.stderr
