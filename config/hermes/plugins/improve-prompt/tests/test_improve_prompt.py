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

VAGUE = "arregla eso que se ve mal y agrega algo bonito"
FENCE = "```bash\nls -la | grep -i hermes\n```"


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
        self.injected: list[str] = []
        self.inject_ok = True

    def get_config(self, key: str, default=None):
        return self.settings.get(key, default)

    def set_config(self, key: str, value) -> None:
        self.settings[key] = value

    def inject_message(self, content, role="user", **kwargs):
        if not self.inject_ok:
            return False
        self.injected.append(content)
        return True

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


def _request(content: str) -> dict:
    return {"messages": [{"role": "system", "content": "sys"}, {"role": "user", "content": content}]}


try:  # pytest isolation; the plain runner clears the cache itself
    import pytest

    @pytest.fixture(autouse=True)
    def _clear_rewrite_cache():
        mod._CACHE.clear()
        yield
        mod._CACHE.clear()

except ImportError:  # pragma: no cover - pytest not installed
    pass


# --- deterministic analysis --------------------------------------------------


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


def test_the_polish_prompt_keeps_the_structure() -> None:
    """Grammar, spelling and coherence; the author's own structure survives."""
    prompt = mod.SYSTEM_POLISH
    assert "Keep the author's structure" in prompt
    assert "spelling, accents, punctuation, grammar" in prompt
    assert "Output only the polished text" in prompt
    for stale in ("## Contexto", "## Tarea", "[Contexto]", "[Tarea]"):
        assert stale not in prompt, f"{stale} is a shape this plugin no longer builds"


def test_the_rewrite_prompt_may_reorganise_but_may_not_invent() -> None:
    """The rewrite door: reorder and split for clarity, add nothing."""
    prompt = mod.build_system("formal", "rewrite")
    assert "Do not mirror their sentence order" in prompt
    assert "Sound human" in prompt
    assert "Never add a requirement" in prompt
    assert "byte for byte" in prompt
    assert "{tone}" not in prompt, "the register is always substituted"
    assert "{filler}" not in prompt, "the filler line is always substituted"
    for stale in ("## Contexto", "## Tarea", "[Contexto]", "[Tarea]"):
        assert stale not in prompt, f"{stale} is a shape this plugin no longer builds"


def test_multiple_asks_are_counted():
    found = an.analyze("arregla el lock screen y luego migra los scripts y también documenta el cambio")
    assert found.asks > 1


def test_empty_text_is_skipped_not_crashed():
    assert an.analyze("").verdict == "skip:short"


# --- code is a payload -------------------------------------------------------


def test_fenced_and_inline_code_are_extracted():
    text = f"mira esto {FENCE} y tambien `uv run pytest -q`"
    blocks = an.extract_code(text)
    assert FENCE in blocks
    assert "`uv run pytest -q`" in blocks


def test_code_is_preserved_when_it_survives_verbatim():
    rewrite = f"## Goal\nFix it.\n\n## Context\n{FENCE}\n"
    intact, missing = an.code_preserved(f"arregla esto\n\n{FENCE}", rewrite)
    assert intact is True
    assert missing == []


def test_reindented_code_is_not_preserved():
    original = "arregla esto\n\n```python\ndef f():\n    return 1\n```"
    rewrite = "```python\ndef f():\nreturn 1\n```"
    intact, missing = an.code_preserved(original, rewrite)
    assert intact is False
    assert len(missing) == 1


def test_dropped_inline_code_is_not_preserved():
    intact, missing = an.code_preserved("corre `make test` antes de seguir", "run the tests first")
    assert intact is False
    assert missing == ["`make test`"]


def test_inline_code_containing_a_command_is_not_a_fence():
    blocks = an.extract_code("usa `git commit -m 'x'` y ya")
    assert blocks == ["`git commit -m 'x'`"]


def test_indented_code_block_is_code_too():
    original = "arregla esto\n\n    def f():\n        return 1\n"
    assert an.extract_code(original) == ["    def f():\n        return 1"]
    assert an.code_preserved(original, "run this\n\n    def f():\n        return 1\n")[0] is True
    assert an.code_preserved(original, "    def f():\n        return 2\n")[0] is False


def test_a_duplicated_block_must_survive_twice():
    block = "`git status`"
    intact, missing = an.code_preserved(f"corre {block} y luego {block}", "run `git status` once")
    assert intact is False
    assert missing == [block]


