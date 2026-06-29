# Claude Session Manager (`csm`) — Design Spec

**Date:** 2026-06-29
**Status:** Implemented (Python, standard library only)

## Problem

Claude Code CLI creates a new session by default and stores them on disk. Over
time they accumulate (17+ found across projects at design time). There is no
built-in way to **list, preview, and delete** sessions from inside `claude`. We
need to view sessions, delete the ones we don't want to keep, and have the list
reflect current state after deletion.

## Constraint (decisive)

A Claude Code plugin can only extend Claude with **slash commands, subagents,
hooks, and MCP servers**. None of these can render a custom full-screen,
split-pane interactive picker inside the REPL (left list + right preview pane +
arrow keys + single-key `D`). The built-in `/plugin` picker is native code, not
extensible.

**Therefore:** the *functionality* is delivered as a plugin (conversational
`/sessions`) AND the *exact graphical UX* is delivered as a standalone TUI. Both
share one core library so deletion logic is identical.

## Goals

1. Inside `claude`: `/sessions` lists sessions, preview a selected one, delete with yes/no confirm.
2. In the terminal: `claude-sessions` TUI — left list + right preview, arrow keys, `D` to delete with y/n.
3. Deletion is reversible (trash), protects the running session, confirms each time.
4. After deletion, the list only shows sessions that still exist.

## Confirmed defaults

- **Scope:** list **all projects** by default; `--project <dir>` to restrict.
- **Trash retention:** **30 days**, then auto-purge.
- **Title:** first `type:user` message text, truncated (~60 chars); fallback `<无标题>`.

## Ground-truth facts (verified on this machine)

- Sessions live at `~/.claude/projects/<encoded-project-path>/<session-uuid>.jsonl`.
  Example: `~/.claude/projects/-home-me-code-myapp/abc123de-….jsonl`.
- Each line is one JSON record; relevant `type` values: `user`, `assistant`,
  `mode`, `permission-mode`, `last-prompt`, `summary` (may be absent — do not
  rely on it). `message.content` is either a string or a list of content blocks.
- A session may have a sidecar dir `<uuid>/subagents/agent-*.jsonl`. **Fully
  deleting a session = remove the `.jsonl` AND the same-named dir.**
- File mtime = last activity; file size available.
- `CLAUDE_CODE_SESSION_ID` env var holds the current session's uuid (verified
  present) → reliable way to protect the running session.

## Architecture — one core, two front-ends

```
                  ┌─────────────────────────────────┐
                  │  core (pure Python stdlib)       │
                  │  discover / parse / title /      │
                  │  preview / trash / restore       │
                  └────────────────┬────────────────┘
                                   │ shared logic
                ┌──────────────────┴──────────────────┐
                ▼                                      ▼
   ┌─────────────────────┐                ┌──────────────────────┐
   │ CLI  `csm`           │                │ TUI  `claude-sessions`│
   │ argparse: list/show/ │◄──plugin─────  │ curses split-pane     │
   │ delete/restore/purge │                │ ↑↓ Enter D / q        │
   └──────────┬───────────┘                └──────────────────────┘
              │
   ┌──────────▼─────────────────────────────────────┐
   │  Claude Code plugin  /sessions (conversational) │
   │  commands/sessions.md → Claude calls `csm` CLI  │
   └────────────────────────────────────────────────┘
```

**Key design choices:**
- **Language: Python (≥3.10), standard library only** — zero runtime
  dependencies. Chosen per the project requirement to prefer Python/shell and to
  run without any `pip install`.
- Plugin works by calling the bundled `csm` CLI, not by parsing JSONL in the
  model — deterministic and reliable.
- TUI built with the stdlib **`curses`** module (not Textual) to stay
  dependency-free.
- Packaging via `pyproject.toml` (hatchling, src layout); `pip install -e .`
  puts `csm` and `claude-sessions` on PATH.

## Module map (as implemented)

| Module                          | Responsibility                                             |
| ------------------------------- | ---------------------------------------------------------- |
| `claude_sessions/env.py`        | paths, current-session id, project-dir decode              |
| `claude_sessions/parse.py`      | JSONL line parse, title + preview extraction               |
| `claude_sessions/sessions.py`   | `list_sessions`, `get_session`, `preview_session`, `find_session_path` |
| `claude_sessions/trash.py`      | `trash_session`, `restore_session`, `purge_trash`          |
| `claude_sessions/cli.py`        | `csm` argparse CLI                                         |
| `claude_sessions/tui/app.py`    | `claude-sessions` curses TUI (`SessionBrowser`)            |
| `plugin/commands/sessions.md`   | `/sessions` slash command                                  |

## Session data model

| field           | source                                                          |
| --------------- | --------------------------------------------------------------- |
| id              | filename `<uuid>`                                               |
| project         | parent dir name (encoded)                                       |
| project_decoded | decoded path (`-home-me-code-myapp` → `/home/me/code/myapp`)     |
| jsonl_path      | absolute path to the `.jsonl`                                   |
| last_active     | file mtime (UTC)                                                |
| size_bytes      | file size                                                       |
| title           | first `user` `message.content` text, ~60 chars                  |
| is_current      | `id == CLAUDE_CODE_SESSION_ID`                                  |
| has_sidecar     | a same-named directory exists                                   |

## Deletion safety (reversible trash)

- Delete = `shutil.move` of `<uuid>.jsonl` + same-named dir into
  `~/.claude/.session-trash/<project>/`, plus a `<uuid>.meta.json` sidecar
  recording original paths + trashed-at time.
- **Protect running session:** if `id == CLAUDE_CODE_SESSION_ID`, refuse. In the
  TUI (no env), the current entry is marked and `D` on it is rejected.
- **Confirm each deletion:** CLI prints `Delete "<title>"? [y/N]`; TUI shows
  `Delete "<title>"? [y/n]`. (`--yes` skips the CLI prompt.)
- **Restore:** `csm restore <id>` moves it back.
- **Purge:** `csm purge --days 30` permanently deletes trash older than N days.
- The list always scans real files, so deleted sessions disappear automatically.

## TUI (`claude-sessions`)

Split pane: left = session list (time, title, `*` for current); right = live
preview of the highlighted entry. Keys: `↑↓`/`jk` move, `d` delete (prompts
`y/n`), `r` refresh, `/` search-filter, `q`/`Esc` quit. The input state machine
is pure (no curses) so it is unit-tested headlessly; only rendering touches
curses.

## Testing

- `unittest` (stdlib), runnable with zero installs via
  `PYTHONPATH=src python3 -m unittest discover -s tests`. Also pytest-compatible.
- Tests point `CSM_CLAUDE_DIR` at a temp dir; they never touch the real
  `~/.claude`.
- Coverage: parse (title/preview/edge cases), sessions (list/sort/current/sidecar),
  trash (move/restore/purge/current-guard/missing), CLI (list/show/delete/restore/purge smoke),
  TUI (navigation/delete-confirm/search/quit/current-protection). 38 tests.
