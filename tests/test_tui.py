"""Headless tests for the TUI input state machine.

Rendering uses curses and needs a real terminal; the navigation / delete /
search logic in ``SessionBrowser.handle`` is pure, so we test it without a
terminal by passing integer key codes directly.
"""

from __future__ import annotations

import curses
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from claude_sessions.tui.app import SessionBrowser
from claude_sessions.sessions import list_sessions


class TuiStateMachineTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.mkdtemp(prefix="csm-")
        os.environ["CSM_CLAUDE_DIR"] = self._tmp
        os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
        proj = Path(self._tmp, "projects", "-home-test")
        proj.mkdir(parents=True)
        for sid, text in (("aaaa-1", "alpha prompt"), ("bbbb-2", "beta prompt")):
            (proj / f"{sid}.jsonl").write_text(
                '{"type":"user","message":{"role":"user","content":"' + text + '"}}\n',
                encoding="utf-8",
            )
        # Pin mtimes so the list order is deterministic (newest-first):
        # aaaa-1 is index 0, bbbb-2 is index 1.
        import time

        now = time.time()
        os.utime(proj / "aaaa-1.jsonl", (now, now))
        os.utime(proj / "bbbb-2.jsonl", (now - 100, now - 100))

    def tearDown(self) -> None:
        os.environ.pop("CSM_CLAUDE_DIR", None)
        shutil.rmtree(self._tmp, ignore_errors=True)

    def _browser(self) -> SessionBrowser:
        # stdscr=None is fine: __init__ never renders.
        return SessionBrowser(None)

    def test_navigation(self) -> None:
        b = self._browser()
        self.assertEqual(b.idx, 0)
        self.assertTrue(b.handle(curses.KEY_DOWN))
        self.assertEqual(b.idx, 1)
        self.assertTrue(b.handle(curses.KEY_UP))
        self.assertEqual(b.idx, 0)
        # can't go above 0
        b.handle(curses.KEY_UP)
        self.assertEqual(b.idx, 0)

    def test_delete_confirm_yes(self) -> None:
        b = self._browser()
        b.handle(curses.KEY_DOWN)  # select bbbb-2
        selected = b.current().id
        self.assertEqual(selected, "bbbb-2")
        b.handle(ord("d"))
        self.assertEqual(b.mode, "confirm")
        b.handle(ord("y"))
        self.assertEqual(b.mode, "nav")
        self.assertTrue(b.message.startswith("✓ Deleted"))
        # bbbb-2 is now gone from disk
        self.assertNotIn("bbbb-2", [s.id for s in list_sessions()])

    def test_delete_confirm_no(self) -> None:
        b = self._browser()
        before = len(list_sessions())
        b.handle(ord("d"))
        self.assertEqual(b.mode, "confirm")
        b.handle(ord("n"))
        self.assertEqual(b.mode, "nav")
        self.assertEqual(b.message, "Cancelled.")
        self.assertEqual(len(list_sessions()), before)  # nothing deleted

    def test_protect_current_session(self) -> None:
        os.environ["CLAUDE_CODE_SESSION_ID"] = "aaaa-1"
        b = self._browser()
        b.handle(ord("d"))  # aaaa-1 is current + selected
        self.assertEqual(b.mode, "nav")  # did NOT enter confirm
        self.assertIn("current", b.message.lower())
        self.assertIn("aaaa-1", [s.id for s in list_sessions()])

    def test_search_filter(self) -> None:
        b = self._browser()
        b.handle(ord("/"))
        self.assertEqual(b.mode, "search")
        for ch in "beta":
            b.handle(ord(ch))
        self.assertEqual(b.filter, "beta")
        self.assertEqual(len(b.visible()), 1)
        self.assertEqual(b.visible()[0].id, "bbbb-2")
        b.handle(curses.KEY_ENTER)
        self.assertEqual(b.mode, "nav")

    def test_quit(self) -> None:
        b = self._browser()
        self.assertFalse(b.handle(ord("q")))


if __name__ == "__main__":
    unittest.main()
