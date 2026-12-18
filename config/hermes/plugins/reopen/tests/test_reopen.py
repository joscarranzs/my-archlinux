"""Unit tests for the reopen plugin (stdlib + pytest, no Hermes runtime needed)."""

from __future__ import annotations

import argparse
import contextlib
import sys
import time
from pathlib import Path

import pytest

PLUGIN_DIR = Path(__file__).resolve().parents[1]
if str(PLUGIN_DIR.parent) not in sys.path:
    sys.path.insert(0, str(PLUGIN_DIR.parent))

import reopen  # noqa: E402
from reopen import store  # noqa: E402

GOOD_REPLY = (
    "## Summary\nShort summary.\n\n"
    "## Done\nDid the work and verified it with a command.\n\n"
    "## Remaining\n- one thing\n\n"
    "## Limitations\nNone.\n\n"
    "## References\n- /tmp/file\n"
)


class FakeCtx:
    def __init__(self, reply: str | None = GOOD_REPLY, raises: bool = False):
        self.reply = reply
        self.raises = raises
        self.calls: list[str] = []
        self.sections: dict = {}
        self.hooks: dict = {}
        self.commands: dict = {}
        self.cli: dict = {}

    def side_question(self, token, prompt, *, timeout=15.0):
        self.calls.append(prompt)
        if self.raises:
            raise RuntimeError("lease failed")
        return self.reply

    def register_system_prompt_section(self, section_id, content, **kwargs):
        self.sections[section_id] = (content, kwargs)

    def register_hook(self, name, callback):
        self.hooks[name] = callback

    def register_command(self, name, handler, **kwargs):
        self.commands[name] = (handler, kwargs)

    def register_cli_command(self, name, **kwargs):
        self.cli[name] = kwargs


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(reopen, "_home", lambda: tmp_path)
    monkeypatch.setattr(reopen.store, "transcript", lambda session_id, **kw: [])
    monkeypatch.setattr(reopen, "_session_cwd", lambda: "/tmp/project")
    return tmp_path


# --- shaping --------------------------------------------------------------------------------


def test_fit_keeps_canonical_sections_in_order():
    out = reopen._fit(GOOD_REPLY)
    assert out.index("## Summary") < out.index("## Done") < out.index("## Remaining")
    assert out.index("## Remaining") < out.index("## Limitations") < out.index("## References")


def test_fit_accepts_bold_and_inline_headings():
    raw = "**Summary**\nShort.\n\nDone: Did the thing.\n\n### Remaining\n- one\n- two\n"
    out = reopen._fit(raw)
    assert "## Summary\nShort." in out
    assert "## Done\nDid the thing." in out
    assert "- one\n- two" in out


def test_fit_drops_unknown_headings():
    raw = "## Notes to self\nsecret\n\n## Summary\nkept\n"
    out = reopen._fit(raw)
    assert "secret" not in out
    assert "kept" in out


def test_fit_empty_when_no_schema_sections():
    assert reopen._fit("just a paragraph with no headings") == ""
    assert reopen._fit("") == ""


def test_fit_clamps_paragraph_budget():
    raw = "## Summary\n" + ("word " * 200) + "\n"
    out = reopen._fit(raw)
    body = out.split("\n")[1]
    assert len(body) <= reopen.BUDGETS["summary"] + 1
    assert body.endswith("…")


def test_fit_caps_bullets_and_total():
    refs = "\n".join(f"- {'x' * 400}" for _ in range(30))
    raw = f"## Summary\ns\n\n## Remaining\n" + "\n".join("- item" for _ in range(20))
    raw += f"\n\n## References\n{refs}\n"
    out = reopen._fit(raw)
    assert len(out) <= reopen.MAX_NOTE_CHARS
    assert out.count("\n- ") <= 8 + 16
    assert all(len(line) <= 162 for line in out.splitlines() if line.startswith("- "))
    assert "## References" in out


def test_clamp_cuts_on_word_boundary():
    out = reopen._clamp("alpha beta gamma delta", 12)
    assert out == "alpha beta…"


def test_clean_strips_markdown_and_clamps():
    assert reopen._clean("**bold** `code`  spaced", 80) == "bold code spaced"
    assert len(reopen._clean("x" * 50, 10)) == 11


def test_lead_takes_first_sentence_until_meaningful():
    text = "Ok. Yes. The real point starts here and has enough characters to count."
    out = reopen._lead(text, 120)
    assert out.startswith("Ok. Yes. The real point")


def test_is_synthetic_detects_oob_marker():
    assert reopen._is_synthetic("[OUT-OF-BAND USER MESSAGE] hi")
    assert not reopen._is_synthetic("Quiero expresar que algo pasa")


