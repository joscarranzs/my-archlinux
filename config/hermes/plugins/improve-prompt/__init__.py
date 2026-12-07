"""improve-prompt — polish a prompt without changing what it says.

Three doors, one cheap polish:

* middleware ``llm_request``  — every user message is analysed and, when the
  verdict says so, polished *in place* before the model sees it. There is no
  trigger to type; ``auto.enabled`` (default on, ``/autoimprove`` toggles it) is
  the switch.
* tool ``improve_prompt``     — the agent calls it on a prompt it was given.
* command ``/improve <text>`` — you call it on your own message: the polish is
  submitted as your next turn (`ctx.inject_message`), as if you had typed it and
  pressed Enter.

What a polish is: spelling, accents, punctuation, grammar, agreement, word order
and the coherence of sentences that are hard to follow. The author's structure,
order, language, facts and code stay exactly as written, and nothing is added —
no headings, no labels, no requirements, no ``[TODO]`` markers.

Cost model, deliberately split in two:

1. ``analysis.py`` runs first, free and deterministic. A short message, a plain
   question or a prompt that already carries structure and no vague terms never
   reaches a model.
2. The polish itself is one ``ctx.llm.complete`` call on a plugin-registered
   auxiliary task (``improve_prompt``), so the route is pinnable in
   ``auxiliary.improve_prompt`` and defaults to the cheapest usable model on this
   machine.

Code is verified, not trusted: every code payload (fenced or inline) must come
back byte for byte — ``analysis.code_preserved`` checks it, and a polish that
altered code is discarded in favour of the author's original text.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import logging
from typing import Any

from . import analysis as an

logger = logging.getLogger(__name__)

AUX_TASK = "improve_prompt"

# The cheapest route that still writes coherent prose on this setup. Override in
# config.yaml under auxiliary.improve_prompt (provider/model) — e.g.
# model: beam-free for a literally zero-cost rewrite.
DEFAULT_ROUTE = {"provider": "opencode-go", "model": "glm-5.3-flash", "timeout": 60}

MAX_INPUT_CHARS = 12000  # a prompt, not a transcript; refuse to burn tokens on a paste
# Up to this many words the model only corrects spelling, accents and punctuation;
# beyond it the text is a task statement and gets the full polish.
SHORT_TEXT_WORDS = 10
_CACHE_LIMIT = 32
_CACHE: dict[str, str] = {}


SYSTEM = """You polish a message so it reads clearly, without changing what it says.

You fix spelling, accents, punctuation, grammar, agreement and word order, and you
smooth sentences that are hard to follow. Nothing else.

Rules, all mandatory:
1. Keep the author's structure. One paragraph stays one paragraph; a list, a table or
   their own headings stay exactly as they wrote them. Never add headings, labels,
   sections, bullets or a closing line they did not write.
2. Keep every fact, name, number, path, command and quote, and copy code of any kind
   — fenced, inline, shell, HTML, YAML, JSON, SQL, config — byte for byte, including
   indentation, comments and typos. Never reformat, reindent, rename or translate it.
3. Keep the author's language, tone and intent. A question stays a question, an order
   stays an order, and a proper noun keeps its spelling. In Spanish, every question
   gets its opening `¿` and every exclamation its opening `¡`, even when the author
   only wrote the closing mark — that is a spelling fix, not a rewrite.
4. Never add requirements, explanations, causes, examples, metrics or opinions. A
   missing detail stays missing: no placeholders, no `[TODO]`, no `[assumption]`, no
   questions of your own.
5. Length: within a few words of the original. Cutting content to sound tidy is a
   defect; padding to sound thorough is a worse one.
