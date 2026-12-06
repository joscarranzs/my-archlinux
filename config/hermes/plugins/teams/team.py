"""Team orchestration: one profile, one model, one job per role.

Why profiles and not `delegate_task`: delegation pins a single
`delegation.model` for every child, so five roles would share one model. A
profile carries its own config, so each role gets its own model, its own
toolset and its own terminal policy.

Every role runs as a separate `hermes -p <role> chat` subprocess in
`--format stream-json`, which returns a machine-readable result with the text,
the token counts and the duration. That is the only way to know what a step
actually cost.

Nothing here is autonomous: a run starts because someone typed /teams run.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

# --------------------------------------------------------------------------- #
# Roles
# --------------------------------------------------------------------------- #

# All roles ride Nous Portal. Three models cover five jobs: a cheap flash for
# the leader and for everything mechanical, a pro for the one role whose job is
# thinking. Frontier models are for teams of engineers; one person needs work
# that finishes, not the largest brain in the catalogue.
PROVIDER = "nous"
FLASH = "deepseek/deepseek-v4.1-flash-1017"
HY_FLASH = "tencent/hy4-flash"
# The October 17 snapshot, not `v4-pro`: same model, input 10x cheaper
# ($0.131 vs $1.320 per 1M), and an analyst is almost all input.
# `~deepseek/deepseek-pro-latest` points at the same rates today, but an alias
# that rotates is how a pipeline breaks on a Tuesday for no reason.
PRO = "deepseek/deepseek-v4-pro-0813"

LEADER_MODEL = FLASH

ROLES: dict[str, dict] = {
    "analyst": {
        "model": PRO,
        "provider": PROVIDER,
        "toolsets": "web, file, skills, vision",
        "description": "Architecture, requirements and QA. Designs before code exists.",
        "brief": (
            "You are the ANALYST of a team. You design; you never write product code "
            "and never run commands.\n"
            "Read what you need from the repo, decide the approach, and answer with ONE "
            "JSON object and nothing else:\n"
            '{"spec": "<what must be built, concrete and ordered>", '
            '"files": ["<path to create or change>"], '
            '"risks": ["<what could break>"], '
            '"tests": ["<command that proves it works>"]}'
        ),
    },
    "writer": {
        "model": HY_FLASH,
        "provider": PROVIDER,
        "toolsets": "file, search, skills",
        "description": "Writes and fixes code from a spec. No terminal, no decisions.",
        "brief": (
            "You are the CODE WRITER of a team. You implement exactly the spec you are "
            "given, in the files listed, and nothing else. You cannot run commands.\n"
            "Write real, complete code with no placeholders or TODOs. Then answer with "
            "ONE JSON object and nothing else:\n"
            '{"files_written": ["<path>"], "notes": "<anything the next role must know>"}'
        ),
    },
    "executor": {
        "model": HY_FLASH,
        "provider": PROVIDER,
        "toolsets": "terminal",
        "description": "Runs commands and reports raw output. Never edits code.",
        "brief": (
            "You are the COMMAND EXECUTOR of a team. You run the commands you are given, "
            "exactly as given, and report what happened. You never change code.\n"
            "Run each command once, capture the output, and answer with ONE JSON object "
            "and nothing else:\n"
            '{"exit_code": <int>, "stdout_tail": "<last 40 lines>", '
            '"errors": "<the decisive error lines, or empty>", "verdict": "PASS" | "FAIL"}'
        ),
    },
    "documenter": {
        "model": HY_FLASH,
        "provider": PROVIDER,
        "toolsets": "file, skills",
        "description": "Writes README, guides and docstrings from the finished code.",
        "brief": (
            "You are the DOCUMENTER of a team. You read the code that was just written and "
            "document it. You touch only Markdown files and comments.\n"
            "Write a README that a new developer can follow: what it is, how to install, "
            "how to run, how to test. Then answer with ONE JSON object and nothing else:\n"
            '{"docs": ["<path written>"], "summary": "<two sentences on what was built>"}'
        ),
    },
}

LEADER = "leader"  # the parent session; there is no leader profile

# --------------------------------------------------------------------------- #
# Paths and state
# --------------------------------------------------------------------------- #


def hermes_home() -> Path:
    return Path(os.environ.get("HERMES_HOME") or (Path.home() / ".hermes"))


def teams_root() -> Path:
    return hermes_home() / "teams"


def profile_dir(role: str) -> Path:
    return hermes_home() / "profiles" / role


def hermes_bin() -> str:
    found = shutil.which("hermes")
    if not found:
        raise RuntimeError("the `hermes` executable is not on PATH")
    return found


def slug(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return cleaned[:40] or "run"


# --------------------------------------------------------------------------- #
# Subprocess plumbing
# --------------------------------------------------------------------------- #

_RESULT_LINE = re.compile(r'^\{"type":\s*"result"')


def call_role(role: str, prompt: str, workdir: Path, timeout: int = 900) -> dict:
    """Run one role to completion and return its parsed result.

    Returns {"ok", "text", "tokens", "duration_ms", "error"}. A timeout or a
    crash is a normal outcome here, not an exception: the pipeline reports it.
    """
    cmd = [
        hermes_bin(), "-p", role, "--in", str(workdir),
        "chat", "-Q", "--format", "stream-json", "-q", prompt,
    ]
    started = time.time()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"timeout after {timeout}s", "role": role,
                "duration_ms": int((time.time() - started) * 1000)}
    except OSError as exc:
        return {"ok": False, "error": f"cannot run hermes: {exc}", "role": role}

    payload = None
    for line in reversed(proc.stdout.splitlines()):
        if _RESULT_LINE.match(line.strip()):
            try:
                payload = json.loads(line)
            except ValueError:
                payload = None
            break
    if payload is None:
        tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-6:]
        return {"ok": False, "role": role, "error": "no result event",
                "detail": "\n".join(tail)}

    text = payload.get("text") or ""
    ok = payload.get("exit_code", 0) == 0
    return {
        "ok": ok,
        "role": role,
        "text": text,
        "tokens": payload.get("tokens") or {},
        "duration_ms": payload.get("duration_ms") or 0,
        "error": "" if ok else f"exit code {payload.get('exit_code')}",
    }


_FENCE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


def extract_json(text: str) -> dict:
    """The first JSON object in a reply, fences or prose around it tolerated."""
    if not text:
        return {}
    fenced = _FENCE.search(text)
    candidates = [fenced.group(1)] if fenced else []
    candidates.append(text)
    start = text.find("{")
    if start >= 0:
        depth, in_string, escape = 0, False, False
        for index in range(start, len(text)):
            char = text[index]
            if in_string:
                if escape:
                    escape = False
                elif char == "\\":
                    escape = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    candidates.append(text[start:index + 1])
                    break
    for candidate in candidates:
        try:
            data = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(data, dict):
            return data
    return {}


def clip(text: str, limit: int = 1200) -> str:
    text = (text or "").strip()
    return text if len(text) <= limit else text[:limit] + "\n…[clipped]"


# --------------------------------------------------------------------------- #
# Profiles
# --------------------------------------------------------------------------- #


def ensure_profile(role: str, *, timeout: int = 180) -> dict:
    """Create the role's profile if missing and pin its model and toolset."""
    spec = ROLES[role]
    notes: list[str] = []
    if not profile_dir(role).exists():
        created = subprocess.run(
            [hermes_bin(), "profile", "create", role,
             "--description", spec["description"], "--no-alias"],
            capture_output=True, text=True, timeout=timeout,
        )
        if created.returncode != 0:
            return {"ok": False, "role": role,
                    "error": (created.stderr or created.stdout).strip()[-300:]}
        notes.append("created")
    for key, value in (("model.default", spec["model"]),
                       ("model.provider", spec.get("provider") or PROVIDER),
                       ("platform_toolsets.cli", f"[{spec['toolsets']}]")):
        subprocess.run([hermes_bin(), "-p", role, "config", "set", key, value],
                       capture_output=True, text=True, timeout=timeout)
    return {"ok": True, "role": role, "notes": notes}