# --- note files -----------------------------------------------------------------------------


def test_write_note_stamps_and_strips_leading_comments(home):
    assert reopen.write_note("<!-- old -->\n\n## Summary\nX\n") is True
    text = reopen.note_path().read_text(encoding="utf-8")
    assert "<!-- session reopen," in text
    assert text.count("<!--") == 1
    assert "## Summary" in text
    assert list(home.glob("*.tmp")) == []


def test_write_note_refuses_manual_sentinel(home):
    reopen.note_path().write_text("<!-- manual -->\n\n# Mine\n", encoding="utf-8")
    assert reopen.write_note("## Summary\nmodel\n") is False
    assert reopen.note_path().read_text(encoding="utf-8").startswith("<!-- manual -->")


def test_write_note_empty_returns_false(home):
    assert reopen.write_note("   ") is False
    assert not reopen.note_path().exists()


def test_atomic_write_leaves_no_temp_files(home):
    target = home / "file.txt"
    reopen._atomic_write(target, "content")
    assert target.read_text(encoding="utf-8") == "content"
    assert sorted(p.name for p in home.iterdir()) == ["file.txt"]


def test_state_roundtrip(home):
    reopen._save_state(session_id="s1", turns=2)
    state = reopen._state()
    assert state["session_id"] == "s1"
    assert state["turns"] == 2
    assert "updated" in state


# --- summarise and /scribe ------------------------------------------------------------------


def test_summarize_writes_note_and_resets_attempts(home):
    reopen._save_state(note_attempts=3)
    ctx = FakeCtx()
    out = reopen._summarize(ctx, "sess-1", "tok")
    assert "## Summary" in out
    assert "## Summary" in reopen.read_note()
    state = reopen._state()
    assert state["note_source"] == "model"
    assert state["note_session"] == "sess-1"
    assert state["note_attempts"] == 0


def test_summarize_failure_keeps_previous_note(home):
    reopen.write_note("## Summary\nold\n")
    ctx = FakeCtx(reply="no sections here")
    assert reopen._summarize(ctx, "sess-1", "tok") == ""
    assert "old" in reopen.read_note()
    assert reopen._state()["note_attempts"] == 1


def test_summarize_exception_keeps_previous_note(home):
    reopen.write_note("## Summary\nold\n")
    ctx = FakeCtx(raises=True)
    assert reopen._summarize(ctx, "sess-1", "tok") == ""
    assert "old" in reopen.read_note()
    assert reopen._state()["note_attempts"] == 1


def test_summarize_without_token_skips_model(home):
    ctx = FakeCtx()
    assert reopen._summarize(ctx, "sess-1", None) == ""
    assert ctx.calls == []
    assert reopen._state()["note_attempts"] == 1


def test_summarize_manual_note_untouched(home):
    reopen.note_path().write_text("<!-- manual -->\n\n# Mine\n", encoding="utf-8")
    ctx = FakeCtx()
    assert reopen._summarize(ctx, "sess-1", "tok") == ""
    assert reopen.note_path().read_text(encoding="utf-8").startswith("<!-- manual -->")


def test_refresh_reports_written_sections(home):
    ctx = FakeCtx()
    msg = reopen.refresh(ctx, "", "sess-1", "tok")
    assert "Note written by the model" in msg
    assert "Summary, Done, Remaining, Limitations, References" in msg


def test_refresh_fresh_adds_directive(home):
    ctx = FakeCtx()
    msg = reopen.refresh(ctx, "-n", "sess-1", "tok")
    assert ctx.calls and "starts from scratch" in ctx.calls[0]
    assert "Started from zero" in msg
    assert reopen._state()["note_generation"] == "fresh"


def test_refresh_manual_note_skips_model(home):
    reopen.note_path().write_text("<!-- manual -->\n\n# Mine\n", encoding="utf-8")
    ctx = FakeCtx()
    msg = reopen.refresh(ctx, "", "sess-1", "tok")
    assert "manual" in msg.lower()
    assert ctx.calls == []


def test_refresh_failure_reports_previous_stands(home):
    reopen.write_note("## Summary\nold\n")
    ctx = FakeCtx(reply="garbage")
    msg = reopen.refresh(ctx, "", "sess-1", "tok")
    assert "previous one stands" in msg


# --- prompt, ledger and budget --------------------------------------------------------------


def test_prompt_for_truncates_long_ledger(home, monkeypatch):
    monkeypatch.setattr(reopen, "_ledger", lambda session_id, limit=2500: "L" * 6000)
    prompt = reopen._prompt_for("sess-1")
    assert len(prompt) <= reopen.MAX_PROMPT_CHARS
    assert prompt.endswith("L")


