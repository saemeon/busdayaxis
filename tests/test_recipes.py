"""The code of docs/recipes.md runs, and its results are what the text says."""

import os
import re
from pathlib import Path

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
for package in ["plotly", "bokeh", "altair", "bqplot", "pyqtgraph"]:
    pytest.importorskip(package)

PAGE = Path(__file__).parents[1] / "docs" / "recipes.md"
if not PAGE.is_file():
    # An sdist built without git metadata has no docs/ folder.
    pytest.skip(f"needs {PAGE}", allow_module_level=True)


@pytest.fixture(scope="module")
def ns():
    import pyqtgraph as pg

    pg.mkQApp()
    blocks = re.findall(r"```python\n(.*?)```", PAGE.read_text(), re.S)
    namespace: dict = {}
    for block in blocks:
        exec(compile(block, str(PAGE), "exec"), namespace)
    return namespace


def test_hover_texts_are_the_dates(ns):
    dates = ns["dates"]
    want = list(dates.strftime("%a %d %b %H:%M"))
    assert list(ns["fig"].data[0].customdata) == want
    assert list(ns["points"].names) == want


def test_positions_back_to_dates(ns):
    dates, start, end = ns["dates"], ns["start"], ns["end"]
    assert start == dates[3]
    assert end == dates[20]
    assert ns["in_selection"].sum() == 18


def test_gaps_are_the_session_closes(ns):
    # Mon 6 to Fri 10 Jan 2025, 09:00-17:00: a close at 17:00 each day but
    # the last, whose data ends at 16:30.
    want = [f"2025-01-{d:02d}T17:00" for d in (6, 7, 8, 9)]
    np.testing.assert_array_equal(ns["gaps"], np.array(want, dtype="datetime64[us]"))
    assert len(ns["fig"].layout.shapes) == 4
    assert len(ns["marked"].layer) == 2


def test_pyqtgraph_readout_shows_a_date(ns):
    from pyqtgraph.Qt import QtCore

    ns["plot"].resize(700, 300)
    ns["show_date"](QtCore.QPointF(200, 100))
    assert re.fullmatch(r"\w{3} \d\d Jan \d\d:\d\d", ns["readout"].toPlainText())
