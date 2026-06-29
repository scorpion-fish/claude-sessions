"""Filesystem locations and environment-derived values used across the package.

All path helpers read ``CSM_CLAUDE_DIR`` when set, so tests can point the whole
package at a throwaway directory instead of touching the real ``~/.claude``.
"""

from __future__ import annotations

import os
from pathlib import Path


def claude_dir() -> Path:
    """Root Claude config directory (defaults to ``~/.claude``)."""
    override = os.environ.get("CSM_CLAUDE_DIR")
    if override:
        return Path(override)
    return Path.home() / ".claude"


def projects_dir() -> Path:
    """Where Claude stores per-project session files."""
    return claude_dir() / "projects"


def trash_dir() -> Path:
    """Where deleted sessions are moved (the reversible trash)."""
    return claude_dir() / ".session-trash"


def current_session_id() -> str | None:
    """The uuid of the session currently running in this Claude Code process.

    Read from the ``CLAUDE_CODE_SESSION_ID`` environment variable that Claude
    Code exports. Returns ``None`` when not running inside Claude Code (e.g. the
    TUI launched standalone, or during tests).
    """
    return os.environ.get("CLAUDE_CODE_SESSION_ID")


def decode_project_dir(name: str) -> str:
    """Decode an encoded project directory name back into a filesystem path.

    Claude encodes ``/home/me/code/myapp`` as ``-home-me-code-myapp`` — every slash becomes
    a dash. This inverts that mapping for display purposes only.
    """
    return name.replace("-", "/")
