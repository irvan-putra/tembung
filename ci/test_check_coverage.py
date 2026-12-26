#!/usr/bin/env python3
"""Tests for ci/check-coverage.py."""

import os
import subprocess
import sys
import tempfile
import unittest

GATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "check-coverage.py")


def profile(entries):
    lines = ["mode: count"]
    for name, blocks in entries.items():
        for (start, end, statements, count) in blocks:
            lines.append("%s:%d.1,%d.1 %d %d" % (name, start, end, statements, count))
    return "\n".join(lines) + "\n"


def run(tmp, text):
    path = os.path.join(tmp, "coverage.out")
    if text is not None:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
    return subprocess.run(
        [sys.executable, GATE, "--report", path], capture_output=True, text=True
    )


class GateTest(unittest.TestCase):
    def test_all_at_100_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run(tmp, profile({"internal/config/config.go": [(1, 5, 4, 3), (7, 9, 2, 1)]}))
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertIn("PASSED", result.stdout)

    def test_uncovered_block_fails_and_names_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run(tmp, profile({"internal/config/config.go": [(1, 5, 4, 0), (7, 9, 2, 1)]}))
            self.assertEqual(1, result.returncode, result.stdout + result.stderr)
            self.assertIn("internal/config/config.go", result.stdout)
            self.assertIn("2 of 6", result.stdout)
            self.assertIn("FAILED", result.stdout)

    def test_file_with_no_test_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run(
                tmp,
                profile({
                    "internal/config/config.go": [(1, 5, 4, 1)],
                    "internal/ai/ai.go": [(1, 5, 9, 0)],
                }),
            )
            self.assertEqual(1, result.returncode)
            self.assertIn("internal/ai/ai.go", result.stdout)

    def test_missing_profile_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run(tmp, None)
            self.assertEqual(2, result.returncode)
            self.assertIn("no profile at", result.stderr)
            self.assertIn("failed gate, not a pass", result.stderr)

    def test_wrong_format_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run(tmp, "not a profile\n")
            self.assertEqual(2, result.returncode)
            self.assertIn("not a readable Go coverage profile", result.stderr)

    def test_empty_profile_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run(tmp, "mode: count\n")
            self.assertEqual(1, result.returncode)
            self.assertIn("holds no files", result.stderr)


if __name__ == "__main__":
    unittest.main()
