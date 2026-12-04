"""Tests for improve-prompt. Run with pytest, or `python tests/test_improve_prompt.py`."""

from __future__ import annotations

import pathlib
import sys

PLUGIN_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_DIR.parent))

import importlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402

PKG = PLUGIN_DIR.name.replace("-", "_")
_spec = importlib.util.spec_from_file_location(
    PKG, PLUGIN_DIR / "__init__.py", submodule_search_locations=[str(PLUGIN_DIR)]
)
if _spec is None or _spec.loader is None:  # pragma: no cover - environment guard
    raise ImportError(f"cannot load plugin package at {PLUGIN_DIR}")
mod = importlib.util.module_from_spec(_spec)
sys.modules[PKG] = mod
_spec.loader.exec_module(mod)
an = importlib.import_module(f"{PKG}.analysis")


class FakeUsage:
    """Mimics agent.plugin_llm.PluginLlmUsage: an object, not a dict."""

    def __init__(self) -> None:
        self.input_tokens = 30
        self.output_tokens = 12
        self.total_tokens = 42


class FakeLlm:
    def __init__(self, text: str = "## Goal\nRewrite me properly.") -> None:
        self.text = text
        self.calls: list[dict] = []

    def complete(self, **kwargs):
        self.calls.append(kwargs)

        class R:
            pass

        r = R()
        r.text = self.text
        r.model = "fake-model"
        r.provider = "fake-provider"
        r.usage = FakeUsage()
        return r


class FakeCtx:
    def __init__(self, settings: dict | None = None, llm_text: str = "## Goal\nfixed") -> None:
        self.llm = FakeLlm(llm_text)
        self.settings = settings or {}
        self.tools: list[dict] = []
        self.commands: list[tuple] = []
        self.middleware: list[tuple] = []
        self.aux: list[dict] = []

    def get_config(self, key: str, default=None):
        return self.settings.get(key, default)

    def register_tool(self, **kwargs):
        self.tools.append(kwargs)
        return lambda: None

    def register_command(self, name, handler, description="", args_hint="", **kwargs):
        self.commands.append((name, handler, description))
        return lambda: None

    def register_middleware(self, kind, callback):
        self.middleware.append((kind, callback))
        return lambda: None

    def register_auxiliary_task(self, key, display_name, description, defaults=None, **kwargs):
        self.aux.append({"key": key, "defaults": defaults})
        return lambda: None


# --- deterministic analysis --------------------------------------------------

try:  # pytest isolation; the plain runner clears the cache itself
    import pytest

    @pytest.fixture(autouse=True)
    def _clear_rewrite_cache():
        mod._CACHE.clear()
        yield
        mod._CACHE.clear()

except ImportError:  # pragma: no cover - pytest not installed
    pass


def test_short_message_is_not_improved():
    found = an.analyze("hola")
    assert found.verdict == "skip:short"
    assert not an.should_rewrite(found)


def test_plain_question_is_not_improved():
    found = an.analyze("¿cuántos plugins hay instalados en el sistema ahora mismo?")
    assert found.intent == "question"
    assert found.verdict == "skip:question"


def test_structured_prompt_is_left_alone():
    text = (
        "## Goal\nAdd a --json flag to scripts/report.py\n\n"
        "## Context\nThe script prints a table for humans.\n\n"
        "## Constraints\n- Do not change the default output\n\n"
        "## Output\nJSON on stdout, one object per line.\n\n"
        "## Done when\n`python3 scripts/report.py --json | jq .` exits 0\n"
    )
    found = an.analyze(text)
    assert found.verdict == "skip:already-structured", found.verdict


def test_vague_prompt_is_rewritten():
    found = an.analyze("quiero que arregles eso y que quede más bonito, ya sabes cómo")
    assert found.verdict == "rewrite"
    assert "bonito" in found.vague


def test_scaffold_keeps_the_original_words_verbatim():
    text = "necesito que el panel de batería se vea mejor cuando está al 20%"
    found = an.analyze(text)
    out = an.scaffold(text, found)
    assert text in out
    assert "[TODO:" in out
    assert "## Task" in out


def test_multiple_asks_are_counted():
    found = an.analyze("arregla el lock screen y luego migra los scripts y también documenta el cambio")
    assert found.asks > 1
    assert "## Order" in an.scaffold("arregla el lock y migra los scripts y documenta", found)


def test_empty_text_is_skipped_not_crashed():
    assert an.analyze("").verdict == "skip:short"