# --- plugin behaviour --------------------------------------------------------


def test_analysis_only_makes_no_model_call():
    ctx = FakeCtx()
    out = mod.improve(ctx, "arregla eso que se ve mal y agrega algo bonito", rewrite=False)
    assert out["success"] is True
    assert out["improved"] is None
    assert ctx.llm.calls == []


def test_rewrite_calls_the_auxiliary_task_once():
    ctx = FakeCtx(llm_text="## Goal\nFix the lock screen contrast to 4.5:1.")
    out = mod.improve(ctx, VAGUE)
    assert out["success"] is True
    assert out["improved"].startswith("## Goal")
    assert len(ctx.llm.calls) == 1
    call = ctx.llm.calls[0]
    assert call["task"] == "improve_prompt"
    assert call["purpose"] == "improve-prompt.rewrite"
    assert "TEXT START" in call["messages"][-1]["content"]


def test_the_model_is_told_to_rewrite_prose_only():
    ctx = FakeCtx()
    mod.improve(ctx, VAGUE)
    system = ctx.llm.calls[0]["messages"][0]["content"]
    user = ctx.llm.calls[0]["messages"][-1]["content"]
    assert "byte for byte" in system
    assert "Code policy" in user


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


def test_llm_failure_fails_open_with_the_original_text():
    ctx = FakeCtx()

    def boom(**kwargs):
        raise RuntimeError("provider down")

    ctx.llm.complete = boom
    out = mod.improve(ctx, VAGUE)
    assert out["success"] is True
    assert out["improved"] is None
    assert "provider down" in out["error"]
    assert "original text stands" in out["note"]


def test_rewrite_that_keeps_code_is_ready():
    text = f"{VAGUE}\n\n{FENCE}"
    ctx = FakeCtx(llm_text=f"## Goal\nFix the panel.\n\n## Context\n{FENCE}")
    out = mod.improve(ctx, text)
    assert out["code_blocks"] == 1
    assert out["code_intact"] is True
    assert out["ready"] is True


def test_rewrite_that_edits_code_is_never_ready():
    text = f"{VAGUE}\n\n{FENCE}"
    ctx = FakeCtx(llm_text="## Goal\nFix the panel.\n\n```bash\nls -la|grep -i hermes\n```")
    out = mod.improve(ctx, text)
    assert out["code_intact"] is False
    assert out["ready"] is False
    assert "code block" in out["note"]


def test_placeholder_heavy_rewrite_is_not_ready():
    ctx = FakeCtx(llm_text="## Goal\n[TODO: what is broken?]\n[TODO: what is 'nice'?]")
    out = mod.improve(ctx, "arregla eso y que se vea bonito enseguida")
    assert out["placeholders"] == 2
    assert out["ready"] is False
    assert "open question" in out["note"]


# --- registration ------------------------------------------------------------


def test_register_wires_tool_command_and_middleware():
    ctx = FakeCtx()
    mod.register(ctx)
    assert [t["name"] for t in ctx.tools] == ["improve_prompt"]
    assert [c[0] for c in ctx.commands] == ["improve", "autoimprove"]
    assert ctx.middleware[0][0] == "llm_request"
    assert ctx.aux[0]["key"] == "improve_prompt"
    assert ctx.aux[0]["defaults"]["model"] == "claude-haiku-5-5"


def test_tool_returns_valid_json_when_usage_is_an_object():
    ctx = FakeCtx(llm_text="## Goal\nFixed.")
    mod.register(ctx)
    raw = mod._handle_tool({"prompt": "arregla eso y que se vea bonito enseguida"})
    parsed = json.loads(raw)  # raises if the usage object leaked through
    assert parsed["improved"] == "## Goal\nFixed."
    assert parsed["usage"]["total_tokens"] == 42


# --- middleware --------------------------------------------------------------


def test_middleware_rewrites_without_any_trigger():
    ctx = FakeCtx(llm_text="## Goal\nRewritten in place.")
    mod.register(ctx)
    handler = ctx.middleware[0][1]
    result = handler(request=_request(VAGUE))
    assert result is not None
    assert result["request"]["messages"][-1]["content"] == "## Goal\nRewritten in place."
    assert result["request"]["messages"][0]["content"] == "sys"
    assert result["reason"] == "improve-prompt rewrite"


