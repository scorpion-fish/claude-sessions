## Summary

<!-- What does this change do, and why? -->

## Changes

-

## Checklist

- [ ] `PYTHONPATH=src python3 -m unittest discover -s tests` passes
- [ ] New core logic has unit tests under `tests/`
- [ ] No session is deleted outside the trash layer (`src/claude_sessions/trash.py`)
- [ ] The current session (`CLAUDE_CODE_SESSION_ID`) remains undeletable
- [ ] Docs updated (`README.md` / `CHANGELOG.md`) if user-facing
