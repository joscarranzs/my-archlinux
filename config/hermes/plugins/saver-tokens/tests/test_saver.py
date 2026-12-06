"""Tests for saver-tokens. Run: python -m unittest discover -s tests -v

The assertions that matter are not "it got smaller" — they are "the failure
survived", "the path is still exact", "the count was not rounded" and "a shape
it does not recognise came back untouched".
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import compress as C  # noqa: E402


def log_lines(n: int = 400, error_every: int = 7) -> str:
    rows = []
    for i in range(n):
        level = "INFO" if i % error_every else "ERROR"
        rows.append(f"2026-12-04 21:{i % 60:02d}:{(i * 7) % 60:02d},715 {level} worker")
        if level == "ERROR":
            rows.append(f"2026-12-04 21:{i % 60:02d}:{(i * 7) % 60:02d},716 ERROR db: "
                        f"QueryTimeout after 30s on shard {i}")
    return "\n".join(rows)


class TestRefusals(unittest.TestCase):
    def test_small_output_is_untouched(self):
        self.assertIsNone(C.compress("hello world"))

    def test_markdown_document_is_untouched(self):
        doc = "\n".join(f"## Section {i}\n\nSome prose about the thing.\n- bullet {i}" for i in range(60))
        self.assertIsNone(C.compress(doc))

    def test_source_listing_is_untouched(self):
        src = "\n".join(f"def function_{i}(arg):\n    return arg + {i}" for i in range(120))
        self.assertIsNone(C.compress(src))

    def test_error_result_is_untouched(self):
        payload = json.dumps({"success": False, "error": "nope: " + "x" * 5000})
        self.assertIsNone(C.compress(payload, tool="terminal"))

    def test_denied_tool_is_untouched(self):
        text = ("def f():\n    pass\n" * 600)
        self.assertIsNone(C.compress(text, tool="skill_view"))


class TestLogs(unittest.TestCase):
    def test_dense_error_log_shrinks_a_lot(self):
        text = log_lines(400, error_every=7)
        shrink = C.compress(text, tool="terminal")
        assert shrink is not None
        self.assertLess(C.byte_len(shrink.text), C.byte_len(text) * 0.45)

    def test_sparse_log_keeps_every_error_verbatim(self):
        noise = "\n".join(f"2026-12-04 21:00:{i % 60:02d},100 INFO heartbeat tick {i}"
                          for i in range(3000))
        errors = "\n".join(
            f"2026-12-04 21:00:{i:02d},900 ERROR payment: card declined for order {1000 + i}"
            for i in range(5)
        )
        text = noise + "\n" + errors
        shrink = C.compress(text, tool="terminal")
        assert shrink is not None
        for line in errors.splitlines():
            self.assertIn(line, shrink.text)
        self.assertLess(C.byte_len(shrink.text), C.byte_len(text) * 0.10)

    def test_budget_trim_is_announced(self):
        text = log_lines(4000, error_every=4)
        shrink = C.compress(text, tool="terminal")
        assert shrink is not None
        self.assertLessEqual(C.byte_len(shrink.text), C.MAX_SUMMARY_BYTES + 400)
        self.assertIn("dropped to fit", shrink.text)

    def test_traceback_survives(self):
        text = log_lines(80) + "\nTraceback (most recent call last):\n" \
            '  File "/x/app.py", line 42, in main\n    run()\nValueError: bad thing\n'
        shrink = C.compress(text + "\n" + "2026-12-04 21:00:00,000 INFO done\n" * 200)
        assert shrink is not None
        self.assertIn('File "/x/app.py", line 42, in main', shrink.text)
        self.assertIn("ValueError: bad thing", shrink.text)


class TestTests(unittest.TestCase):
    def test_summary_and_failure_survive(self):
        body = ["collecting ..."] * 40
        body += [f"tests/test_x.py::test_{i} PASSED [ {i}%]" for i in range(40)]
        body += [
            "tests/test_y.py::test_bad FAILED [ 90%]",
            "E   assert 3 == 4",
            "E    +  where 3 = add(1, 2)",
            "=== 39 passed, 1 failed in 2.31s ===",
        ]
        shrink = C.compress("\n".join(body))
        assert shrink is not None
        self.assertIn("1 failed", shrink.text)
        self.assertIn("test_bad FAILED", shrink.text)
        self.assertIn("assert 3 == 4", shrink.text)
        self.assertNotIn("collecting ...", shrink.text)

    def test_count_is_never_rounded(self):
        body = [f"tests/test_x.py::test_{i} PASSED" for i in range(1999)]
        body.append("=== 1999 passed in 41.7s ===")
        shrink = C.compress("\n".join(body))
        if shrink is not None:
            self.assertIn("1999 passed", shrink.text)


class TestJson(unittest.TestCase):
    def test_array_of_objects_keeps_count_and_keys(self):
        rows = [{"id": i, "name": f"item-{i}", "kind": "x", "score": i * 2} for i in range(300)]
        shrink = C.compress(json.dumps(rows))
        assert shrink is not None
        self.assertIn("300 objects", shrink.text)
        self.assertIn("id, name, kind, score", shrink.text)
        self.assertIn('kind="x"', shrink.text)  # constant field stated once
        self.assertLess(C.byte_len(shrink.text), 1200)

    def test_broken_json_is_not_guessed(self):
        self.assertIsNone(C.compress('{"a": [1,2,' + '"x"' * 3000))

    def test_read_file_envelope_keeps_structure(self):
        payload = "\n".join(f"{i}|2026-12-04 21:00:{i % 60:02d} ERROR boom {i}" for i in range(1, 400))
        envelope = json.dumps({
            "success": True, "path": "/var/log/app.log", "content": payload,
            "total_lines": 399, "file_size": 20000, "truncated": False,
        })
        shrink = C.compress(envelope, tool="read_file", args={"path": "/var/log/app.log"})
        assert shrink is not None
        data = json.loads(shrink.text)
        self.assertEqual(data["path"], "/var/log/app.log")
        self.assertEqual(data["total_lines"], 399)
        self.assertEqual(data["file_size"], 20000)
        self.assertIn("ERROR boom 42", data["content"])
        self.assertIn("saver-tokens", data["_saver"])

    def test_envelope_is_never_collapsed_to_a_key_list(self):
        """The regression that ate a 2 KB file: wrapper summarised as "8 keys"."""
        payload = "\n".join(f"{i}|x = {i}" for i in range(1, 200))
        envelope = json.dumps({"success": True, "path": "/x.json", "content": payload,
                               "total_lines": 199, "file_size": 9000})
        shrink = C.compress(envelope, tool="read_file", args={"path": "/x.json"})
        if shrink is not None:
            self.assertNotIn("keys:", shrink.text)
            self.assertIn("x = 199", shrink.text)

    def test_source_read_is_never_touched(self):
        src = "\n".join(f"{i}|def f{i}(x): return x" for i in range(1, 500))
        envelope = json.dumps({"success": True, "path": "/x.py", "content": src,
                               "total_lines": 499, "file_size": 12000})
        self.assertIsNone(C.compress(envelope, tool="read_file", args={"path": "/x.py"}))

    def test_search_envelope_drops_duplicate_matches(self):
        rows = [{"path": f"/d/f{i}.py", "line": i, "content": "def f"} for i in range(50)]
        text_block = "\n".join(f"/d/f{i}.py\n  {i}: def f" for i in range(50))
        envelope = json.dumps({"success": True, "total_count": 50, "results": text_block,
                               "matches": rows})
        shrink = C.compress(envelope, tool="search_files", args={})
        assert shrink is not None
        data = json.loads(shrink.text)
        self.assertNotIn("matches", data)
        self.assertEqual(data["total_count"], 50)
        self.assertIn("same rows are in `results`", data["_saver"])
        self.assertIn("/d/f49.py", data["results"])


class TestDiff(unittest.TestCase):
    def _diff(self) -> str:
        lines = ["commit abc123", "Author: someone", "",
                 "    fix(thing): the commit message is payload",
                 "diff --git a/a.py b/a.py", "index 111..222 100644",
                 "--- a/a.py", "+++ b/a.py", "@@ -1,20 +1,20 @@"]
        for i in range(40):
            lines.append(f" context line {i} padded to keep this file over the size floor")
        lines += ["-old = 1", "+new = 2", " tail context", " more tail", "@@ -40,3 +40,3 @@"]
        lines += [f" hunk context {i} padded so the second hunk looks real" for i in range(28)]
        lines += ["-removed()", "+added()"]
        return "\n".join(lines)

    def test_changed_lines_and_commit_header_survive(self):
        shrink = C.compress(self._diff())
        assert shrink is not None
        self.assertIn("+new = 2", shrink.text)
        self.assertIn("-old = 1", shrink.text)
        self.assertIn("+added()", shrink.text)
        self.assertIn("fix(thing): the commit message is payload", shrink.text)
        self.assertIn("diff --git a/a.py b/a.py", shrink.text)

    def test_context_is_trimmed(self):
        shrink = C.compress(self._diff())
        assert shrink is not None
        self.assertNotIn(" context line 5 padded", shrink.text)
        self.assertLess(C.byte_len(shrink.text), C.byte_len(self._diff()))

    def test_hunk_headers_are_kept_exactly(self):
        shrink = C.compress(self._diff())
        assert shrink is not None
        self.assertIn("@@ -40,3 +40,3 @@", shrink.text)


class TestPaths(unittest.TestCase):
    def test_prefix_elision_is_lossless(self):
        base = "/home/u/.dotfiles/config/hermes/plugins/saver-tokens/src/"
        paths = [f"{base}module_{i}.py" for i in range(200)]
        shrink = C.compress("\n".join(paths))
        assert shrink is not None
        prefix = shrink.text.split("`")[1]
        self.assertTrue(prefix.endswith("/"))
        for path in paths:
            self.assertIn(path[len(prefix):], shrink.text)

    def test_indentation_is_not_treated_as_a_prefix(self):
        src = "\n".join("    " + f"value_{i} = {i}" for i in range(300))
        shrink = C.compress(src)
        if shrink is not None:
            self.assertNotIn("path list", shrink.text)


class TestSystemd(unittest.TestCase):
    def test_failing_unit_survives_boring_rows_do_not(self):
        rows = ["UNIT LOAD ACTIVE SUB DESCRIPTION"]
        rows += [f"unit-{i}.service loaded active running Thing number {i}" for i in range(60)]
        rows.append("broken.service loaded failed failed The one that matters")
        shrink = C.compress("\n".join(rows))
        assert shrink is not None
        self.assertIn("broken.service", shrink.text)
        self.assertIn("failed=1", shrink.text)
        self.assertNotIn("unit-3.service", shrink.text)


class _FakeCtx:
    def __init__(self, config=None):
        self._config = config or {}

    def get_config(self, key, default=None):
        return self._config.get(key, default)

    def register_hook(self, *a, **k):
        return None

    def register_command(self, *a, **k):
        return None


class TestHooks(unittest.TestCase):
    """The hook layer: notes, spill, ledger, idempotence."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["HERMES_HOME"] = self.tmp.name
        import importlib

        import __init__ as plugin  # noqa: PLC0415

        self.plugin = importlib.reload(plugin)
        self.plugin._CTX = _FakeCtx()

    def tearDown(self):
        os.environ.pop("HERMES_HOME", None)
        self.tmp.cleanup()

    def test_note_names_a_file_that_exists(self):
        text = log_lines(400)
        out = self.plugin.on_tool_result(tool_name="terminal", args={}, result=text)
        assert out is not None
        self.assertIn("[saver-tokens:", out)
        path = out.rsplit("full: ", 1)[-1].rstrip("]")
        self.assertTrue(Path(path).exists(), path)
        self.assertEqual(Path(path).read_text(), text)

    def test_second_pass_does_not_recompress(self):
        out = self.plugin.on_tool_result(tool_name="terminal", args={}, result=log_lines(400))
        assert out is not None
        self.assertIsNone(self.plugin.on_tool_result(tool_name="terminal", args={}, result=out))

    def test_ledger_records_the_win(self):
        self.plugin.on_tool_result(tool_name="terminal", args={}, result=log_lines(400))
        data = self.plugin.read_ledger()
        self.assertEqual(data["totals"]["calls"], 1)
        self.assertGreater(data["totals"]["before"], data["totals"]["after"])
        self.assertIn("saver-tokens", self.plugin.report())

    def test_exception_never_escapes(self):
        self.assertIsNone(self.plugin.on_tool_result(tool_name="x", args=None, result=None))

    def test_json_envelope_note_rides_inside(self):
        payload = "\n".join(f"{i}|2026-12-04 21:00:{i % 60:02d} ERROR boom {i}" for i in range(1, 400))
        envelope = json.dumps({"success": True, "path": "/v/app.log", "content": payload,
                               "total_lines": 399, "file_size": 20000})
        out = self.plugin.on_tool_result(tool_name="read_file", args={"path": "/v/app.log"},
                                         result=envelope)
        assert out is not None
        data = json.loads(out)  # still valid JSON: nothing appended outside
        self.assertIn("saver-tokens", data["_saver"])
        self.assertEqual(data["path"], "/v/app.log")

    def test_rules_are_injected_once(self):
        first = self.plugin.on_pre_llm_call(session_id="s", conversation_history=[])
        assert first is not None
        self.assertIn("context", first)
        history = [{"role": "user", "content": first["context"]}]
        self.assertIsNone(self.plugin.on_pre_llm_call(session_id="s", conversation_history=history))

    def test_disable_switch_is_respected(self):
        self.plugin._CTX = _FakeCtx({"compress.enabled": False})
        self.assertIsNone(self.plugin.on_tool_result(tool_name="terminal", args={},
                                                     result=log_lines(400)))

    def test_terminal_hook_declines_short_failure(self):
        out = self.plugin.on_terminal_output(command="x", output="boom\n" * 100, returncode=1)
        self.assertIsNone(out)


