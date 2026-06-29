"""Parsing of Claude Code session JSONL files.

A session file is one JSON object per line. Each object has a ``type`` field
(``user``, ``assistant``, ``mode``, ``summary``, …) and, for messages, a
``message`` object with ``role`` and ``content``. ``content`` is either a plain
string or a list of content blocks (``{"type": "text", "text": "…"}``).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass
class PreviewLine:
    """A single rendered turn (user or assistant) for preview display."""

    role: str
    text: str


def parse_line(line: str) -> dict[str, Any] | None:
    """Parse one JSONL line into a dict, or return ``None`` if it is corrupt.

    Blank lines and invalid JSON yield ``None`` so callers can filter them out
    without try/except noise.
    """
    line = line.strip()
    if not line:
        return None
    try:
        value = json.loads(line)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def _content_to_text(content: Any) -> str:
    """Flatten a message ``content`` field to plain text.

    Handles both the plain-string form and the list-of-blocks form, joining the
    ``text`` blocks with spaces. Non-text blocks (e.g. ``tool_result``) are
    ignored — we only want human-readable text for titles and previews.
    """
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(block.get("text") or "")
        return " ".join(parts)
    return ""


def extract_title(records: list[dict[str, Any]], limit: int = 60) -> str:
    """Derive a human title from the first real user message.

    Returns the trimmed text, truncated to ``limit`` characters (with an
    ellipsis). Falls back to ``<无标题>`` when no usable user text exists.
    """
    for rec in records:
        if rec.get("type") == "user":
            msg = rec.get("message") or {}
            if msg.get("role") == "user":
                text = _content_to_text(msg.get("content")).strip()
                if text:
                    return text if len(text) <= limit else text[:limit] + "…"
    return "<无标题>"


def extract_preview(records: list[dict[str, Any]], max_turns: int = 6) -> list[PreviewLine]:
    """Return the first few user/assistant turns for previewing a session.

    ``summary`` records (if any) are skipped. Turns with no extractable text
    (e.g. a user turn that is purely a ``tool_result``) are skipped too.
    """
    out: list[PreviewLine] = []
    for rec in records:
        if len(out) >= max_turns:
            break
        msg = rec.get("message") or {}
        role = msg.get("role")
        if role in ("user", "assistant") and rec.get("type") != "summary":
            text = _content_to_text(msg.get("content")).strip()
            if text:
                out.append(PreviewLine(role=role, text=text))
    return out
