"""A curses TUI for browsing and deleting Claude Code sessions.

Layout::

    ┌─ header ────────────────────────────────────────┐
    │ sessions (left) │ preview (right)               │
    │ ...             │ ...                           │
    ├─ footer: key hints ─────────────────────────────┤
    │ status line / confirm prompt                    │

The input handling (:meth:`SessionBrowser.handle`) is intentionally pure — it
takes an int key and mutates browser state without touching curses — so the
state machine is unit-tested headlessly in ``tests/test_tui.py``. Rendering
(:meth:`SessionBrowser.render`) is the only curses-touching part.
"""

from __future__ import annotations

import curses
import textwrap

from ..sessions import list_sessions, preview_session
from ..trash import trash_session


def _truncate(text: str, width: int) -> str:
    """Truncate ``text`` to ``width`` cells, appending an ellipsis if cut."""
    return text if len(text) <= width else text[: max(0, width - 1)] + "…"


class SessionBrowser:
    """Stateful browser: a session list + preview + input modes.

    Modes: ``nav`` (move/select/delete), ``confirm`` (y/n on a pending delete),
    ``search`` (incremental filter).
    """

    def __init__(self, stdscr: curses.window | None) -> None:
        self.stdscr = stdscr
        self.sessions = list_sessions()
        self.idx = 0          # index into the (filtered) visible list
        self.offset = 0       # first visible row (for scrolling)
        self.mode = "nav"
        self.filter = ""
        self.message = ""
        self.preview = ""
        self.refresh()

    # ---- data -------------------------------------------------------------
    def refresh(self) -> None:
        """Reload sessions from disk and re-clamp the selection."""
        self.sessions = list_sessions()
        self.idx = max(0, min(self.idx, max(0, len(self.visible()) - 1)))
        self.load_preview()

    def visible(self) -> list:
        """The session list, narrowed by the current search filter."""
        if not self.filter:
            return self.sessions
        needle = self.filter
        return [
            s for s in self.sessions
            if needle in s.title or needle in s.id or needle in s.project
        ]

    def current(self):
        """The currently highlighted session, or ``None``."""
        v = self.visible()
        if v and 0 <= self.idx < len(v):
            return v[self.idx]
        return None

    def load_preview(self) -> None:
        cur = self.current()
        if not cur:
            self.preview = ""
            return
        self.preview = "\n".join(f"{line.role}: {line.text}" for line in preview_session(cur.id))

    # ---- input (pure: no curses calls) -----------------------------------
    def handle(self, ch: int) -> bool:
        """Process one key. Return ``False`` to quit."""
        if self.mode == "search":
            return self._handle_search(ch)
        if self.mode == "confirm":
            return self._handle_confirm(ch)
        return self._handle_nav(ch)

    def _handle_search(self, ch: int) -> bool:
        if ch in (curses.KEY_ENTER, 10, 13):
            self.mode = "nav"
        elif ch in (curses.KEY_BACKSPACE, 127, 8):
            self.filter = self.filter[:-1]
        elif ch == 27:  # ESC: cancel search
            self.mode = "nav"
            self.filter = ""
            self.idx = 0
        elif 32 <= ch <= 126:
            self.filter += chr(ch)
            self.idx = 0
        return True

    def _handle_confirm(self, ch: int) -> bool:
        cur = self.current()
        if ch in (ord("y"), ord("Y")) and cur is not None:
            try:
                trash_session(cur.id)
                self.message = f"✓ Deleted {cur.id}"
            except ValueError as exc:
                self.message = str(exc)
            self.mode = "nav"
            self.refresh()
        else:
            self.message = "Cancelled."
            self.mode = "nav"
        return True

    def _handle_nav(self, ch: int) -> bool:
        v = self.visible()
        if ch in (curses.KEY_UP, ord("k")):
            self.idx = max(0, self.idx - 1)
        elif ch in (curses.KEY_DOWN, ord("j")):
            self.idx = min(len(v) - 1, self.idx + 1) if v else 0
        elif ch in (ord("d"), ord("D")):
            cur = self.current()
            if cur is not None:
                if cur.is_current:
                    self.message = "Cannot delete the current session."
                else:
                    self.mode = "confirm"
                    self.message = ""
        elif ch in (ord("r"), ord("R")):
            self.refresh()
            self.message = "Refreshed."
        elif ch == ord("/"):
            self.mode = "search"
            self.filter = ""
        elif ch in (ord("q"), ord("Q"), 27):
            return False
        self.load_preview()
        return True

    # ---- rendering (curses) ----------------------------------------------
    @staticmethod
    def _safe_addstr(
        s: curses.window,
        y: int,
        x: int,
        text: str,
        attr: int = curses.A_NORMAL,
    ) -> None:
        """addnstr that never raises (clamps to the screen, avoids last cell)."""
        h, w = s.getmaxyx()
        if y < 0 or y >= h or x < 0 or x >= w:
            return
        try:
            s.addnstr(y, x, text, max(0, w - x - 1), attr)
        except curses.error:
            pass

    def render(self) -> None:
        s = self.stdscr
        s.erase()
        h, w = s.getmaxyx()
        left_w = max(20, w // 2)
        list_h = max(1, h - 3)

        # header
        title = "Claude Sessions"
        if self.filter:
            title += f"  · filter: {self.filter}_"
        self._safe_addstr(s, 0, 0, title[: w - 1], curses.A_BOLD)

        v = self.visible()
        # keep the selection inside the visible window
        if self.idx < self.offset:
            self.offset = self.idx
        if self.idx >= self.offset + list_h:
            self.offset = self.idx - list_h + 1

        # left list
        for row in range(list_h):
            i = self.offset + row
            if i >= len(v):
                break
            item = v[i]
            sel = ">" if i == self.idx else " "
            mark = "*" if item.is_current else " "
            when = item.last_active.strftime("%m-%d %H:%M")
            line = _truncate(f"{sel}{mark} {when} {item.title}", left_w - 1)
            attr = curses.A_REVERSE if i == self.idx else curses.A_NORMAL
            self._safe_addstr(s, row + 1, 0, line, attr)

        # vertical separator
        try:
            s.vline(1, left_w, curses.ACS_VLINE, list_h)
        except curses.error:
            pass

        # right preview
        cur = self.current()
        right_x = left_w + 2
        right_w = max(10, w - right_x - 1)
        if cur is not None:
            self._safe_addstr(s, 1, right_x, _truncate(f"# {cur.title}", right_w), curses.A_BOLD)
            meta = (
                f"{cur.project_decoded} · "
                f"{cur.last_active.strftime('%Y-%m-%d %H:%M')} · {cur.size_bytes}B"
            )
            self._safe_addstr(s, 2, right_x, _truncate(meta, right_w), curses.A_DIM)
            row = 4
            for line in self.preview.splitlines() or [""]:
                for wrapped in textwrap.wrap(line, right_w) or [""]:
                    if row > list_h:
                        break
                    self._safe_addstr(s, row, right_x, wrapped[:right_w])
                    row += 1
                if row > list_h:
                    break
        else:
            self._safe_addstr(s, 1, right_x, "Select a session…")

        # footer: hints + message
        hints = "↑↓/jk move · d delete · r refresh · / search · q quit"
        self._safe_addstr(s, h - 2, 0, hints[: w - 1], curses.A_DIM)
        if self.message:
            self._safe_addstr(s, h - 2, min(len(hints) + 2, w - 2), self.message[: w - 1])

        # bottom-line prompt depends on mode
        if self.mode == "confirm" and cur is not None:
            prompt = f'Delete "{_truncate(cur.title, 30)}"? [y/n]'
            self._safe_addstr(s, h - 1, 0, prompt[: w - 1], curses.A_BOLD)
        elif self.mode == "search":
            self._safe_addstr(s, h - 1, 0, ("search: " + self.filter + "_")[: w - 1])

        s.refresh()


def _main(stdscr: curses.window) -> None:
    curses.curs_set(0)  # hide the cursor
    browser = SessionBrowser(stdscr)
    while True:
        browser.render()
        ch = stdscr.getch()
        if not browser.handle(ch):
            break


def run() -> None:
    """Run the TUI under :func:`curses.wrapper` (handles teardown/restore)."""
    curses.wrapper(_main)


def main() -> int:
    try:
        run()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