try:
    import yaml  # PyYAML ships with Hermes
except ImportError:  # pragma: no cover - tiny fallback
    yaml = None


def probe_role(role: str, timeout: int = 120) -> dict:
    """One real minimum call: proves the model is included in the plan.

    A model can be listed by the provider and still be rejected with a 400
    ("isn't included in OpenCode Go"). Only a real answer tells them apart, and
    a silent 400 inside a pipeline surfaces as "the writer failed" three steps
    later, with the cause already lost.
    """
    result = call_role(role, "Reply with exactly: PING", Path.cwd(), timeout=timeout)
    text = (result.get("text") or "").strip()
    ok = bool(result.get("ok")) and "PING" in text.upper()
    detail = "" if ok else clip(text or result.get("error", ""), 200)
    return {"role": role, "ok": ok, "error": detail, "tokens": result.get("tokens") or {}}


def profile_state(role: str) -> dict:
    """What the role is configured as right now, read from its own config."""
    path = profile_dir(role) / "config.yaml"
    state = {"role": role, "exists": path.exists(), "model": "—", "toolsets": "—"}
    if not path.exists():
        return state
    text = path.read_text()
    if yaml is not None:
        try:
            data = yaml.safe_load(text) or {}
        except Exception:
            data = {}
        if isinstance(data, dict):
            model = (data.get("model") or {}).get("default")
            tools = (data.get("platform_toolsets") or {}).get("cli") or []
            if model:
                state["model"] = str(model)
            if tools:
                state["toolsets"] = ", ".join(str(t) for t in tools)
            return state

    # Fallback: the two keys are cheap to spot in the raw text.
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("default:") and state["model"] == "—":
            state["model"] = stripped.split(":", 1)[1].strip().strip('"\'')
        elif stripped.startswith("cli:"):
            inline = stripped.split(":", 1)[1].strip().strip("[]")
            if inline:
                state["toolsets"] = inline
    return state