6. Output only the polished text. No preamble, no quotes around it, no "Here is".
"""





def _usage_dict(usage: Any) -> Any:
    """ctx.llm hands back a PluginLlmUsage dataclass; JSON needs plain data."""
    if usage is None or isinstance(usage, (dict, str, int, float, bool)):
        return usage
    if dataclasses.is_dataclass(usage) and not isinstance(usage, type):
        return dataclasses.asdict(usage)
    try:
        return dict(vars(usage))
    except TypeError:
        return str(usage)


def _cache_key(text: str, max_words: int) -> str:
    return hashlib.sha256(f"{max_words}|{text}".encode("utf-8")).hexdigest()[:32]


def _cache_put(key: str, value: str) -> None:
    if len(_CACHE) >= _CACHE_LIMIT:
        _CACHE.pop(next(iter(_CACHE)))
    _CACHE[key] = value


def _budget_for(text: str, max_words: int) -> int:
    """The word ceiling handed to the model: it grows with the original, not to a constant.

    A fixed 220 tells a model that eight words may become two hundred, and it does.
    Tying the ceiling to the author's own length keeps the rewrite conversational
    instead of turning it into a document.
    """
    words = len((text or "").split())
    return min(int(max_words), max(80, int(words * 1.5)))


def _build_messages(text: str, max_words: int, found: an.Analysis,
                    system: str = SYSTEM) -> list[dict[str, str]]:
    budget = _budget_for(text, max_words)
    words = len((text or "").split())
    if words <= SHORT_TEXT_WORDS:
        # A short message is a line of chat, not a task statement: correcting the
        # spelling is the whole job. Rephrasing "Tengo dudas." teaches nobody
        # anything and costs the author a second read.
        mode = (
            f"This is a short message ({words} words). Fix only spelling, accents, "
            "punctuation and obvious typos: do not rephrase, do not reorder, do not "
            "add or remove words. Add the Spanish opening marks (`¿`, `¡`) when the "
            "author wrote only the closing one. If nothing is wrong, return the text "
            "identical.\n"
        )
    else:
        mode = (
            "Polish the prose: spelling, accents, punctuation, grammar, agreement, "
            "word order and coherence, within a few words of the original.\n"
        )
    user = (
        f"{mode}"
        f"Hard ceiling: {budget} words; the original is shorter, so stay close to it "
        "instead of filling the ceiling. Keep the author's own structure, section order "
        "and language; add nothing.\n"
        "Code policy: every fenced block, inline snippet, command and config line is "
        "reproduced byte for byte. You only touch the prose around it.\n\n"
        f"--- TEXT START ---\n{text}\n--- TEXT END ---"
    )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def _rewrite(ctx: Any, text: str, max_words: int, found: an.Analysis,
             system: str = SYSTEM) -> dict[str, Any]:
    """One auxiliary completion. Returns the text plus attribution for the audit."""
    key = _cache_key(f"{system[:64]}|{text}", max_words)
    if key in _CACHE:
        return {"text": _CACHE[key], "cached": True, "model": "", "provider": "", "usage": None}
    result = ctx.llm.complete(
        messages=_build_messages(text, max_words, found, system=system),
        task=AUX_TASK,
        temperature=0.2,
        max_tokens=min(1400, 160 + max_words * 3),
        timeout=60,
        purpose="improve-prompt.rewrite",
    )
    improved = (result.text or "").strip()
    if not improved:
        raise RuntimeError("the auxiliary model returned an empty rewrite")
    _cache_put(key, improved)
    return {
        "text": improved,
        "cached": False,
        "model": getattr(result, "model", "") or "",
        "provider": getattr(result, "provider", "") or "",
        "usage": getattr(result, "usage", None),
    }


def improve(ctx: Any, text: str, max_words: int = 220,
            rewrite: bool = True, force: bool = False) -> dict[str, Any]:
    """Analyse, then optionally polish. The single entry point for every door.

    The rewrite is a polish, not a shape: grammar, spelling, coherence and word
    order, with the author's structure and content untouched.

    ``force`` skips the deterministic gate. The command door passes it: when the
    author asked for a polish, a verdict of "already clear" is not an answer.
    """
    raw = (text or "").strip()
    if not raw:
        return {"success": False, "error": "empty prompt"}
    if len(raw) > MAX_INPUT_CHARS:
        return {
            "success": False,
            "error": f"prompt is {len(raw)} chars; the cap is {MAX_INPUT_CHARS}. "
                     "Improve the task statement, not the whole transcript.",
        }
    found = an.analyze(raw)
    payload: dict[str, Any] = {
        "success": True,
        "verdict": found.verdict,
        "analysis": found.as_dict(),
        "placeholders": raw.count("[TODO"),
        "ready": False,
    }
    if not rewrite:
        payload["improved"] = None
        payload["note"] = "analysis only; no model call was made"
        return payload
    if not force and not an.should_rewrite(found):
        payload["improved"] = raw
        payload["ready"] = True
        payload["note"] = f"no rewrite: {found.verdict}"
        return payload
    try:
        rewritten = _rewrite(ctx, raw, max_words, found)
    except Exception as exc:  # a plugin must fail open, never eat the user's prompt
        logger.warning("improve-prompt: rewrite failed: %s", exc)
        payload["improved"] = None
        payload["error"] = f"rewrite failed: {exc}"
        payload["note"] = "the original text stands"
        return payload
    payload["improved"] = rewritten["text"]
    payload["model"] = rewritten["model"]
    payload["provider"] = rewritten["provider"]
    payload["usage"] = _usage_dict(rewritten["usage"])
    payload["cached"] = rewritten["cached"]
    # A rewrite that is mostly open questions is a form, not a prompt. Handing it
    # to the agent hides the real request behind placeholders, so it is not ready
    # to replace anything — the user has to answer those questions first.
    payload["placeholders"] = rewritten["text"].count("[TODO")
    # Code is the one thing a rewrite may not touch. Verified, not trusted: a
    # reindented snippet or a dropped fence disqualifies the whole rewrite, even
    # when the surrounding prose is perfect.
    intact, altered = an.code_preserved(raw, rewritten["text"])
    payload["code_blocks"] = len(an.extract_code(raw))
    payload["code_intact"] = intact
    payload["ready"] = payload["placeholders"] == 0 and intact
    if not intact:
        payload["note"] = (
            f"the rewrite changed {len(altered)} code block(s); the original text stands"
        )
    elif not payload["ready"]:
        payload["note"] = (
            f"{payload['placeholders']} open question(s) left: answer them, then run it again"
        )
    return payload


SCHEMA = {
    "name": "improve_prompt",
    "description": (
        "Polish a user's prompt: spelling, grammar, punctuation, coherence and word "
        "order, with the author's structure, order and content untouched. No headings, "
        "no labels, no added requirements. "
        "Runs a free deterministic analysis first and skips the rewrite when the prompt is "
        "fine. The llm_request middleware already polishes every vague user message "
        "automatically; call the tool only when you need the rewrite as data instead of "
        "as the next turn's input."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "prompt": {"type": "string", "description": "The prompt to improve, verbatim."},
            "max_words": {
                "type": "integer",
                "description": "Word budget for the rewrite. Default 220.",
            },
            "rewrite": {
                "type": "boolean",
                "description": "false returns the analysis only, with no model call.",
            },
        },
        "required": ["prompt"],
    },
}


def _handle_tool(params: dict[str, Any], **kwargs: Any) -> str:
    del kwargs
    ctx = _CTX
    out = improve(
        ctx,
        str(params.get("prompt") or ""),
        max_words=int(params.get("max_words") or 220),
        rewrite=bool(params.get("rewrite", True)),
    )
    return json.dumps(out, ensure_ascii=False, default=str)


def _on_llm_request(request: dict[str, Any] | None = None, **kwargs: Any) -> Any:
    """Rewrite the last user message in place, before the model sees it.

    On by default and with no trigger: the deterministic pass is the gate, so a
    short message, a plain question or an already-structured prompt costs nothing
    and is left exactly as written. ``auto.enabled: false`` turns it all off.
    """
    del kwargs
    if _CTX is None:
        return None
    try:
        if not _CTX.get_config("auto.enabled", True):
            return None
        messages = (request or {}).get("messages")
        if not isinstance(messages, list) or not messages:
            return None
        last = messages[-1]
        if not isinstance(last, dict) or last.get("role") != "user":
            return None
        content = last.get("content")
        if not isinstance(content, str):
            return None
        body = content.strip()
        if not body:
            return None
        # A message that is already one of this plugin's own rewrites — the
        # /improve command injects the polish as the next turn — must not pay for
        # a second pass. The cache holds every rewrite this process produced.
        if body in _CACHE.values():
            return None
        out = improve(
            _CTX,
            body,
            max_words=int(_CTX.get_config("max_words", 220) or 220),
            rewrite=True,
        )
        improved = out.get("improved")
        # Swap only when there is a rewrite worth swapping in. A skipped verdict
        # (short, plain question, already structured), a failed call or a rewrite
        # full of [TODO]s is not better than the author's own words, so the
        # request goes through untouched: returning None changes nothing.
        if out.get("success") and out.get("ready") and improved and improved != body:
            patched = [dict(m) for m in messages[:-1]]
            patched.append({**last, "content": improved})
            logger.info(
                "improve-prompt: rewrote a %s-char message in place (%s)",
                len(body),
                out.get("model") or "cache",
            )
            return {"request": {**(request or {}), "messages": patched},
                    "reason": "improve-prompt rewrite"}
        if out.get("verdict") == "rewrite":
            # The call was paid for and still declined the result: say why, or the
            # spend looks like a no-op in the log.
            logger.info(
                "improve-prompt: kept the original text (%s)",
                out.get("note") or out.get("error") or "unchanged",
            )
        else:
            logger.debug("improve-prompt: left as written (%s)", out.get("note") or "unchanged")
        return None
    except Exception as exc:  # never break a turn because a rewrite failed
        logger.warning("improve-prompt middleware skipped: %s", exc)
        return None


COMMAND_USAGE = (
    "uso: /improve <texto> — reescribe ese texto con el modelo auxiliar y lo envía "
    "como un mensaje tuyo en esta sesión, como si lo hubieras escrito y pulsado Enter."
)

# A plugin command's return value is rendered by the TUI as a system row, and an
# empty string is rewritten by it to "(no output)". The rewrite already reaches the
# transcript as the delivered message, so the status is opt-in (status.show) and the
# quiet path returns a zero-width space: a row you cannot see beats a row you must read.
SILENT_ROW = "\u200b"


def _report(status: str) -> str:
    """Console line for a successful rewrite: opt-in, logged when hidden."""
    try:
        if _CTX is not None and bool(_CTX.get_config("status.show", False)):
            return status
    except Exception:  # never let telemetry break the delivery
        pass
    logger.info("improve-prompt: %s", status)
    return SILENT_ROW


def _deliver(text: str) -> bool:
    """Queue *text* as this session's next user turn. Fail open: never raise."""
    ctx = _CTX
    if ctx is None:
        return False
    # Keyless first: the host resolves the session this command is running for.
    try:
        if ctx.inject_message(text, role="user"):
            return True
    except Exception as exc:
        logger.warning("improve-prompt: keyless injection failed: %s", exc)
    # Fall back to an explicit session_key: the TUI host only accepts keys it owns.
    try:
        from hermes_cli.plugin_session import session_key

        session = session_key()
        if session:
            return bool(ctx.inject_message(text, **{"role": "user", "session_key": session}))
    except Exception as exc:
        logger.warning("improve-prompt: keyed injection failed: %s", exc)
    return False


