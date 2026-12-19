"""tools/deploy_docs.py keeps the version lists of the documentation branch."""

import json
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

# An sdist built without git metadata has no tools/ folder.
deploy_docs = pytest.importorskip(
    "deploy_docs", reason=f"needs {TOOLS / 'deploy_docs.py'}"
)

# versions.json on the documentation branch, as mike left it.
MIKE = [
    {"version": "dev", "title": "dev", "aliases": []},
    {"version": "0.3.1", "title": "0.3.1", "aliases": ["latest"]},
]


def test_dev_keeps_latest_where_it_is():
    versions = deploy_docs.add_version(json.loads(json.dumps(MIKE)), "dev", False)
    assert versions == MIKE


def test_release_takes_latest_and_sorts_newest_first():
    versions = deploy_docs.add_version(json.loads(json.dumps(MIKE)), "0.10.0", True)
    assert versions == [
        {"version": "dev", "title": "dev", "aliases": []},
        {"version": "0.10.0", "title": "0.10.0", "aliases": ["latest"]},
        {"version": "0.3.1", "title": "0.3.1", "aliases": []},
    ]


def test_switcher_prefers_latest():
    entries = deploy_docs.switcher(MIKE)
    assert entries == [
        {
            "name": "dev",
            "version": "dev",
            "url": "https://saemeon.github.io/busdayaxis/dev/",
        },
        {
            "name": "0.3.1 (latest)",
            "version": "0.3.1",
            "url": "https://saemeon.github.io/busdayaxis/0.3.1/",
            "preferred": True,
        },
    ]


def test_main_writes_folders_and_lists(tmp_path, monkeypatch):
    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text("new")
    target = tmp_path / "branch"
    target.mkdir()
    (target / "versions.json").write_text(json.dumps(MIKE))
    argv = ["deploy_docs.py", "0.4.0", str(site), str(target), "--latest"]
    monkeypatch.setattr(sys, "argv", argv)
    deploy_docs.main()
    assert (target / "0.4.0" / "index.html").read_text() == "new"
    assert (target / "latest" / "index.html").read_text() == "new"
    assert "latest/" in (target / "index.html").read_text()
    assert (target / ".nojekyll").exists()
    versions = json.loads((target / "versions.json").read_text())
    assert [v["version"] for v in versions] == ["dev", "0.4.0", "0.3.1"]
    switcher = json.loads((target / "switcher.json").read_text())
    assert [e.get("preferred", False) for e in switcher] == [False, True, False]
