"""Reversible deletion of Claude Code sessions.

Deletion **never** removes files outright. Instead a session is moved into the
trash directory (``~/.claude/.session-trash/<project>/``) together with a
``<id>.meta.json`` sidecar recording where it came from and when. That makes
every deletion undoable (:func:`restore_session`) and lets old trash be purged
on a schedule (:func:`purge_trash`).

The currently running session — identified by ``CLAUDE_CODE_SESSION_ID`` — can
never be trashed.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .env import trash_dir, current_session_id
from .sessions import find_session_path

#: How long trashed sessions are kept before :func:`purge_trash` removes them.
DEFAULT_RETENTION_DAYS = 30

_META_SUFFIX = ".meta.json"


@dataclass
class TrashResult:
    """Outcome of trashing a session."""

    id: str
    moved: list[str]  # absolute original paths that were moved
    meta_path: Path  # the written sidecar describing how to undo the operation


def _move(src: Path, dest: Path) -> None:
    """Move ``src`` to ``dest``, creating parent directories as needed."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), str(dest))


def trash_session(session_id: str) -> TrashResult:
    """Move a session (.jsonl + optional sidecar dir) into the trash.

    Raises:
        ValueError: if ``session_id`` is the currently running session, or if no
            such session exists.
    """
    if session_id == current_session_id():
        raise ValueError(f"Refusing to delete the current session ({session_id}).")
    jsonl_path = find_session_path(session_id)
    if not jsonl_path:
        raise ValueError(f"Session not found: {session_id}")

    project = jsonl_path.parent.name
    dest_dir = trash_dir() / project
    moved: list[str] = []

    # 1) the transcript itself
    _move(jsonl_path, dest_dir / f"{session_id}.jsonl")
    moved.append(str(jsonl_path))

    # 2) any same-named sidecar directory (e.g. <uuid>/subagents/…)
    sidecar = jsonl_path.parent / session_id
    if sidecar.is_dir():
        _move(sidecar, dest_dir / session_id)
        moved.append(str(sidecar))

    # 3) a sidecar describing how to undo this, so the session fully disappears
    #    from `list` but remains recoverable.
    meta_path = dest_dir / f"{session_id}{_META_SUFFIX}"
    meta_path.write_text(
        json.dumps(
            {
                "id": session_id,
                "project": project,
                "originalPaths": moved,
                "trashedAt": datetime.now(timezone.utc).isoformat(),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return TrashResult(id=session_id, moved=moved, meta_path=meta_path)


def restore_session(session_id: str) -> list[str]:
    """Move a previously trashed session back to its original location.

    Raises:
        ValueError: if no trashed session with that id exists.
    """
    root = trash_dir()
    if not root.is_dir():
        raise ValueError(f"No trashed session: {session_id}")

    project: str | None = None
    meta_path: Path | None = None
    for d in root.iterdir():
        candidate = d / f"{session_id}{_META_SUFFIX}"
        if candidate.exists():
            project = d.name
            meta_path = candidate
            break
    if meta_path is None or project is None:
        raise ValueError(f"No trashed session: {session_id}")

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    restored: list[str] = []
    for original in meta["originalPaths"]:
        dest = Path(original)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(root / project / dest.name), str(dest))
        restored.append(str(dest))
    meta_path.unlink(missing_ok=True)
    return restored


def purge_trash(days: int = DEFAULT_RETENTION_DAYS) -> list[str]:
    """Permanently delete trash entries older than ``days`` days.

    Returns the ids that were purged. Safe to call when no trash exists.
    """
    root = trash_dir()
    if not root.is_dir():
        return []
    cutoff = datetime.now(timezone.utc).timestamp() - days * 86400
    purged: list[str] = []
    for d in root.iterdir():
        if not d.is_dir():
            continue
        for entry in d.iterdir():
            if not entry.name.endswith(_META_SUFFIX):
                continue
            meta = json.loads(entry.read_text(encoding="utf-8"))
            trashed_at = datetime.fromisoformat(meta["trashedAt"]).timestamp()
            if trashed_at < cutoff:
                sid = entry.name.removesuffix(_META_SUFFIX)
                (d / f"{sid}.jsonl").unlink(missing_ok=True)
                sidecar = d / sid
                if sidecar.is_dir():
                    shutil.rmtree(sidecar, ignore_errors=True)
                entry.unlink(missing_ok=True)
                purged.append(sid)
    return purged
