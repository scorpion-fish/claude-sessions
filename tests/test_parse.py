"""Tests for claude_sessions.parse."""

from __future__ import annotations

import unittest

from claude_sessions.parse import parse_line, extract_title, extract_preview


def _user(content: object) -> dict:
    """Build a minimal ``user`` record with the given content."""
    return {"type": "user", "message": {"role": "user", "content": content}}


def _assistant(content: object) -> dict:
    return {"type": "assistant", "message": {"role": "assistant", "content": content}}


class ParseLineTest(unittest.TestCase):
    def test_valid(self) -> None:
        self.assertEqual(parse_line('{"type": "user"}')["type"], "user")

    def test_corrupt_and_blank(self) -> None:
        self.assertIsNone(parse_line("{not json"))
        self.assertIsNone(parse_line(""))
        self.assertIsNone(parse_line("   "))

    def test_non_object(self) -> None:
        self.assertIsNone(parse_line("[1, 2, 3]"))
        self.assertIsNone(parse_line('"a string"'))


class TitleTest(unittest.TestCase):
    def test_string_content(self) -> None:
        self.assertEqual(extract_title([_user("hello world")]), "hello world")

    def test_truncation(self) -> None:
        self.assertEqual(extract_title([_user("x" * 100)]), "x" * 60 + "…")

    def test_array_content(self) -> None:
        rec = _user([{"type": "text", "text": "array prompt"}])
        self.assertEqual(extract_title([rec]), "array prompt")

    def test_skips_tool_result_only_user(self) -> None:
        # A user turn that is purely a tool_result yields no text -> skipped.
        rec = _user([{"type": "tool_result", "content": "ignored"}])
        self.assertEqual(extract_title([rec, _user("real title")]), "real title")

    def test_no_user_falls_back(self) -> None:
        self.assertEqual(extract_title([{"type": "mode"}]), "<无标题>")
        self.assertEqual(extract_title([]), "<无标题>")


class PreviewTest(unittest.TestCase):
    def test_user_and_assistant_turns(self) -> None:
        recs = [_user("q"), _assistant("a")]
        preview = extract_preview(recs)
        self.assertEqual([(p.role, p.text) for p in preview], [("user", "q"), ("assistant", "a")])

    def test_limits_turns(self) -> None:
        recs = [_user(str(i)) for i in range(10)]
        self.assertEqual(len(extract_preview(recs, max_turns=3)), 3)


if __name__ == "__main__":
    unittest.main()