def test_middleware_can_be_turned_off():
    ctx = FakeCtx(settings={"auto.enabled": False})
    mod.register(ctx)
    handler = ctx.middleware[0][1]
    assert handler(request=_request(VAGUE)) is None
    assert ctx.llm.calls == []


def test_middleware_leaves_short_and_structured_messages_alone():
    ctx = FakeCtx()
    mod.register(ctx)
    handler = ctx.middleware[0][1]
    assert handler(request=_request("hola")) is None
    assert handler(request=_request(
        "## Goal\nFix the badge\n## Output\ndiff\n## Done when\npytest passes"
    )) is None
    assert ctx.llm.calls == []


def test_middleware_ignores_a_trailing_tool_message():
    ctx = FakeCtx()
    mod.register(ctx)
    handler = ctx.middleware[0][1]
    assert handler(request={"messages": [{"role": "tool", "content": "ok"}]}) is None


def test_middleware_keeps_the_original_when_the_rewrite_edits_code():
    text = f"{VAGUE}\n\n{FENCE}"
    ctx = FakeCtx(llm_text="## Goal\nFix it.\n\n```bash\nls -la|grep hermes\n```")
    mod.register(ctx)
    handler = ctx.middleware[0][1]
    assert handler(request=_request(text)) is None  # untouched, no silent code edit


def test_middleware_keeps_original_when_rewrite_has_todos():
    ctx = FakeCtx(llm_text="## Goal\n[TODO: which panel?]\n[TODO: define 'nice']")
    mod.register(ctx)
    handler = ctx.middleware[0][1]
    assert handler(request=_request(VAGUE)) is None


def test_middleware_fails_open_on_error():
    ctx = FakeCtx()
    mod.register(ctx)

    def boom(**kwargs):
        raise RuntimeError("nope")

    ctx.llm.complete = boom
    handler = ctx.middleware[0][1]
    assert handler(request=_request(VAGUE)) is None  # the turn survives untouched


def test_middleware_never_touches_oversized_messages():
    ctx = FakeCtx()
    mod.register(ctx)
    handler = ctx.middleware[0][1]
    assert handler(request=_request("arregla esto ya " * 1000)) is None
    assert ctx.llm.calls == []


def test_command_is_registered_under_improve():
    ctx = FakeCtx()
    mod.register(ctx)
    names = [c[0] for c in ctx.commands]
    assert "improve" in names, names


def test_command_without_args_shows_usage_and_calls_nothing():
    ctx = FakeCtx()
    mod.register(ctx)
    handler = dict((c[0], c[1]) for c in ctx.commands)["improve"]
    assert handler("") == mod.COMMAND_USAGE
    assert ctx.llm.calls == []
    assert ctx.injected == []


def test_autoimprove_reports_state_and_flips_the_gate():
    ctx = FakeCtx(settings={"auto.enabled": True})
    mod.register(ctx)
    handler = dict((c[0], c[1]) for c in ctx.commands)["autoimprove"]

    assert "auto: on" in handler("")
    assert "auto: off" in handler("off")
    assert ctx.settings["auto.enabled"] is False
    assert "auto: on" in handler("on")
    assert ctx.settings["auto.enabled"] is True
    # An unknown verb teaches the two it accepts instead of guessing.
    assert handler("quizá") == mod.AUTO_USAGE
    assert ctx.llm.calls == []



def test_command_rewrites_then_injects_the_message():
    ctx = FakeCtx(llm_text="## Goal\nFix the wifi script so the interface comes up.")
    mod.register(ctx)
    handler = dict((c[0], c[1]) for c in ctx.commands)["improve"]
    answer = handler("arregla el bug del script de wifi que no levanta la interfaz")
    assert ctx.injected == ["## Goal\nFix the wifi script so the interface comes up."], ctx.injected
    assert answer == mod.SILENT_ROW, answer


def test_command_status_line_is_opt_in():
    ctx = FakeCtx(llm_text="## Goal\nFix the wifi script so the interface comes up.",
                  settings={"status.show": True})
    mod.register(ctx)
    handler = dict((c[0], c[1]) for c in ctx.commands)["improve"]
    answer = handler("arregla el bug del script de wifi que no levanta la interfaz")
    assert answer.startswith("enviado"), answer