def test_prompt_for_fresh_stays_within_lease(home, monkeypatch):
    monkeypatch.setattr(reopen, "_ledger", lambda session_id, limit=2500: "L" * 6000)
    prompt = reopen._prompt_for("sess-1", fresh=True)
    assert len(prompt) <= reopen.MAX_PROMPT_CHARS
    assert prompt.startswith(reopen._FRESH_DIRECTIVE)


def test_prompt_for_keeps_small_ledger(home, monkeypatch):
    monkeypatch.setattr(reopen, "_ledger", lambda session_id, limit=2500: "Session ledger: ok")
    assert "Session ledger: ok" in reopen._prompt_for("sess-1")


def test_ledger_lists_requests_and_omits_middle(home, monkeypatch):
    rows = [{"role": "user", "content": f"ask {i}"} for i in range(1, 21)]
    monkeypatch.setattr(reopen.store, "transcript", lambda session_id, **kw: rows)
    ledger = reopen._ledger("sess-1")
    assert "ask 1" in ledger and "ask 20" in ledger
    assert "4 from the middle omitted" in ledger
    assert "ask 10" not in ledger


def test_ledger_skips_synthetic_and_collects_extras(home, monkeypatch):
    rows = [
        {"role": "user", "content": "[OUT-OF-BAND USER MESSAGE] hidden"},
        {"role": "user", "content": "real request"},
        {"role": "tool", "content": "Error: boom"},
        {"role": "assistant", "content": "see https://example.com/a."},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"function": {"name": "read_file", "arguments": '{"path": "/tmp/a.py"}'}}],
        },
    ]
    monkeypatch.setattr(reopen.store, "transcript", lambda session_id, **kw: rows)
    ledger = reopen._ledger("sess-1")
    assert "hidden" not in ledger
    assert "real request" in ledger
    assert "Files touched: /tmp/a.py" in ledger
    assert "Failures:" in ledger
    assert "https://example.com/a" in ledger


# --- pending session and hermes reopen ------------------------------------------------------


def test_pending_session_reused_when_fresh_and_empty(home, monkeypatch):
    reopen._save_state(pending_id="new-1", pending_at=time.time())
    monkeypatch.setattr(store, "exists", lambda sid: True)
    monkeypatch.setattr(store, "transcript_tail", lambda sid, limit=2: [])
    assert reopen._pending_session(reopen._state()) == "new-1"


def test_pending_session_rejects_expired_or_used(home, monkeypatch):
    reopen._save_state(pending_id="new-1", pending_at=time.time() - 10_000)
    monkeypatch.setattr(store, "exists", lambda sid: True)
    monkeypatch.setattr(store, "transcript_tail", lambda sid, limit=2: [])
    assert reopen._pending_session(reopen._state()) is None

    reopen._save_state(pending_id="new-2", pending_at=time.time())
    monkeypatch.setattr(store, "transcript_tail", lambda sid, limit=2: [{}, {}])
    assert reopen._pending_session(reopen._state()) is None


def test_reopen_cli_without_note_tells_scribe(home, capsys):
    args = argparse.Namespace(name=None, no_delete=False, no_exec=True)
    assert reopen.reopen_cli(args) == 1
    assert "/scribe" in capsys.readouterr().out


def test_reopen_cli_creates_deletes_and_prints_resume(home, monkeypatch, capsys):
    reopen.write_note("## Summary\nS\n")
    reopen._save_state(session_id="old-1")
    monkeypatch.setattr(store, "create_seeded", lambda body, **kw: "new-9")
    deleted: list[str] = []
    monkeypatch.setattr(store, "delete", lambda sid: deleted.append(sid) or True)
    args = argparse.Namespace(name=None, no_delete=False, no_exec=True)
    assert reopen.reopen_cli(args) == 0
    out = capsys.readouterr().out
    assert "new session: new-9" in out
    assert "old session deleted: old-1" in out
    assert "hermes --resume new-9" in out
    assert deleted == ["old-1"]
    assert reopen._state()["pending_id"] == "new-9"


def test_reopen_cli_no_delete_keeps_old(home, monkeypatch, capsys):
    reopen.write_note("## Summary\nS\n")
    reopen._save_state(session_id="old-1")
    monkeypatch.setattr(store, "create_seeded", lambda body, **kw: "new-9")
    monkeypatch.setattr(store, "delete", lambda sid: (_ for _ in ()).throw(AssertionError("called")))
    args = argparse.Namespace(name=None, no_delete=True, no_exec=True)
    assert reopen.reopen_cli(args) == 0
    assert "hermes --resume new-9" in capsys.readouterr().out