def _handle_command(raw_args: str = "") -> str:
    """/improve <texto> — rewrite the text and submit it as the user's own message."""
    text = (raw_args or "").strip()
    if not text:
        return COMMAND_USAGE
    if _CTX is None:
        return "/improve: el plugin no tiene contexto de sesión; reinicia Hermes."
    max_words = int(_CTX.get_config("max_words", 220) or 220)
    out = improve(_CTX, text, max_words=max_words, rewrite=True, force=True)
    if not out.get("success"):
        return f"/improve: {out.get('error') or 'no se pudo analizar el texto'}"
    improved = (out.get("improved") or "").strip()
    if not improved:
        return "/improve: la reescritura volvió vacía; no se envió nada"
    if out.get("code_intact") is False:
        return ("la reescritura tocaba bloques de código; descartada, no se envió nada."
                + (f"\n{out['note']}" if out.get("note") else ""))
    if out.get("placeholders"):
        return (f"el modelo dejó {out['placeholders']} pregunta(s) abierta(s) y no se "
                "manda un mensaje con huecos. Da más contexto y repite.")
    unchanged = improved == text
    if not _deliver(improved):
        return ("no pude inyectarlo en la sesión. Hace falta "
                "plugins.entries.improve-prompt.allow_gateway_injection: true. "
                "Texto reescrito:\n\n" + improved)
    if unchanged:
        return _report("ya estaba claro: enviado tal cual")
    usage = out.get("usage")
    spent = usage.get("total_tokens") if isinstance(usage, dict) else None
    tail = f" · {spent} tok" if spent else ""
    return _report(f"enviado · {len(text)}→{len(improved)} chars · {out.get('model') or 'cache'}{tail}")


