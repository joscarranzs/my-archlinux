"""Tests for the teams plugin: pure logic, no network, no subprocesses."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import team as T  # noqa: E402


class TestExtractJson(unittest.TestCase):
    def test_plain_object(self):
        self.assertEqual(T.extract_json('{"a": 1}'), {"a": 1})

    def test_fenced_block(self):
        text = 'Here you go:\n```json\n{"spec": "x", "files": ["a.py"]}\n```\nDone.'
        self.assertEqual(T.extract_json(text)["spec"], "x")

    def test_prose_before_and_after(self):
        text = 'Thinking about it... {"verdict": "PASS"} that is all'
        self.assertEqual(T.extract_json(text)["verdict"], "PASS")

    def test_braces_inside_strings_do_not_break_it(self):
        text = '{"notes": "use {curly} braces", "n": 2}'
        data = T.extract_json(text)
        self.assertEqual(data["n"], 2)
        self.assertIn("{curly}", data["notes"])

    def test_nested_objects(self):
        text = '{"spec": {"step": 1}, "risks": []}'
        self.assertEqual(T.extract_json(text)["spec"]["step"], 1)

    def test_garbage_returns_empty_dict(self):
        self.assertEqual(T.extract_json("no json here"), {})
        self.assertEqual(T.extract_json(""), {})


class TestSlug(unittest.TestCase):
    def test_makes_a_safe_directory_name(self):
        self.assertEqual(T.slug("Add /health endpoint!"), "add-health-endpoint")

    def test_never_empty(self):
        self.assertEqual(T.slug("///"), "run")


class TestRoles(unittest.TestCase):
    def test_every_role_pins_a_model_and_a_toolset(self):
        for role, spec in T.ROLES.items():
            self.assertTrue(spec["model"], role)
            self.assertTrue(spec["provider"], role)
            self.assertTrue(spec["toolsets"], role)
            self.assertTrue(spec["brief"], role)

    def test_roles_share_three_models_at_most(self):
        models = {spec["model"] for spec in T.ROLES.values()}
        self.assertLessEqual(len(models), 3, "three models cover five jobs")
        self.assertEqual(T.ROLES["analyst"]["model"], T.PRO, "analysis gets the pro")
        for role in ("writer", "executor", "documenter"):
            self.assertEqual(T.ROLES[role]["model"], T.HY_FLASH)

    def test_executor_cannot_edit_files(self):
        self.assertNotIn("file", T.ROLES["executor"]["toolsets"].split(","))

    def test_writer_cannot_run_commands(self):
        self.assertNotIn("terminal", T.ROLES["writer"]["toolsets"])

class TestPipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self._old_home = os.environ.get("HERMES_HOME")
        os.environ["HERMES_HOME"] = str(self.root / "hermes")
        self.workdir = self.root / "project"
        self.workdir.mkdir()
        self._old_call = T.call_role
        self.calls: list[str] = []

    def tearDown(self):
        T.call_role = self._old_call
        if self._old_home is None:
            os.environ.pop("HERMES_HOME", None)
        else:
            os.environ["HERMES_HOME"] = self._old_home
        self.tmp.cleanup()

    def _fake(self, verdict="PASS"):
        def fake(role, prompt, workdir, timeout=900):
            self.calls.append(role)
            if role == "analyst":
                text = json.dumps({"spec": "build it", "files": ["a.py"], "tests": ["pytest"]})
            elif role == "writer":
                text = json.dumps({"files_written": ["a.py"], "notes": ""})
            elif role == "executor":
                text = json.dumps({"exit_code": 0 if verdict == "PASS" else 1,
                                   "verdict": verdict, "errors": ""})
            else:
                text = json.dumps({"docs": ["README.md"]})
            return {"ok": True, "role": role, "text": text,
                    "tokens": {"input": 100, "output": 10}, "duration_ms": 5}
        return fake

    def test_happy_path_runs_all_roles_once(self):
        T.call_role = self._fake()
        result = T.run_pipeline("build a thing", self.workdir, log=lambda _m: None)
        self.assertTrue(result["ok"])
        self.assertEqual(self.calls, ["analyst", "writer", "executor", "documenter"])
        self.assertEqual(result["tokens"]["input"], 400)

    def test_failing_build_triggers_a_fix_round(self):
        T.call_role = self._fake(verdict="FAIL")
        result = T.run_pipeline("build a thing", self.workdir, max_fix_rounds=2,
                                log=lambda _m: None)
        self.assertFalse(result["ok"])
        # one design + one diagnosis, and the writer runs twice
        self.assertEqual(self.calls.count("analyst"), 2)
        self.assertEqual(self.calls.count("writer"), 2)
        self.assertIn("analyst-fix", [s["stage"] for s in result["stages"]])

    def test_run_leaves_a_summary_on_disk(self):
        T.call_role = self._fake()
        result = T.run_pipeline("build a thing", self.workdir, log=lambda _m: None)
        summary = Path(result["run_dir"]) / "summary.json"
        self.assertTrue(summary.exists())
        self.assertTrue((T.teams_root() / "last.json").exists())

    def test_missing_workdir_is_refused_before_any_spend(self):
        T.call_role = self._fake()
        result = T.run_pipeline("x", self.root / "nope", log=lambda _m: None)
        self.assertFalse(result["ok"])
        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
