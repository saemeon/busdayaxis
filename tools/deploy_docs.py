"""Put a built docs site into a checkout of the ``documentation`` branch.

The branch holds one folder per version (``dev``, ``0.3.1``, ...), a copy of
the newest release in ``latest/``, ``versions.json`` (the format of mike,
which made the folders up to 0.3.1) and ``switcher.json`` for the version
menu of the pydata theme. The root page redirects to ``latest/``. The script
changes files only; the CI job commits and pushes them.

Usage: ``python tools/deploy_docs.py VERSION SITE TARGET [--latest]``

``SITE`` is the dirhtml build, ``TARGET`` the branch checkout. With
``--latest``, the version also goes to ``latest/`` and becomes the default.
"""

import argparse
import json
import shutil
from pathlib import Path

BASE_URL = "https://saemeon.github.io/busdayaxis/"

REDIRECT = """<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Redirecting</title>
  <noscript><meta http-equiv="refresh" content="1; url=latest/"></noscript>
  <script>
    window.location.replace("latest/" + window.location.search + window.location.hash);
  </script>
</head>
<body>Redirecting to <a href="latest/">latest/</a>...</body>
</html>
"""


def sort_key(entry: dict) -> tuple:
    """Order versions as mike does: dev first, then releases newest first."""
    version = entry["version"]
    if not version[0].isdigit():
        return (0, version)
    numbers = tuple(-int(part) for part in version.split(".") if part.isdigit())
    return (1, numbers)


def add_version(versions: list[dict], version: str, latest: bool) -> list[dict]:
    """Return *versions* with *version* added, and the alias latest moved to it."""
    kept = [v for v in versions if v["version"] != version]
    if latest:
        for v in kept:
            v["aliases"] = [a for a in v["aliases"] if a != "latest"]
    old = next((v for v in versions if v["version"] == version), None)
    aliases = [a for a in (old["aliases"] if old else []) if a != "latest"]
    if latest:
        aliases.append("latest")
    entry = {"version": version, "title": version, "aliases": aliases}
    return sorted([*kept, entry], key=sort_key)


def switcher(versions: list[dict]) -> list[dict]:
    """Return the entries of the pydata theme's ``switcher.json``."""
    entries = []
    for v in versions:
        latest = "latest" in v["aliases"]
        entry = {
            "name": f"{v['title']} (latest)" if latest else v["title"],
            "version": v["version"],
            "url": f"{BASE_URL}{v['version']}/",
        }
        if latest:
            entry["preferred"] = True
        entries.append(entry)
    return entries


def copy_site(site: Path, folder: Path) -> None:
    """Replace *folder* with a copy of *site*."""
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(site, folder)


def main() -> None:
    """Copy the site into the branch checkout and update the version lists."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("version")
    parser.add_argument("site", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--latest", action="store_true")
    args = parser.parse_args()

    copy_site(args.site, args.target / args.version)
    if args.latest:
        copy_site(args.site, args.target / "latest")
        (args.target / "index.html").write_text(REDIRECT)
    path = args.target / "versions.json"
    versions = json.loads(path.read_text()) if path.exists() else []
    versions = add_version(versions, args.version, args.latest)
    path.write_text(json.dumps(versions, indent=2) + "\n")
    entries = switcher(versions)
    (args.target / "switcher.json").write_text(json.dumps(entries, indent=2) + "\n")
    # GitHub Pages would leave out Sphinx's _static folders without this.
    (args.target / ".nojekyll").touch()


if __name__ == "__main__":
    main()