AUTO_USAGE = (
    "uso: /autoimprove [on|off] — sin argumento muestra el estado. Apagado, "
    "/improve <texto> sigue disponible a mano."
)


def _handle_auto_command(raw_args: str = "") -> str:
    """/autoimprove [on|off] — flip the middleware gate without leaving the chat.

    The middleware reads ``auto.enabled`` on every request, so the change is
    live on the next message; no reload, no restart.
    """
    if _CTX is None:
        return "/autoimprove: el plugin no tiene contexto de sesión; reinicia Hermes."
    arg = (raw_args or "").strip().lower()
    try:
        if not arg:
            on = bool(_CTX.get_config("auto.enabled", True))
            return f"auto: {'on' if on else 'off'} · manual: /improve <texto>"
        if arg in {"on", "true", "1", "si", "sí"}:
            _CTX.set_config("auto.enabled", True)
            return "auto: on · cada mensaje vago se reescribe antes de llegar al modelo"
        if arg in {"off", "false", "0", "no"}:
            _CTX.set_config("auto.enabled", False)
            return "auto: off · solo se reescribe lo que pidas con /improve"
        return AUTO_USAGE
    except Exception as exc:  # noqa: BLE001 — a toggle must never break the turn
        logger.warning("autoimprove toggle failed: %s", exc)
        return AUTO_USAGE


_CTX: Any = None


def register(ctx: Any) -> None:
    global _CTX
    _CTX = ctx

    ctx.register_command(
        "improve",
        _handle_command,
        description="Rewrite a message and submit it as your own turn",
        args_hint="<text>",
    )
    ctx.register_command(
        "autoimprove",
        _handle_auto_command,
        description="Toggle the automatic prompt rewrite (on by default)",
        args_hint="[on|off]",
    )
    ctx.register_auxiliary_task(
        key=AUX_TASK,
        display_name="Improve prompt",
        description="Rewrite a prompt into the fixed six-label shape, verifiable.",
        defaults=dict(DEFAULT_ROUTE),
    )
    ctx.register_tool(
        name="improve_prompt",
        toolset="improve_prompt",
        schema=SCHEMA,
        handler=_handle_tool,
        description="Structured rewrite of a prompt, cheap auxiliary call, analysis first",
    )
    ctx.register_middleware("llm_request", _on_llm_request)
