---
description: List, preview, and delete Claude Code sessions
allowed-tools: Bash
---

Manage Claude Code sessions for the user with the `csm` CLI.

**Prerequisite:** `csm` must be on PATH. If `csm` is missing, stop and tell the
user to install it (`pip install -e .` from the `claude-sessions` repo), then
retry.

## Workflow

1. Run `csm list` and render the result as the numbered table the CLI prints.
   Tell the user the row marked `*` is the **current** session and cannot be
   deleted.

2. Tell the user they can:
   - reply with a **number** to preview that session, or
   - reply with `delete <number>` to delete a session.

3. **Preview** — run `csm show <number>` and show the output.

4. **Delete** — FIRST present exactly two options, **yes** or **no**, and wait
   for the user's explicit choice.
   - Only if the user chooses **yes**: run `csm delete <number> --yes`, then run
     `csm list` again and show the refreshed list. The deleted session must no
     longer appear.
   - If the user chooses **no**: do nothing and re-show the list.

5. **Hard rules:**
   - Never run `csm delete` without an explicit "yes" from the user.
   - Never attempt to delete the current (marked `*`) session.
   - Deletion is reversible — mention `csm restore <id>` after a successful
     delete in case the user changes their mind.
