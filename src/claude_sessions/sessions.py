"""Discovery and inspection of Claude Code sessions.

A *session* is a ``<uuid>.jsonl`` file under
``~/.claude/projects/<encoded-project>/``. It may be accompanied by a same-named
directory (``<uuid>/``) holding sidecar data such as subagent transcripts.

The functions here never delete anything — deletion lives in :mod:`trash`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .env import projects_dir, decode_project_dir, current_session_id
from .parse import parse_line, extract_title, extract_preview, PreviewLine

#: Only the first this many bytes are read when deriving a title, so listing a
#: large session (hundreds of KB) stays fast.
HEAD_BYTES = 16384


@dataclass
class SessionInfo:
    """A lightweight, fully-resolved description of one session."""

    id: str
    project: str  # encoded directory name, e.g. "-home-me-code-myapp"
    project_decoded: str  # human path, e.g. "/home/me/code/myapp"
    jsonl_path: Path
    last_active: datetime  # UTC, from the file's mtime
    size_bytes: int
    title: str
    is_current: bool
    has_sidecar: bool


def _head_records(path: Path) -> list[dict[str, Any]]:
    """Parse records from the first ``HEAD_BYTES`` of a session file (fast)."""
    with path.open("rb") as fh:
        chunk = fh.read(HEAD_BYTES).decode("utf-8", errors="replace")
    return [rec for rec in (parse_line(line) for line in chunk.splitlines()) if rec is not None]


def _project_dirs() -> list[str]:
    """Names of all encoded project directories (non-recursive)."""
    root = projects_dir()
    if not root.is_dir():
        return []
    return [p.name for p in root.iterdir() if p.is_dir()]


def _info_from_path(jsonl_path: Path, session_id: str) -> SessionInfo:
    """Build a :class:`SessionInfo` from a session file path."""
    project = jsonl_path.parent.name
    st = jsonl_path.stat()
    sidecar = jsonl_path.parent / session_id
    return SessionInfo(
        id=session_id,
        project=project,
        project_decoded=decode_project_dir(project),
        jsonl_path=jsonl_path,
        last_active=datetime.fromtimestamp(st.st_mtime, tz=timezone.utc),
        size_bytes=st.st_size,
        title=extract_title(_head_records(jsonl_path)),
        is_current=session_id == current_session_id(),
        has_sidecar=sidecar.is_dir(),
    )


def list_sessions(project: str | None = None) -> list[SessionInfo]:
    """List sessions across all projects (or one), most-recently-active first.

    Args:
        project: restrict to a single encoded project directory name. ``None``
            (the default) lists every project, which is the documented default.
    """
    dirs = [project] if project else _project_dirs()
    out: list[SessionInfo] = []
    for d in dirs:
        dir_path = projects_dir() / d
        if not dir_path.is_dir():
            continue
        for entry in dir_path.iterdir():
            if entry.is_file() and entry.suffix == ".jsonl":
                out.append(_info_from_path(entry, entry.stem))
    out.sort(key=lambda s: s.last_active, reverse=True)
    return out


def find_session_path(session_id: str) -> Path | None:
    """Locate a session's ``.jsonl`` file by id, searching every project."""
    for d in _project_dirs():
        candidate = projects_dir() / d / f"{session_id}.jsonl"
        if candidate.exists():
            return candidate
    return None


def get_session(session_id: str) -> SessionInfo | None:
    """Return :class:`SessionInfo` for ``session_id`` or ``None`` if missing."""
    path = find_session_path(session_id)
    return _info_from_path(path, session_id) if path else None


def preview_session(session_id: str, max_turns: int = 6) -> list[PreviewLine]:
    """Return the first few user/assistant turns of a session for previewing."""
    path = find_session_path(session_id)
    if not path:
        return []
    records: list[dict[str, Any]] = []
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                rec = parse_line(line)
                if rec is not None:
                    records.append(rec)
    except OSError:
        return []
    return extract_preview(records, max_turns)
