"""Smoke tests for the `csm` CLI, exercising it as a library."""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from claude_sessions.cli import main


class CliSmokeTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.mkdtemp(prefix="csm-")
        os.environ["CSM_CLAUDE_DIR"] = self._tmp
        os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
        proj = Path(self._tmp, "projects", "-home-test")
        proj.mkdir(parents=True)
        (proj / "aaaa-1.jsonl").write_text(
            '{"type":"user","message":{"role":"user","content":"smoke prompt"}}\n'
            '{"type":"assistant","message":{"role":"assistant","content":"reply"}}\n',
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        os.environ.pop("CSM_CLAUDE_DIR", None)
        shutil.rmtree(self._tmp, ignore_errors=True)

    def _run(self, argv: list[str]) -> str:
        """Invoke the CLI with stdout captured."""
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(argv)
        self.assertEqual(rc, 0, f"cli exited {rc} for {argv}")
        return buf.getvalue()

    def test_list_shows_title(self) -> None:
        out = self._run(["list"])
        self.assertIn("smoke prompt", out)
        self.assertIn("-home-test", out)

    def test_list_json(self) -> None:
        import json

        out = self._run(["list", "--json"])
        data = json.loads(out)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["title"], "smoke prompt")

    def test_show_by_index(self) -> None:
        out = self._run(["show", "1"])
        self.assertIn("smoke prompt", out)
        self.assertIn("reply", out)

    def test_delete_then_gone(self) -> None:
        self._run(["delete", "1", "--yes"])
        self.assertNotIn("smoke prompt", self._run(["list"]))

    def test_restore(self) -> None:
        self._run(["delete", "1", "--yes"])
        self._run(["restore", "aaaa-1"])
        self.assertIn("smoke prompt", self._run(["list"]))

    def test_purge(self) -> None:
        self._run(["delete", "1", "--yes"])
        out = self._run(["purge", "--days", "0"])  # purge everything
        self.assertIn("Purged 1", out)


if __name__ == "__main__":
    unittest.main()
