#!/usr/bin/env python3
"""End-to-end tests for the session context CLI."""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "context.py"
REPO = Path(__file__).resolve().parents[3]


class ContextCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "state.db"
        self.marker = Path(self.tmp.name) / "current"
        self.env = dict(
            os.environ,
            HERMES_CONTEXT_DB=str(self.db),
            HERMES_CONTEXT_MARKER=str(self.marker),
            HERMES_CONTEXT_REPO=str(REPO),
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True,
            text=True,
            env=self.env,
        )

    def open_session(self) -> None:
        result = self.cli("open", "--objective", "test session")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_open_writes_session_and_marker(self) -> None:
        result = self.cli("open", "--objective", "test session")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("opened session=1", result.stdout)
        self.assertEqual(self.marker.read_text().strip(), "1")
        conn = sqlite3.connect(self.db)
        try:
            row = conn.execute("SELECT objective, closed_at FROM sessions").fetchone()
        finally:
            conn.close()
        self.assertEqual(row[0], "test session")
        self.assertIsNone(row[1])

    def test_capture_runs_command_and_resume_shows_it(self) -> None:
        self.open_session()
        result = self.cli(
            "capture",
            "--name",
            "tests",
            "--command",
            "printf '111 OK\\n'",
            "--value",
            "111 OK",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("captured tests exit=0", result.stdout)
        resume = self.cli("resume")
        self.assertIn("tests: 111 OK", resume.stdout)
        self.assertIn("exit=0", resume.stdout)

    def test_capture_warns_on_unverified_value(self) -> None:
        self.open_session()
        result = self.cli(
            "capture", "--name", "bad", "--command", "exit 7", "--value", "999"
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("not found in command output", result.stderr)
        resume = self.cli("resume")
        self.assertIn("exit=7", resume.stdout)

    def test_pending_and_checkpoint_lifecycle(self) -> None:
        self.open_session()
        added = self.cli("pending", "add", "--text", "fix thing", "--severity", "C1")
        self.assertEqual(added.returncode, 0, added.stderr)
        self.assertIn("fix thing", self.cli("resume").stdout)
        closed = self.cli("pending", "close", "1")
        self.assertEqual(closed.returncode, 0, closed.stderr)
        self.assertNotIn("fix thing", self.cli("resume").stdout)
        done = self.cli("close", "--summary", "work finished")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("CHECKPOINT", done.stdout)
        self.assertFalse(self.marker.exists())
        self.assertIn("work finished", self.cli("resume").stdout)

    def test_capture_requires_open_session(self) -> None:
        result = self.cli("capture", "--name", "x", "--command", "true")
        self.assertEqual(result.returncode, 2)
        self.assertIn("no open session", result.stderr)


if __name__ == "__main__":
    unittest.main()
