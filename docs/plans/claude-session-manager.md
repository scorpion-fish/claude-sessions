# Claude Session Manager — Implementation Plan (Python)

> **Status:** Implemented. See `docs/specs/claude-session-manager-design.md` for the design.
> This document records the task breakdown that was followed. An earlier draft
> targeted TypeScript/Node; the project was re-targeted to **Python (standard
> library only)** per requirement, and this plan reflects what was built.

**Goal:** Build `csm` — a Python CLI + curses TUI + Claude Code plugin that
lists, previews, and (reversibly) deletes Claude Code sessions, sharing one
core module.

**Tech stack:** Python ≥ 3.10, standard library only (`argparse`, `json`,
`pathlib`, `shutil`, `datetime`, `curses`, `unittest`). Packaging via
`pyproject.toml` (hatchling, src layout). Zero runtime dependencies.

**Global constraints:** default scope = all projects; trash retention 30 days;
title = first user message; protect `CLAUDE_CODE_SESSION_ID`; deletion is always
reversible (trash + `.meta.json`); tests use a temp `CSM_CLAUDE_DIR`.

---

## File structure (as built)

```
pyproject.toml            packaging + console_scripts (csm, claude-sessions)
conftest.py               puts src/ on sys.path for pytest
src/claude_sessions/
  __init__.py / __main__  package + `python -m claude_sessions`
  env.py                  paths, current-session id, decode
  parse.py                JSONL parse, title + preview
  sessions.py             list / get / preview / find
  trash.py                trash / restore / purge
  cli.py                  `csm` argparse CLI
  tui/app.py              `claude-sessions` curses TUI
tests/                    unittest specs mirroring src + cli/tui smoke
plugin/                   Claude Code plugin (.claude-plugin + /sessions)
```

---

## Tasks (executed in order, TDD)

### Task 1 — Scaffolding + GitHub conventions
Created `pyproject.toml`, `tsconfig`-free configs, `.gitignore` (Python),
`LICENSE` (MIT), `CONTRIBUTING.md`, `CHANGELOG.md`, package skeleton,
`conftest.py`. Verified `import claude_sessions`.

### Task 2 — `core/env.py`
`claude_dir/projects_dir/trash_dir/current_session_id/decode_project_dir`.
Override via `CSM_CLAUDE_DIR`. ✅ 3 tests.

### Task 3 — `core/parse.py`
`parse_line` (corrupt-safe), `_content_to_text` (str + block list),
`extract_title` (first user text, truncated, fallback), `extract_preview`.
✅ 10 tests.

### Task 4 — `core/sessions.py`
`SessionInfo` dataclass; `list_sessions(project=None)` (all projects, newest
first; head-only read for speed); `find_session_path/get_session/preview_session`;
`has_sidecar` detection. ✅ 5 tests.

### Task 5 — `core/trash.py`
`trash_session` (move jsonl + sidecar dir, write `.meta.json`, refuse current),
`restore_session`, `purge_trash(days=30)`. ✅ 8 tests.

### Task 6 — CLI `csm` (`cli.py`)
argparse subcommands `list` (`--project`, `--json`), `show`, `delete`
(`--yes`, current-session guard, `#N`/uuid targets), `restore`, `purge`,
`tui`. ✅ 6 smoke tests (library invocation). Verified read-only `list` against
the real `~/.claude`.

### Task 7 — TUI `claude-sessions` (`tui/app.py`)
`SessionBrowser`: split-pane render (curses) + pure input state machine
(nav / confirm / search). Keys ↑↓/jk, d (y/n), r, /, q. ✅ 6 headless
state-machine tests. (curses render verified manually — needs a real terminal.)

### Task 8 — Claude Code plugin
`plugin/.claude-plugin/plugin.json` + `plugin/commands/sessions.md` driving
`csm` with an explicit yes/no gate.

### Task 9 — README + acceptance
Detailed `README.md`; full suite (38 tests) green; manifest valid JSON; safe
end-to-end demo (temp `CSM_CLAUDE_DIR`, real-format data): list → show → delete
→ row gone → restore → row back. Real `~/.claude` untouched.

---

## How to run / test

```bash
# zero install
PYTHONPATH=src python3 -m claude_sessions list
PYTHONPATH=src python3 -m unittest discover -s tests

# install (puts csm + claude-sessions on PATH, enables plugin)
pip install -e ".[dev]"
csm list
claude-sessions          # TUI
```
