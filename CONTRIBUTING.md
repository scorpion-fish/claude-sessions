# Contributing to claude-sessions

Thanks for your interest in improving `claude-sessions`! The project is small and
focused, so the contribution flow is lightweight.

## Development setup

```bash
git clone https://github.com/scorpion-fish/claude-sessions.git
cd claude-sessions
python -m venv .venv && source .venv/bin/activate   # optional
pip install -e ".[dev]"   # installs the package + pytest (optional)
```

Requirements: **Python ≥ 3.10**.

> No install is required to run or test. The runtime uses only the standard
> library. You can develop with plain `PYTHONPATH=src`.

## Common commands

| Command                                            | What it does                                  |
| -------------------------------------------------- | --------------------------------------------- |
| `PYTHONPATH=src python -m claude_sessions list`    | Run the `csm list` CLI without installing     |
| `PYTHONPATH=src python -m unittest discover -s tests` | Run all tests (zero deps)                  |
| `pytest`                                           | Run tests (if `pip install -e ".[dev]"` ran)  |
| `python -m claude_sessions`                        | Same as `csm` (entry point)                   |
| `claude-sessions`                                  | The curses TUI (after install)                |

## Project layout

```
src/claude_sessions/   the importable package (pure stdlib)
  env.py               filesystem locations, current-session id, decode
  parse.py             JSONL parsing, title + preview extraction
  sessions.py          discover/get/preview sessions
  trash.py             reversible delete / restore / purge
  cli.py               the `csm` argparse CLI
  tui/app.py           the `claude-sessions` curses TUI
tests/                 unittest specs mirroring src/, plus a cli smoke test
plugin/                the Claude Code plugin (manifest + /sessions command)
docs/                  design spec + implementation plan
```

The **core modules** (`env/parse/sessions/trash`) are intentionally UI-free so
they can be unit-tested with temp directories and reused by both the CLI and the
TUI. Add a feature in core first, then surface it in the CLI/TUI.

## Testing conventions

- New core logic ships with a unit test under `tests/`.
- Tests must not touch the real `~/.claude`. They set the `CSM_CLAUDE_DIR`
  environment variable to a temp directory in `setUp` and clean it up in
  `tearDown`.
- Follow the existing TDD rhythm: write the failing test, implement the minimum,
  watch it pass.

## Commit & pull-request style

- Use [Conventional Commits](https://www.conventionalcommits.org/):
  `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`.
- Keep commits focused; one logical change per commit.
- Open a pull request from a feature branch (not `main`). Ensure the test suite
  passes before requesting review.

## Safety notes for contributors

- Deletion must always go through the trash layer (`src/claude_sessions/trash.py`)
  — never delete a session file directly.
- The current session (`CLAUDE_CODE_SESSION_ID`) must never be deletable.

## Reporting issues

Include: Claude Code version, Python version, OS, the exact command you ran, and
the output (or error). A redacted sample of the relevant `~/.claude/projects/…`
path helps.
