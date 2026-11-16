# Log

Append-only. Format: `## [YYYY-MM-DD] decision|done|finding|revisit | title`.

## [2026-10-16] finding | Review after v0.3.0
A multi-model review listed 9 bug groups (most reported with a repro, not yet re-checked), 4 design and cleanup points and 5 tooling points. They are the ROADMAP items "Bugs from the 2026-10 review", "Design cleanup" and "Tooling".

## [2026-10-20] finding | v0.3.0 broke the API without warning
v0.3.0 made `keep_midnight_ticks` keyword-only without a `DeprecationWarning`; v0.3.1 restored the positional form, deprecated. With `stage: beta`, an API change keeps the old form working with a warning that names the replacement, and removes it only in a later release.

## [2026-11-16] decision | Migrated to the toolkit conventions
Done with `/project-setup migrate` (toolkit spec §7, §8, §12). Labels: `hub: toolkit`, `kind: library`, `stage: beta`, `naming reference: matplotlib`. New: ROADMAP.md, `devdocs/log.md`, `devdocs/memory.md`, `devdocs/architecture.md`, `.claude/settings.json` with `autoMemoryEnabled: false`, `.python-version` 3.13 (`requires-python >=3.10` stays; owner decision 2026-11-15), `MANIFEST.in` (dev files out of the sdist).
CLAUDE.md stays local only (gitignored since a1e6fd0; owner: busdayaxis does not push CLAUDE.md); `devdocs/` and ROADMAP.md are committed. The local CLAUDE.md is rewritten from 101 to 26 lines; the old text is in `tmp/CLAUDE_2026-11-15.md` (main checkout, ignored). `.gitignore` un-ignores `.python-version` and ignores `tmp/`. Its code map went to `devdocs/architecture.md`, gotchas to `devdocs/memory.md`, "Open points" to ROADMAP.md.
Dropped: the deprecation policy (covered by `stage: beta` and `rules/python.md` Labels; the incident is logged above); "the maintainer commits" and the memory file `user-commits-themselves.md` (global "Commit only when I ask").
Not part of this migration: tooling to spec §9 (one toolkit item for all repos).

## [2026-11-16] done | Tooling baseline
Toolkit item "Tooling baseline".
- prek config from pytemplate (builtin hooks, ruff-pre-commit v0.17.5 with `ruff-check --fix` and `ruff-format`, ty).
- ruff: full library rules; `--fix` only (owner: the rest is fixed by later edits): 145 → 133 errors.
- ty: 0 diagnostics.
- Tests run in copies outside the repo, before (main) and after (branch): 247 passed → 247 passed.