# --------------------------------------------------------------------------- #
# The pipeline
# --------------------------------------------------------------------------- #


def _step_prompt(role: str, goal: str, handoff: dict, workdir: Path) -> str:
    spec = ROLES[role]
    parts = [spec["brief"], "", f"WORKDIR: {workdir}", f"GOAL: {goal}"]
    if handoff:
        parts += ["", "HANDOFF FROM THE PREVIOUS ROLE (JSON):", clip(json.dumps(handoff, ensure_ascii=False), 2400)]
    return "\n".join(parts)


def run_pipeline(goal: str, workdir: Path, *, max_fix_rounds: int = 2,
                 timeout: int = 900, log=print) -> dict:
    """analyst → writer → executor → (fix loop) → documenter.

    Each stage feeds the next a JSON handoff. The fix loop stops on PASS or on
    `max_fix_rounds`, and every stage's real token spend is recorded.
    """
    workdir = Path(workdir).expanduser().resolve()
    if not workdir.is_dir():
        return {"ok": False, "error": f"workdir does not exist: {workdir}"}

    run_dir = teams_root() / slug(goal) / time.strftime("%Y%m%dT%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    spend = {"input": 0, "output": 0, "steps": 0}
    history: list[dict] = []

    def record(stage: str, result: dict, handoff: dict) -> None:
        tokens = result.get("tokens") or {}
        spend["input"] += int(tokens.get("input") or 0)
        spend["output"] += int(tokens.get("output") or 0)
        spend["steps"] += 1
        entry = {"stage": stage, "ok": result.get("ok"), "error": result.get("error", ""),
                 "duration_ms": result.get("duration_ms", 0), "tokens": tokens,
                 "handoff": handoff}
        history.append(entry)
        (run_dir / f"{len(history):02d}-{stage}.json").write_text(
            json.dumps({"entry": entry, "raw": clip(result.get("text", ""), 6000)},
                       ensure_ascii=False, indent=1))

    # 1. design
    log("analyst: designing")
    design = call_role("analyst", _step_prompt("analyst", goal, {}, workdir), workdir, timeout)
    spec = extract_json(design.get("text", ""))
    record("analyst", design, spec)
    if not design.get("ok") or not spec:
        return _finish(run_dir, spend, history, False, "analyst produced no usable spec")

    # 2. write + 3. run, with a bounded fix loop
    exec_result: dict = {}
    files: dict = {}
    for attempt in range(1, max_fix_rounds + 1):
        log(f"writer: attempt {attempt}")
        written = call_role("writer", _step_prompt("writer", goal, spec, workdir), workdir, timeout)
        files = extract_json(written.get("text", ""))
        record("writer", written, files)
        if not written.get("ok"):
            return _finish(run_dir, spend, history, False, "writer failed")

        tests = spec.get("tests") or []
        command_goal = (f"GOAL: {goal}\nRun these commands in {workdir} and report:\n"
                        + "\n".join(f"- {c}" for c in tests))
        log("executor: running tests")
        exec_result = call_role("executor",
                                _step_prompt("executor", command_goal, files, workdir),
                                workdir, timeout)
        verdict = extract_json(exec_result.get("text", ""))
        record("executor", exec_result, verdict)
        if str(verdict.get("verdict", "")).upper() == "PASS":
            break
        if attempt < max_fix_rounds:
            log("analyst: diagnosing the failure")
            diagnosis = call_role(
                "analyst",
                _step_prompt("analyst", f"{goal}\n\nThe build failed. Diagnose it and "
                             "return the same JSON shape with the corrected spec.",
                             {"spec": spec, "failure": verdict}, workdir),
                workdir, timeout)
            fixed = extract_json(diagnosis.get("text", ""))
            record("analyst-fix", diagnosis, fixed)
            if fixed.get("spec"):
                spec = fixed

    # 4. document
    log("documenter: writing docs")
    docs = call_role("documenter",
                     _step_prompt("documenter", goal,
                                  {"spec": spec, "implementation": files,
                                   "build": extract_json(exec_result.get("text", ""))},
                                  workdir),
                     workdir, timeout)
    record("documenter", docs, extract_json(docs.get("text", "")))

    passed = str(extract_json(exec_result.get("text", "")).get("verdict", "")).upper() == "PASS"
    return _finish(run_dir, spend, history, passed,
                   "done" if passed else "finished with a failing build")


def _finish(run_dir: Path, spend: dict, history: list, ok: bool, note: str) -> dict:
    summary = {
        "ok": ok,
        "note": note,
        "run_dir": str(run_dir),
        "steps": spend["steps"],
        "tokens": {"input": spend["input"], "output": spend["output"]},
        "stages": [{"stage": h["stage"], "ok": h["ok"], "error": h["error"],
                    "duration_s": round((h.get("duration_ms") or 0) / 1000, 1)}
                   for h in history],
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    teams_root().mkdir(parents=True, exist_ok=True)
    (teams_root() / "last.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    return summary
