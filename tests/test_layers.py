"""The adapters build on the core only, never on each other."""

import ast
from pathlib import Path

import pytest

PACKAGE = Path(__file__).parents[1] / "src" / "busdayaxis"
ADAPTERS = sorted(p.stem for p in PACKAGE.glob("*.py") if not p.stem.startswith("_"))


def _imported_adapters(source: str) -> set[str]:
    """Return the adapters a module's code imports (docstrings do not count)."""
    found = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
        elif isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        else:
            continue
        for name in names:
            parts = name.split(".")
            if parts[0] == "busdayaxis" and len(parts) > 1 and parts[1] in ADAPTERS:
                found.add(parts[1])
    return found


def test_finds_an_import_between_adapters():
    assert _imported_adapters("from busdayaxis.plotly import _view") == {"plotly"}
    assert _imported_adapters("from busdayaxis import bokeh") == {"bokeh"}
    assert _imported_adapters('"""from busdayaxis.plotly import x"""') == set()


@pytest.mark.parametrize("adapter", ADAPTERS)
def test_adapter_imports_no_other_adapter(adapter):
    source = (PACKAGE / f"{adapter}.py").read_text()
    assert _imported_adapters(source) <= {adapter}
