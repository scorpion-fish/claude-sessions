"""The ``csm`` command-line interface (argparse, standard library only).

Subcommands: ``list``, ``show``, ``delete``, ``restore``, ``purge``, ``tui``.
Targets for ``show``/``delete`` accept either a session uuid or ``#N`` / ``N``
referring to the Nth row of ``csm list`` (1-based, newest first).
"""

from __future__ import annotations

import argparse
import json as _json
import sys
from typing import Any

from . import __version__
from .env import current_session_id
from .sessions import SessionInfo, list_sessions, get_session, preview_session
from .trash import trash_session, restore_session, purge_trash, DEFAULT_RETENTION_DAYS


def _resolve_target(spec: str) -> str:
    """Resolve ``#N`` / ``N`` to the Nth session id in list order, else uuid.

    Raises:
        ValueError: if a numeric target is out of range.
    """
    token = spec.strip().lstrip("#")
    if token.isdigit():
        n = int(token)
        items = list_sessions()
        if not (1 <= n <= len(items)):
            raise ValueError(f"No session #{n} (have {len(items)}).")
        return items[n - 1].id
    return spec.strip()


def _fmt_size(n: int) -> str:
    """Compact byte size: ``343K`` or ``188``."""
    return f"{round(n / 1024)}K" if n >= 1024 else str(n)


def _to_dict(s: SessionInfo) -> dict[str, Any]:
    """Serialize a :class:`SessionInfo` to a JSON-friendly dict."""
    return {
        "id": s.id,
        "project": s.project,
        "projectDecoded": s.project_decoded,
        "jsonlPath": str(s.jsonl_path),
        "lastActive": s.last_active.isoformat(),
        "sizeBytes": s.size_bytes,
        "title": s.title,
        "isCurrent": s.is_current,
        "hasSidecar": s.has_sidecar,
    }


# --- subcommand handlers -----------------------------------------------------

def cmd_list(args: argparse.Namespace) -> None:
    items = list_sessions(args.project)
    if args.json:
        print(_json.dumps([_to_dict(s) for s in items], indent=2, ensure_ascii=False))
        return
    if not items:
        print("(no sessions)")
        return
    print("#   project             last active (UTC)   size  title")
    for i, s in enumerate(items, 1):
        when = s.last_active.strftime("%Y-%m-%d %H:%M")
        mark = " *" if s.is_current else "  "
        print(f"{i:<3} {s.project:<19} {when}  {_fmt_size(s.size_bytes):>4}  {mark}{s.title}")
    print("  (* = current session, cannot be deleted)")


def cmd_show(args: argparse.Namespace) -> None:
    try:
        sid = _resolve_target(args.target)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
    s = get_session(sid)
    if not s:
        print(f"Not found: {sid}", file=sys.stderr)
        raise SystemExit(1)
    print(f"# {s.title}")
    last = s.last_active.isoformat()
    print(f"project: {s.project_decoded}   last: {last}   size: {s.size_bytes}")
    print("---")
    for line in preview_session(sid):
        print(f"{line.role}: {line.text[:300]}")


def cmd_delete(args: argparse.Namespace) -> None:
    try:
        sid = _resolve_target(args.target)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
    if sid == current_session_id():
        print("Refusing to delete the current session.", file=sys.stderr)
        raise SystemExit(1)
    s = get_session(sid)
    label = s.title if s else sid
    if not args.yes:
        answer = input(f'Delete "{label}"? [y/N] ').strip().lower()
        if answer not in ("y", "yes"):
            print("Cancelled.")
            return
    trash_session(sid)
    print(f'✓ Deleted "{label}" (moved to trash). Restore with: csm restore {sid}')


def cmd_restore(args: argparse.Namespace) -> None:
    restore_session(args.id)
    print(f"✓ Restored {args.id}")


def cmd_purge(args: argparse.Namespace) -> None:
    purged = purge_trash(args.days)
    print(f"Purged {len(purged)} session(s) older than {args.days} day(s) from trash.")


def _launch_tui() -> None:
    """Lazy-import the curses TUI so the CLI itself never imports curses."""
    from .tui.app import run as run_tui

    run_tui()


# --- parser ------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="csm",
        description="Claude session manager — list, preview, and delete sessions.",
    )
    parser.add_argument("-V", "--version", action="version", version=f"csm {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="list all sessions (newest first)")
    p_list.add_argument("-p", "--project", help="restrict to one encoded project dir")
    p_list.add_argument("--json", action="store_true", help="emit JSON")
    p_list.set_defaults(func=cmd_list)

    p_show = sub.add_parser("show", help="preview a session (target = #N or uuid)")
    p_show.add_argument("target")
    p_show.set_defaults(func=cmd_show)

    p_delete = sub.add_parser("delete", help="move a session to trash (reversible)")
    p_delete.add_argument("target")
    p_delete.add_argument("--yes", "-y", action="store_true", help="skip confirmation")
    p_delete.set_defaults(func=cmd_delete)

    p_restore = sub.add_parser("restore", help="restore a trashed session")
    p_restore.add_argument("id")
    p_restore.set_defaults(func=cmd_restore)

    p_purge = sub.add_parser("purge", help="permanently delete trash older than N days")
    p_purge.add_argument("--days", type=int, default=DEFAULT_RETENTION_DAYS)
    p_purge.set_defaults(func=cmd_purge)

    p_tui = sub.add_parser("tui", help="launch the interactive curses TUI")
    p_tui.set_defaults(func=lambda _args: _launch_tui())

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except SystemExit:
        raise
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
