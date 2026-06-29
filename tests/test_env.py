"""Tests for claude_sessions.env."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from claude_sessions.env import (
    claude_dir,
    projects_dir,
    trash_dir,
    current_session_id,
    decode_project_dir,
)


class EnvTest(unittest.TestCase):
    def setUp(self) -> None:
        # Don't leak state between tests or into the real environment.
        self._prev = os.environ.pop("CSM_CLAUDE_DIR", None)

    def tearDown(self) -> None:
        os.environ.pop("CSM_CLAUDE_DIR", None)
        if self._prev is not None:
            os.environ["CSM_CLAUDE_DIR"] = self._prev

    def test_respects_override(self) -> None:
        os.environ["CSM_CLAUDE_DIR"] = "/tmp/x"
        self.assertEqual(claude_dir(), Path("/tmp/x"))
        self.assertEqual(projects_dir(), Path("/tmp/x/projects"))
        self.assertEqual(trash_dir(), Path("/tmp/x/.session-trash"))

    def test_current_session_id(self) -> None:
        os.environ["CLAUDE_CODE_SESSION_ID"] = "abc-123"
        try:
            self.assertEqual(current_session_id(), "abc-123")
        finally:
            del os.environ["CLAUDE_CODE_SESSION_ID"]

    def test_decode_project_dir(self) -> None:
        self.assertEqual(decode_project_dir("-home-me-code-myapp"), "/home/me/code/myapp")


if __name__ == "__main__":
    unittest.main()