# --- plugin behaviour --------------------------------------------------------


def test_analysis_only_makes_no_model_call():
    ctx = FakeCtx()
    out = mod.improve(ctx, "arregla eso que se ve mal y agrega algo bonito", rewrite=False)
    assert out["success"] is True
    assert out["improved"] is None
    assert ctx.llm.calls == []


def test_rewrite_calls_the_auxiliary_task_once():
    ctx = FakeCtx(llm_text="## Goal\nFix the lock screen contrast to 4.5:1.")
    out = mod.improve(ctx, "arregla eso que se ve mal y agrega algo bonito")
    assert out["success"] is True
    assert out["improved"].startswith("## Goal")
    assert len(ctx.llm.calls) == 1
    call = ctx.llm.calls[0]
    assert call["task"] == "improve_prompt"
    assert call["purpose"] == "improve-prompt.rewrite"
    assert "PROMPT START" in call["messages"][-1]["content"]


def test_second_identical_call_is_served_from_cache():
    ctx = FakeCtx()
    text = "arregla eso y que se vea bonito para mañana"
    mod.improve(ctx, text)
    mod.improve(ctx, text)
    assert len(ctx.llm.calls) == 1


def test_fine_prompt_is_returned_unchanged_without_a_call():
    ctx = FakeCtx()
    out = mod.improve(ctx, "hola")
    assert out["improved"] == "hola"
    assert "no rewrite" in out["note"]
    assert ctx.llm.calls == []


def test_empty_prompt_is_an_error_not_a_call():
    ctx = FakeCtx()
    out = mod.improve(ctx, "   ")
    assert out["success"] is False
    assert ctx.llm.calls == []


def test_oversized_prompt_is_refused():
    ctx = FakeCtx()
    out = mod.improve(ctx, "x " * 7000)
    assert out["success"] is False
    assert "cap" in out["error"]


def test_llm_failure_fails_open_with_the_scaffold():
    class Broken(FakeCtx):
        pass

    ctx = Broken()

    def boom(**kwargs):
        raise RuntimeError("provider down")

    ctx.llm.complete = boom
    out = mod.improve(ctx, "arregla eso que se ve mal y agrega algo bonito")
    assert out["success"] is True
    assert out["improved"] is None
    assert "provider down" in out["error"]
    assert "[TODO:" in out["scaffold"]


# --- registration ------------------------------------------------------------


def test_register_wires_tool_command_and_middleware():
    ctx = FakeCtx()
    mod.register(ctx)
    assert [t["name"] for t in ctx.tools] == ["improve_prompt"]
    assert ctx.commands[0][0] == "improve"
    assert ctx.middleware[0][0] == "llm_request"
    assert ctx.aux[0]["key"] == "improve_prompt"
    assert ctx.aux[0]["defaults"]["model"] == "glm-5.3-flash"


def test_command_wraps_the_prompt_in_a_pastable_fence():
    ctx = FakeCtx(llm_text="## Goal\nFix the contrast of the lock screen to 4.5:1.")
    mod.register(ctx)
    out = mod._handle_command("arregla eso que se ve mal y agrega algo bonito")
    lines = out.splitlines()
    assert lines[0].startswith("```"), out
    assert lines[0] == lines[-2] or lines[-2] == lines[0], out
    assert "## Goal" in out
    assert lines[-1].startswith("fake-provider/fake-model"), out
    assert "usage:" not in out  # provenance is one compact line, not four keys


def test_command_bare_prints_only_the_prompt():
    ctx = FakeCtx(llm_text="## Goal\nOnly the text.")
    mod.register(ctx)
    assert mod._handle_command("--bare arregla eso que se ve mal y agrega algo bonito") == "## Goal\nOnly the text."


def test_command_fence_grows_around_embedded_backticks():
    ctx = FakeCtx(llm_text="## Goal\nRun ``python -m x`` then ```shell\nls\n```")
    mod.register(ctx)
    out = mod._handle_command("arregla eso que se ve mal y agrega algo bonito")
    fence = out.splitlines()[0]
    assert len(fence) > 3, out


def test_tool_returns_valid_json_when_usage_is_an_object():
    ctx = FakeCtx(llm_text="## Goal\nFixed.")
    mod.register(ctx)
    raw = mod._handle_tool({"prompt": "arregla eso y que se vea bonito enseguida"})
    parsed = json.loads(raw)  # raises if the usage object leaked through
    assert parsed["improved"] == "## Goal\nFixed."
    assert parsed["usage"]["total_tokens"] == 42


