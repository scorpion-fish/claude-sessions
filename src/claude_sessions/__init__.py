"""Claude Sessions — list, preview, and reversibly delete Claude Code sessions.

This package is split into:

* ``env``       — filesystem locations and environment-derived values
* ``parse``     — JSONL line parsing + title/preview extraction
* ``sessions``  — discovery and inspection of sessions
* ``trash``     — reversible deletion (trash / restore / purge)
* ``cli``       — the ``csm`` command-line interface (argparse)
* ``tui.app``   — the ``claude-sessions`` curses TUI

Everything here depends only on the Python standard library.
"""

__version__ = "0.1.0"