def test_silent_row_is_invisible_but_not_empty():
    # The TUI turns an empty command result into "(no output)", so the quiet path
    # must return something truthy that renders as no glyphs at all.
    assert mod.SILENT_ROW == "\u200b"
    assert mod.SILENT_ROW != ""


def test_command_always_polishes_even_when_the_gate_says_clear():
    """The gate is a cost filter for the automatic path, not for an explicit ask."""
    ctx = FakeCtx(llm_text="## Goal\nRun the test suite.\n\n## Constraints\n- Do not touch the fixtures.")
    mod.register(ctx)
    handler = dict((c[0], c[1]) for c in ctx.commands)["improve"]
    ready = ("## Goal\nRun the test suite.\n\n## Constraints\n- Do not touch the fixtures.\n\n"
             "## Done when\nthe suite is green.")
    handler(ready)
    assert len(ctx.llm.calls) == 1, "an explicit polish must reach the model"
    assert ctx.injected and ctx.injected[-1] != ready


def test_the_automatic_path_still_skips_what_the_gate_calls_clear():
    ctx = FakeCtx()
    mod.register(ctx)
    ready = "## Goal\nRun the test suite.\n\n## Constraints\n- Do not touch the fixtures."
    out = mod.improve(ctx, ready)
    assert out["improved"] == ready
    assert ctx.llm.calls == []


def test_command_refuses_a_rewrite_that_left_placeholders():
    ctx = FakeCtx(llm_text="## Goal\n[TODO: which script?]")
    mod.register(ctx)
    handler = dict((c[0], c[1]) for c in ctx.commands)["improve"]
    answer = handler("arregla el bug del script de wifi que no levanta la interfaz")
    assert ctx.injected == [], ctx.injected
    assert "pregunta(s) abierta(s)" in answer, answer


def test_command_reports_a_failed_injection_instead_of_swallowing_it():
    ctx = FakeCtx(llm_text="## Goal\nFix the wifi script.")
    ctx.inject_ok = False
    mod.register(ctx)
    handler = dict((c[0], c[1]) for c in ctx.commands)["improve"]
    answer = handler("arregla el bug del script de wifi que no levanta la interfaz")
    assert "allow_gateway_injection" in answer, answer
    assert "Fix the wifi script." in answer, answer


def test_the_prompt_forbids_markers_of_any_kind():
    """Submitted text cannot carry open questions: nothing invents a gap either."""
    for prompt in (mod.SYSTEM_POLISH, mod.build_system("estandar", "rewrite")):
        assert "placeholders" in prompt
        assert "[TODO" in prompt and "never" in prompt.lower()
        assert "[TODO:" not in prompt  # no marker is modelled for the model


def test_the_rewrite_prompt_carries_no_shape():
    """Nothing tells the model which sections to write: it only polishes."""
    messages = mod._build_messages(VAGUE, 220, an.analyze(VAGUE))
    user = messages[1]["content"]
    assert "## " not in user, "no headings are dictated to the model"
    assert "Structure to use" not in user
    assert "TEXT START" in user
    assert not hasattr(mod, "SHAPE"), "the fixed shape is gone"
    assert not hasattr(mod, "SUBMIT_SYSTEM"), "one prompt, not two"


def test_a_short_message_only_gets_its_spelling_fixed():
    """Ten words or fewer is chat, not a task statement: no rephrasing."""
    short = "No creo que este funcionando apropiadamente"
    assert len(short.split()) <= mod.SHORT_TEXT_WORDS
    messages = mod._build_messages(short, 220, an.analyze(short))
    user = messages[1]["content"]
    assert "Fix only spelling, accents" in user
    assert "do not rephrase" in user
    assert "return the text identical" in user
    # The opening mark is the one "correction" this author needs most.
    assert "opening marks" in user


def test_a_long_message_gets_the_structural_rewrite():
    long_text = ("cuando abro el panel de volumen el slider no responde y ademas el icono "
                 "se queda en mudo aunque el audio siga sonando por los altavoces")
    assert len(long_text.split()) > mod.SHORT_TEXT_WORDS
    messages = mod._build_messages(long_text, 220, an.analyze(long_text))
    user = messages[1]["content"]
    assert "Rewrite it as a new text" in user
    assert "Fix only spelling" not in user


def test_polish_mode_keeps_the_old_grammar_only_pass():
    text = "cuando abro el panel de volumen el slider no responde y ademas el icono se queda en mudo"
    user = mod._build_messages(text, 220, an.analyze(text), mode="polish")[1]["content"]
    assert "Polish the prose only" in user
    assert "Reorder" not in user