def test_placeholder_heavy_rewrite_is_not_ready():
    ctx = FakeCtx(llm_text="## Goal\n[TODO: what is broken?]\n[TODO: what is 'nice'?]")
    out = mod.improve(ctx, "arregla eso y que se vea bonito enseguida")
    assert out["placeholders"] == 2
    assert out["ready"] is False
    assert "open question" in out["note"]


def test_middleware_keeps_original_when_rewrite_has_todos():
    ctx = FakeCtx(
        settings={"auto.enabled": True},
        llm_text="## Goal\n[TODO: which panel?]\n[TODO: define 'nice']",
    )
    mod.register(ctx)
    handler = ctx.middleware[0][1]
    result = handler(request=_request(":: arregla eso que se ve mal y agrega algo bonito"))
    assert result is not None
    assert result["request"]["messages"][-1]["content"] == "arregla eso que se ve mal y agrega algo bonito"
    assert "trigger stripped" in result["reason"]


def test_default_trigger_is_not_a_bang_command():
    """A leading ! is eaten by the CLI shell mode before any plugin sees it."""
    ctx = FakeCtx(settings={"auto.enabled": True})
    mod.register(ctx)
    handler = ctx.middleware[0][1]
    assert handler(request=_request(":: hola")) is not None
    assert handler(request=_request(":: arregla eso que se ve mal y agrega algo bonito")) is not None
    assert handler(request=_request("!! arregla eso")) is None


def test_trigger_needs_a_space_so_css_is_not_eaten():
    """`::before { color: red }` is code the user pasted, not a rewrite request."""
    ctx = FakeCtx(settings={"auto.enabled": True})
    mod.register(ctx)
    handler = ctx.middleware[0][1]
    assert handler(request=_request("::before { color: red }")) is None
    assert handler(request=_request(":: hover state on the launcher")) is not None
    assert handler(request=_request("::")) is None


def test_skipped_prompt_loses_the_trigger_without_spending_a_call():
    ctx = FakeCtx(settings={"auto.enabled": True})
    mod.register(ctx)
    handler = ctx.middleware[0][1]
    result = handler(request=_request(":: hola"))
    assert result is not None
    assert result["request"]["messages"][-1]["content"] == "hola"
    assert result["reason"] == "improve-prompt trigger stripped"
    assert ctx.llm.calls == []


# --- middleware --------------------------------------------------------------


def _request(content: str) -> dict:
    return {"messages": [{"role": "system", "content": "sys"}, {"role": "user", "content": content}]}


def test_middleware_is_off_by_default():
    ctx = FakeCtx()
    mod.register(ctx)
    handler = ctx.middleware[0][1]
    assert handler(request=_request(":: arregla eso")) is None
    assert ctx.llm.calls == []


def test_middleware_rewrites_only_the_triggered_message():
    ctx = FakeCtx(settings={"auto.enabled": True}, llm_text="## Goal\nRewritten in place.")
    mod.register(ctx)
    handler = ctx.middleware[0][1]
    result = handler(request=_request(":: arregla eso que se ve mal y agrega algo bonito"))
    assert result is not None
    assert result["request"]["messages"][-1]["content"] == "## Goal\nRewritten in place."
    assert result["request"]["messages"][0]["content"] == "sys"
    assert handler(request=_request("arregla eso sin trigger")) is None


def test_middleware_fails_open_on_error():
    ctx = FakeCtx(settings={"auto.enabled": True})
    mod.register(ctx)

    def boom(**kwargs):
        raise RuntimeError("nope")

    ctx.llm.complete = boom
    handler = ctx.middleware[0][1]
    # fail open: the turn survives, the text survives, only our marker goes away
    result = handler(request=_request(":: arregla eso que se ve mal"))
    assert result is not None
    assert result["request"]["messages"][-1]["content"] == "arregla eso que se ve mal"
    assert result["reason"] == "improve-prompt trigger stripped"


def _run_all() -> int:
    failures = 0
    tests = [(name, fn) for name, fn in sorted(globals().items()) if name.startswith("test_")]
    for name, fn in tests:
        mod._CACHE.clear()
        try:
            fn()
            print(f"PASS {name}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL {name}: {exc}")
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"ERROR {name}: {type(exc).__name__}: {exc}")
    print(f"\n{len(tests)} tests, {failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(_run_all())