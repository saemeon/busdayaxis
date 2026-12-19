"""Every gallery example runs on its own: it imports no helper module of the folder."""

import ast
from pathlib import Path

import pytest

FOLDER = Path(__file__).parents[1] / "examples"
if not FOLDER.is_dir():
    # An sdist built without git metadata has no examples/ folder.
    pytest.skip(f"needs the folder {FOLDER}", allow_module_level=True)
EXAMPLES = sorted(FOLDER.rglob("plot_*.py"))
LOCAL = {p.stem for p in FOLDER.rglob("*.py")}


@pytest.mark.parametrize("script", EXAMPLES, ids=lambda p: p.name)
def test_example_imports_no_local_module(script):
    tree = ast.parse(script.read_text())
    imported = {
        alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    } | {
        node.module.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module
    }
    assert not imported & LOCAL, f"{script.name} imports {imported & LOCAL}"