def test_the_tier_boundary_is_ten_words():
    """Ten words is still chat; eleven is a task statement."""
    ten = "uno dos tres cuatro cinco seis siete ocho nueve diez"
    eleven = ten + " once"
    assert len(ten.split()) == mod.SHORT_TEXT_WORDS == 10
    assert "Fix only spelling" in mod._build_messages(ten, 220, an.analyze(ten))[1]["content"]
    assert "Rewrite it as a new text" in mod._build_messages(eleven, 220, an.analyze(eleven))[1]["content"]


def test_each_tone_reaches_the_system_prompt():
    neutral = mod.build_system("estandar", "rewrite")
    formal = mod.build_system("formal", "rewrite")
    casual = mod.build_system("informal", "rewrite")
    assert "competent colleague" in neutral
    assert "complete sentences, no contractions" in formal
    assert "casual" in casual or "conversational" in casual
    assert len({neutral, formal, casual}) == 3


def test_tone_aliases_and_fallbacks():
    assert mod.normalize_tone("Formal") == "formal"
    assert mod.normalize_tone("--standard") == "estandar"
    assert mod.normalize_tone("casual") == "informal"
    assert mod.normalize_tone("inventado") == mod.DEFAULT_TONE == "humano"
    assert mod.normalize_tone("humanizador") == "humano"
    assert mod.normalize_tone("Humanizer") == "humano"
    assert mod.normalize_tone(None) == "humano"
    assert mod.normalize_mode("polish") == "polish"
    assert mod.normalize_mode("otra cosa") == "rewrite"


def test_command_flags_are_parsed_and_the_text_survives():
    tone, mode, text = mod.parse_command_args("formal reescribe esto que se entiende mal")
    assert (tone, mode) == ("formal", None)
    assert text == "reescribe esto que se entiende mal"
    assert mod.parse_command_args("--informal --polish arregla el slider") == (
        "informal", "polish", "arregla el slider")
    # A bare tone word with nothing after it is a prompt, not a flag.
    assert mod.parse_command_args("formal") == (None, None, "formal")
    assert mod.parse_command_args("arregla el slider") == (None, None, "arregla el slider")


def test_the_tool_schema_exposes_tone_and_mode():
    props = mod.SCHEMA["parameters"]["properties"]
    assert props["tone"]["enum"] == ["humano", "estandar", "formal", "informal"]
    assert props["mode"]["enum"] == ["rewrite", "polish"]


def test_the_cache_separates_registers():
    """The same prompt rewritten as formal is not the neutral result."""
    ctx = FakeCtx(llm_text="texto reescrito")
    text = "arregla eso y que quede bonito para mañana"
    mod.improve(ctx, text, tone="estandar")
    mod.improve(ctx, text, tone="formal")
    assert len(ctx.llm.calls) == 2
    systems = [c["messages"][0]["content"] for c in ctx.llm.calls]
    assert systems[0] != systems[1]


def test_a_message_the_command_already_polished_is_not_polished_twice():
    """The injected polish arrives as the next turn; it must not pay again."""
    ctx = FakeCtx(llm_text="Arregla el panel de volumen, que no sube.")
    mod.register(ctx)
    handler = dict((c[0], c[1]) for c in ctx.commands)["improve"]
    handler("arregla el panel de volumen que no sube")
    assert len(ctx.llm.calls) == 1
    polished = ctx.injected[-1]

    middleware = dict((m[0], m[1]) for m in ctx.middleware)["llm_request"]

    assert middleware(_request(polished)) is None
    assert len(ctx.llm.calls) == 1, "the injected polish must not be polished again"


def test_budget_tracks_the_original_instead_of_a_constant():
    """A fixed ceiling lets eight words become two hundred; the budget must scale."""
    short = mod._budget_for("arregla eso", 220)
    long_text = " ".join(["palabra"] * 300)
    assert short == 80, short
    assert mod._budget_for(" ".join(["palabra"] * 100), 220) == 150
    assert mod._budget_for(long_text, 220) == 220, "the user's cap still wins"
    messages = mod._build_messages("arregla eso", 220, an.analyze("arregla eso"))
    assert "ceiling: 80 words" in messages[1]["content"]
    assert "stay close to it" in messages[1]["content"]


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