class TestListings(unittest.TestCase):
    """The three shape-specific passes added for inventories and trees."""

    def test_name_version_keeps_every_name_and_drops_versions(self):
        rows = [f"pkg-{i} 1.{i}.0-{i % 3}" for i in range(120)]
        names = {r.split()[0] for r in rows}
        shrink = C.compress("\n".join(rows))
        assert shrink is not None
        self.assertEqual(shrink.kind, "names")
        for name in names:
            self.assertIn(name, shrink.text)
        self.assertNotIn("1.7.0-1", shrink.text)

    def test_two_column_prose_is_not_an_inventory(self):
        rows = [f"word{i} definition{i}" for i in range(120)]
        shrink = C.compress("\n".join(rows))
        if shrink is not None:
            self.assertNotEqual(shrink.kind, "names")

    def test_repeated_metric_column_is_not_an_inventory(self):
        rows = [f"cpu {i % 90 + 1}.5" for i in range(120)]
        shrink = C.compress("\n".join(rows))
        if shrink is not None:
            self.assertNotEqual(shrink.kind, "names")

    def test_path_list_groups_by_directory(self):
        paths = [f"/home/u/proj/dirs/d{sub}/file_{i}.py"
                 for sub in range(12) for i in range(6)]
        shrink = C.compress("\n".join(paths))
        assert shrink is not None
        self.assertIn("directories", shrink.text)
        self.assertLess(C.byte_len(shrink.text), C.byte_len("\n".join(paths)) * 0.75)

    def test_size_list_groups_by_directory(self):
        rows = [f"{i % 900 + 1}.0K\t/home/u/proj/dirs/d{sub}/blob{i}" for sub in range(10) for i in range(12)]
        shrink = C.compress("\n".join(rows))
        assert shrink is not None
        self.assertEqual(shrink.kind, "sizes")
        self.assertIn("total", shrink.text)

    def test_single_directory_paths_keep_every_name(self):
        base = "/home/u/.dotfiles/config/hermes/plugins/saver-tokens/"
        paths = [f"{base}module_{i}.py" for i in range(200)]
        shrink = C.compress("\n".join(paths))
        assert shrink is not None
        self.assertNotIn("directories:", shrink.text)
        for path in paths:
            self.assertIn(path[len(base):], shrink.text)


if __name__ == "__main__":
    unittest.main()
