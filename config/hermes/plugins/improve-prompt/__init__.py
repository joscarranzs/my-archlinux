"""improve-prompt — rewrite a prompt into a structure that survives a real agent.

Two doors, one cheap rewrite:

* middleware ``llm_request``  — on by default: every user message is analysed
  and, when the verdict says so, rewritten *in place* before the model sees it.
  There is no trigger to type; ``auto.enabled: false`` is the kill switch.
* tool ``improve_prompt``     — the agent calls it on a prompt it was given.

Cost model, deliberately split in two:

1. ``analysis.py`` runs first, free and deterministic. A short message, a plain
   question or a prompt that already carries structure and no vague terms never
   reaches a model.
2. The rewrite itself is one ``ctx.llm.complete`` call on a plugin-registered
   auxiliary task (``improve_prompt``), so the route is pinnable in
   ``auxiliary.improve_prompt`` and defaults to the cheapest usable model on this
   machine. No second "scoring" call: the analysis already knows what was missing.

The rewrite never invents facts and never edits code. Anything it must guess is
marked ``[assumption: ...]``, every gap the analysis found stays a
``[TODO: ...]``, and every code payload (fenced or inline) must come back byte
for byte — ``analysis.code_preserved`` checks it, and a rewrite that altered code
is discarded. A rewrite that still carries ``[TODO]``s is never swapped in
either: the author's own words beat a form full of open questions.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import logging
import re
from typing import Any

from . import analysis as an

logger = logging.getLogger(__name__)

AUX_TASK = "improve_prompt"

# The cheapest route that still writes coherent prose on this setup. Override in
# config.yaml under auxiliary.improve_prompt (provider/model) — e.g.
# model: beam-free for a literally zero-cost rewrite.
DEFAULT_ROUTE = {"provider": "opencode-go", "model": "glm-5.3-flash", "timeout": 60}

MAX_INPUT_CHARS = 12000  # a prompt, not a transcript; refuse to burn tokens on a paste
_CACHE_LIMIT = 32
_CACHE: dict[str, str] = {}


VOICES = {
    "structured": (
        "Use exactly these sections, skipping any that the request does not need: "
        "'## Goal' (one sentence), '## Context', '## Constraints', '## Output', "
        "'## Done when'. Constraints are bullets that can be checked, not adjectives."
    ),
    "concise": (
        "Keep it under 60 words in one paragraph: what to do, on what, and how it "
        "will be judged. No headings."
    ),
    "detailed": (
        "Use the structured sections, and add '## Plan' with at most five ordered "
        "steps and '## Risks' with the two most likely ways this goes wrong."
    ),
}

SYSTEM = """You rewrite a prompt so a coding agent can act on it without guessing.

You edit the wording, nothing else. You rewrite the prose of the prompt; the code
inside it is not yours to touch and comes back exactly as it arrived.

Rules, all mandatory:
1. Preserve the author's intent, language, facts, names, numbers, paths and code
   verbatim. You are not allowed to invent requirements, files, APIs or data.
2. If something is genuinely unknown and matters, leave a short
   `[TODO: <what to decide>]` marker. If you must assume, write
   `[assumption: <assumption>]` inline. Never fill a gap silently.
3. Lead with the task. If there are several requests, keep the primary one first
   and rank the rest explicitly.
4. Replace vague words (better, clean, nice, optimiza, arregla eso) with the
   measurable property the author probably means, or leave the [TODO] marker.
5. Make the deliverable explicit: which file or artifact, what format, what
   length, which language.
6. State how the result will be verified: a command, a test, a measurement, an
   observation. If the author gave none, ask for one as a [TODO], do not invent it.
7. Code of any kind — fenced blocks, inline snippets, shell commands, HTML, YAML,
   JSON, SQL, config — is literal payload: copy it byte for byte, including
   indentation, comments and typos. Never reformat, reindent, rename, translate,
   "fix" or summarize it, even when it looks wrong. Describe the change around
   the code; never perform it inside the code.
8. No preamble, no flattery, no persona, no "think step by step" boilerplate.
9. If the original is a question, the rewrite is still a question.
10. Output only the rewritten prompt, in the author's language, within the word
    budget you are given.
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


def _cache_key(text: str, voice: str, max_words: int) -> str:
    return hashlib.sha256(f"{voice}|{max_words}|{text}".encode("utf-8")).hexdigest()[:32]


def _cache_put(key: str, value: str) -> None:
    if len(_CACHE) >= _CACHE_LIMIT:
        _CACHE.pop(next(iter(_CACHE)))
    _CACHE[key] = value


def _build_messages(text: str, voice: str, max_words: int, found: an.Analysis) -> list[dict[str, str]]:
    gaps = ", ".join(found.missing) or "none"
    vague = ", ".join(found.vague) or "none"
    style = VOICES.get(voice, VOICES["structured"])
    user = (
        f"Rewrite the text of this prompt. Word budget: {max_words}.\n"
        "Code policy: every fenced block, inline snippet, command and config line is "
        "reproduced byte for byte. Rewrite only the prose around it.\n"
        f"Structure to use: {style}\n"
        f"The deterministic pass found these blocks missing: {gaps}.\n"
        f"It flagged these vague terms: {vague}.\n"
        f"Detected asks: {found.asks} (rank them if more than one).\n\n"
        f"--- PROMPT START ---\n{text}\n--- PROMPT END ---"
    )
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": user},
    ]