def test_reopen_cli_reuses_pending_session(home, monkeypatch, capsys):
    reopen.write_note("## Summary\nS\n")
    reopen._save_state(session_id="old-1", pending_id="pend-1", pending_at=time.time())
    monkeypatch.setattr(store, "exists", lambda sid: True)
    monkeypatch.setattr(store, "transcript_tail", lambda sid, limit=2: [])
    monkeypatch.setattr(store, "create_seeded", lambda body, **kw: (_ for _ in ()).throw(AssertionError("minted")))
    monkeypatch.setattr(store, "delete", lambda sid: True)
    args = argparse.Namespace(name=None, no_delete=False, no_exec=True)
    assert reopen.reopen_cli(args) == 0
    out = capsys.readouterr().out
    assert "reusing the session" in out
    assert reopen._state()["pending_id"] is None


def test_reopen_cli_mint_failure_falls_back(home, monkeypatch, capsys):
    reopen.write_note("## Summary\nS\n")
    monkeypatch.setattr(store, "create_seeded", lambda body, **kw: (_ for _ in ()).throw(RuntimeError("gateway down")))
    args = argparse.Namespace(name=None, no_delete=False, no_exec=True)
    assert reopen.reopen_cli(args) == 0
    err = capsys.readouterr().err
    assert "could not mint" in err
    assert "note kept" in err


# --- registration ---------------------------------------------------------------------------


def test_register_wires_section_hook_command_and_cli(home):
    reopen.write_note("## Summary\nS\n")
    ctx = FakeCtx()
    reopen.register(ctx)
    assert "reopen" in ctx.sections
    section, kwargs = ctx.sections["reopen"]
    assert kwargs["position"] == "after_memory"
    assert section(None) == "## Summary\nS"
    assert "post_llm_call" in ctx.hooks
    assert "scribe" in ctx.commands
    assert "reopen" in ctx.cli

    hook = ctx.hooks["post_llm_call"]
    hook(session_id="s1", model="m", platform="cli")
    state = reopen._state()
    assert state["session_id"] == "s1" and state["turns"] == 1 and state["cwd"] == "/tmp/project"
    hook(session_id="s1")
    assert reopen._state()["turns"] == 2
    hook(session_id="s2")
    assert reopen._state()["turns"] == 1


def test_register_hook_swallows_state_errors(home, monkeypatch):
    ctx = FakeCtx()
    reopen.register(ctx)
    monkeypatch.setattr(reopen, "_save_state", lambda **kw: (_ for _ in ()).throw(OSError("disk full")))
    ctx.hooks["post_llm_call"](session_id="s1", model="m", platform="cli")  # must not raise


def test_register_command_handler_uses_refresh(home):
    ctx = FakeCtx()
    reopen.register(ctx)
    handler, _kwargs = ctx.commands["scribe"]
    msg = handler(raw_args="", session_id="sess-1", side_question_token="tok")
    assert "Note written by the model" in msg
    assert ctx.calls and "Session ledger" not in ctx.calls[0]


# --- store helpers (no Hermes runtime) ------------------------------------------------------


class FakeDB:
    def __init__(self, rows=None):
        self.rows = rows or []
        self.appended: list = []
        self.closed = False

    def append_message(self, *args):
        self.appended.append(args)

    def get_messages(self, session_id, **kwargs):
        if kwargs.get("include_compacted"):
            raise TypeError("old store")
        return list(self.rows)

    def get_session(self, session_id):
        return {"id": session_id}

    def close(self):
        self.closed = True


def _fake_session(db):
    @contextlib.contextmanager
    def _session(read_only=False):
        yield db

    return _session


def test_store_create_seeded_appends_user_message(monkeypatch):
    db = FakeDB()
    monkeypatch.setattr(store, "create_session", lambda **kw: "sid-1")
    monkeypatch.setattr(store, "_session", _fake_session(db))
    assert store.create_seeded("seed text") == "sid-1"
    assert db.appended == [("sid-1", "user", "seed text")]


def test_store_transcript_falls_back_without_flag(monkeypatch):
    db = FakeDB(rows=[{"role": "user", "content": "x"}])
    monkeypatch.setattr(store, "_session", _fake_session(db))
    assert store.transcript("sid-1") == [{"role": "user", "content": "x"}]


def test_store_transcript_keeps_head_and_tail(monkeypatch):
    rows = [{"n": i} for i in range(100)]
    db = FakeDB(rows=rows)
    monkeypatch.setattr(store, "_session", _fake_session(db))
    out = store.transcript("sid-1", max_rows=10)
    assert len(out) == 10
    assert out[0] == {"n": 0} and out[-1] == {"n": 99}
