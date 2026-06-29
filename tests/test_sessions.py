"""Tests for claude_sessions.sessions."""

from __future__ import annotations

import os
import tempfile
import time
import unittest
from pathlib import Path

from claude_sessions.sessions import (
    list_sessions,
    get_session,
    preview_session,
    find_session_path,
)


class SessionsTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.mkdtemp(prefix="csm-")
        os.environ["CSM_CLAUDE_DIR"] = self._tmp
        os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
        proj = Path(self._tmp, "projects", "-home-test")
        proj.mkdir(parents=True)
        (proj / "aaaa-1.jsonl").write_text(
            '{"type":"user","message":{"role":"user","content":"first prompt"}}\n'
            '{"type":"assistant","message":{"role":"assistant","content":"reply"}}\n',
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        os.environ.pop("CSM_CLAUDE_DIR", None)
        import shutil

        shutil.rmtree(self._tmp, ignore_errors=True)

    def test_list_basic(self) -> None:
        items = list_sessions()
        self.assertEqual(len(items), 1)
        s = items[0]
        self.assertEqual(s.id, "aaaa-1")
        self.assertEqual(s.title, "first prompt")
        self.assertEqual(s.project_decoded, "/home/test")
        self.assertFalse(s.has_sidecar)

    def test_sorted_newest_first(self) -> None:
        proj = Path(self._tmp, "projects", "-home-test")
        older = proj / "bbbb-2.jsonl"
        older.write_text(
            '{"type":"user","message":{"role":"user","content":"b"}}\n',
            encoding="utf-8",
        )
        old_time = time.time() - 86400
        os.utime(older, (old_time, old_time))
        items = list_sessions()
        self.assertEqual([i.id for i in items], ["aaaa-1", "bbbb-2"])

    def test_marks_current(self) -> None:
        os.environ["CLAUDE_CODE_SESSION_ID"] = "aaaa-1"
        self.assertTrue(list_sessions()[0].is_current)

    def test_get_preview_find(self) -> None:
        self.assertEqual(get_session("aaaa-1").title, "first prompt")
        self.assertIsNone(get_session("nope"))
        self.assertEqual(len(preview_session("aaaa-1")), 2)
        found = find_session_path("aaaa-1")
        self.assertIsNotNone(found)
        self.assertTrue(found.name.endswith("aaaa-1.jsonl"))

    def test_has_sidecar_detected(self) -> None:
        proj = Path(self._tmp, "projects", "-home-test")
        (proj / "aaaa-1" / "subagents").mkdir(parents=True)
        self.assertTrue(list_sessions()[0].has_sidecar)


if __name__ == "__main__":
    unittest.main()