def _rewrite(ctx: Any, text: str, voice: str, max_words: int, found: an.Analysis) -> dict[str, Any]:
    """One auxiliary completion. Returns the text plus attribution for the audit."""
    key = _cache_key(text, voice, max_words)
    if key in _CACHE:
        return {"text": _CACHE[key], "cached": True, "model": "", "provider": "", "usage": None}
    result = ctx.llm.complete(
        messages=_build_messages(text, voice, max_words, found),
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


def improve(ctx: Any, text: str, voice: str = "structured", max_words: int = 220,
            rewrite: bool = True) -> dict[str, Any]:
    """Analyse, then optionally rewrite. The single entry point for every door."""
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
        "scaffold": an.scaffold(raw, found),
        "placeholders": raw.count("[TODO"),
        "ready": False,
    }
    if not rewrite:
        payload["improved"] = None
        payload["note"] = "analysis only; no model call was made"
        return payload
    if not an.should_rewrite(found):
        payload["improved"] = raw
        payload["ready"] = True
        payload["note"] = f"no rewrite: {found.verdict}"
        return payload
    try:
        rewritten = _rewrite(ctx, raw, voice, max_words, found)
    except Exception as exc:  # a plugin must fail open, never eat the user's prompt
        logger.warning("improve-prompt: rewrite failed: %s", exc)
        payload["improved"] = None
        payload["error"] = f"rewrite failed: {exc}"
        payload["note"] = "the scaffold above is still usable without the model"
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
        "Rewrite a user's prompt into a structure a coding agent can act on: task first, "
        "then context, checkable constraints, output shape and a verification criterion. "
        "Runs a free deterministic analysis first and skips the rewrite when the prompt is "
        "fine. The llm_request middleware already rewrites every vague user message "
        "automatically; call the tool only when you need the rewrite as data instead of "
        "as the next turn's input."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "prompt": {"type": "string", "description": "The prompt to improve, verbatim."},
            "voice": {
                "type": "string",
                "enum": ["structured", "concise", "detailed"],
                "description": "Target shape. Default structured.",
            },
            "max_words": {
                "type": "integer",
                "description": "Word budget for the rewrite. Default 220.",
            },
            "rewrite": {
                "type": "boolean",
                "description": "false returns analysis and scaffold only, with no model call.",
            },
            "show": {
                "type": "boolean",
                "description": "Post the rewrite into the chat so the user can read it, not only the agent.",
            },
        },
        "required": ["prompt"],
    },
}


MAX_NOTICE_CHARS = 4000


def _notice(improved: str, out: dict[str, Any], swapped: bool) -> str:
    """The chat-side copy of the rewrite.

    Fenced with one backtick more than the longest run inside, so a snippet in the
    prompt cannot close the block early and re-render as chat markdown.
    """
    model = out.get("model") or "cache"
    usage = out.get("usage")
    tokens = usage.get("total_tokens") if isinstance(usage, dict) else None
    meta = f"{model} · {tokens} tokens" if tokens else model
    if swapped:
        head = f"the model received this instead of your message ({meta})"
    else:
        head = (
            f"your wording went through untouched: the rewrite left "
            f"{out.get('placeholders', 0)} open question(s) ({meta})"
        )
    longest = max((len(run) for run in re.findall(r"`+", improved)), default=0)
    fence = "`" * max(3, longest + 1)
    body = improved if len(improved) <= MAX_NOTICE_CHARS else improved[:MAX_NOTICE_CHARS] + "\n…"
    return f"**improve-prompt** — {head}:\n\n{fence}\n{body}\n{fence}"


def _announce(ctx: Any, improved: str, out: dict[str, Any], swapped: bool) -> None:
    """Post the rewrite into the chat so the user can see what the agent got.

    ``ctx.post_message`` refuses outside a bound session and never raises; a
    failed post must not cost the turn, so the swap stands either way.
    """
    try:
        if not ctx.get_config("auto.show", True):
            return
        handle = ctx.post_message(_notice(improved, out, swapped))
        if not getattr(handle, "ok", False):
            logger.info(
                "improve-prompt: rewrite not shown in chat (%s)",
                getattr(handle, "error", "unknown"),
            )
    except Exception as exc:
        logger.debug("improve-prompt: posting the rewrite failed: %s", exc)


def _handle_tool(params: dict[str, Any], **kwargs: Any) -> str:
    del kwargs
    ctx = _CTX
    out = improve(
        ctx,
        str(params.get("prompt") or ""),
        voice=str(params.get("voice") or "structured"),
        max_words=int(params.get("max_words") or 220),
        rewrite=bool(params.get("rewrite", True)),
    )
    improved = out.get("improved")
    if params.get("show") and improved:
        _announce(ctx, improved, out, bool(out.get("ready")))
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
        out = improve(
            _CTX,
            body,
            voice=str(_CTX.get_config("voice", "structured") or "structured"),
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
            _announce(_CTX, improved, out, True)
            return {"request": {**(request or {}), "messages": patched},
                    "reason": "improve-prompt rewrite"}
        if out.get("verdict") == "rewrite":
            # The call was paid for and still declined the result: say why, or the
            # spend looks like a no-op in the log.
            if improved:
                _announce(_CTX, improved, out, False)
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


_CTX: Any = None


def register(ctx: Any) -> None:
    global _CTX
    _CTX = ctx

    ctx.register_auxiliary_task(
        key=AUX_TASK,
        display_name="Improve prompt",
        description="Rewrite a prompt into a structured, verifiable one.",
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
