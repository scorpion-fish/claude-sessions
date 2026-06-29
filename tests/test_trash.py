"""Tests for claude_sessions.trash."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from claude_sessions.trash import trash_session, restore_session, purge_trash
from claude_sessions.sessions import list_sessions, find_session_path


class TrashTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.mkdtemp(prefix="csm-")
        os.environ["CSM_CLAUDE_DIR"] = self._tmp
        os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
        proj = Path(self._tmp, "projects", "-home-test")
        proj.mkdir(parents=True)
        (proj / "sid-1.jsonl").write_text(
            '{"type":"user","message":{"role":"user","content":"hi"}}\n',
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        os.environ.pop("CSM_CLAUDE_DIR", None)
        shutil.rmtree(self._tmp, ignore_errors=True)

    def test_trash_moves_and_hides(self) -> None:
        trash_session("sid-1")
        self.assertEqual(list_sessions(), [])
        trashed = Path(self._tmp, ".session-trash", "-home-test")
        self.assertTrue((trashed / "sid-1.jsonl").exists())
        self.assertTrue((trashed / "sid-1.meta.json").exists())

    def test_trash_includes_sidecar_dir(self) -> None:
        proj = Path(self._tmp, "projects", "-home-test")
        (proj / "sid-1" / "subagents").mkdir(parents=True)
        trash_session("sid-1")
        self.assertTrue((Path(self._tmp, ".session-trash", "-home-test", "sid-1")).is_dir())

    def test_restore_brings_back(self) -> None:
        trash_session("sid-1")
        restore_session("sid-1")
        self.assertEqual(len(list_sessions()), 1)
        self.assertIsNotNone(find_session_path("sid-1"))

    def test_refuses_current_session(self) -> None:
        os.environ["CLAUDE_CODE_SESSION_ID"] = "sid-1"
        with self.assertRaisesRegex(ValueError, "(?i)current"):
            trash_session("sid-1")

    def test_missing_session_raises(self) -> None:
        with self.assertRaisesRegex(ValueError, "(?i)not found"):
            trash_session("nope")

    def test_restore_missing_raises(self) -> None:
        with self.assertRaisesRegex(ValueError, "(?i)trashed"):
            restore_session("nope")

    def test_purge_old_entries(self) -> None:
        trash_session("sid-1")
        meta = Path(self._tmp, ".session-trash", "-home-test", "sid-1.meta.json")
        data = json.loads(meta.read_text(encoding="utf-8"))
        data["trashedAt"] = (datetime.now(timezone.utc) - timedelta(days=40)).isoformat()
        meta.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(len(purge_trash(30)), 1)
        self.assertEqual(purge_trash(30), [])  # already gone

    def test_purge_keeps_recent(self) -> None:
        trash_session("sid-1")
        self.assertEqual(purge_trash(30), [])


if __name__ == "__main__":
    unittest.main()
