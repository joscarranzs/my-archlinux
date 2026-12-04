"""improve-prompt — rewrite a prompt into a structure that survives a real agent.

Three doors, one cheap rewrite:

* tool ``improve_prompt``     — the agent calls it on a prompt it was given.
* command ``/improve``        — you paste a draft, you get the rewritten prompt back.
* middleware ``llm_request``  — optional and off by default: a message that starts
  with a trigger (``!!``) is rewritten *in place* before the model sees it.

Cost model, deliberately split in two:

1. ``analysis.py`` runs first, free and deterministic. A short message, a plain
   question or a prompt that already carries structure and no vague terms never
   reaches a model.
2. The rewrite itself is one ``ctx.llm.complete`` call on a plugin-registered
   auxiliary task (``improve_prompt``), so the route is pinnable in
   ``auxiliary.improve_prompt`` and defaults to the cheapest usable model on this
   machine. No second "scoring" call: the analysis already knows what was missing.

The rewrite never invents facts. Anything it must guess is marked
``[assumption: ...]``, and every gap the analysis found stays a ``[TODO: ...]``.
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
7. Keep commands, code fences, flags, identifiers and quoted strings exactly as
   they appear.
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
        f"Rewrite this prompt. Word budget: {max_words}.\n"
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
    payload["ready"] = payload["placeholders"] == 0
    if not payload["ready"]:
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
        "fine. Use it when a request is vague, mixes several asks, or lacks an output "
        "format or acceptance criterion."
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
        voice=str(params.get("voice") or "structured"),
        max_words=int(params.get("max_words") or 220),
        rewrite=bool(params.get("rewrite", True)),
    )
    return json.dumps(out, ensure_ascii=False, default=str)


def _fence_for(text: str) -> str:
    """A code fence longer than any run of backticks inside *text*.

    A prompt may quote shell or markdown that already contains ```; opening and
    closing with one more backtick keeps the block intact when it is pasted.
    """
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    return "`" * max(3, longest + 1)


def _meta_line(out: dict[str, Any]) -> str:
    """One dim line of provenance, so copying the block does not drag it along."""
    parts: list[str] = []
    if out.get("model"):
        who = f"{out['provider']}/{out['model']}" if out.get("provider") else out["model"]
        parts.append(who)
    usage = out.get("usage")
    if isinstance(usage, dict):
        tokens = usage.get("total_tokens")
        if tokens:
            parts.append(f"{tokens} tokens")
    if out.get("placeholders"):
        parts.append(f"{out['placeholders']} pregunta(s) abierta(s)")
    elif out.get("note"):
        parts.append(out["note"])
    return " · ".join(parts)


def _handle_command(raw_args: str, **kwargs: Any) -> str:
    del kwargs
    text = (raw_args or "").strip()
    if not text:
        return (
            "Usage: /improve <prompt>\n"
            "  /improve --raw <prompt>    analysis + scaffold, no model call\n"
            "  /improve --bare <prompt>   the rewritten prompt only, nothing else\n"
            "Rewrites with the auxiliary task 'improve_prompt' "
            "(pin it in auxiliary.improve_prompt)."
        )
    rewrite = True
    bare = False
    while True:
        if text.startswith("--raw"):
            rewrite = False
            text = text[len("--raw"):].strip()
        elif text.startswith("--bare"):
            bare = True
            text = text[len("--bare"):].strip()
        else:
            break
    if not text:
        return "error: empty prompt"
    voice = str(_CTX.get_config("voice", "structured") or "structured")
    max_words = int(_CTX.get_config("max_words", 220) or 220)
    out = improve(_CTX, text, voice=voice, max_words=max_words, rewrite=rewrite)
    if not out.get("success"):
        return f"error: {out.get('error')}"
    body = (out.get("improved") or out.get("scaffold") or "").rstrip()
    if bare:
        return body
    fence = _fence_for(body)
    lines = [fence, body, fence]
    meta = _meta_line(out)
    if meta:
        lines.append(meta)
    if out.get("error"):
        lines.append(f"warning: {out['error']}")
    return "\n".join(lines)


def _on_llm_request(request: dict[str, Any] | None = None, **kwargs: Any) -> Any:
    """Opt-in in-place rewrite: only messages that start with the trigger."""
    del kwargs
    try:
        if not _CTX.get_config("auto.enabled", False):
            return None
        trigger = str(_CTX.get_config("auto.trigger", "::") or "::")
        messages = (request or {}).get("messages")
        if not isinstance(messages, list) or not messages:
            return None
        last = messages[-1]
        if not isinstance(last, dict) or last.get("role") != "user":
            return None
        content = last.get("content")
        if not isinstance(content, str):
            return None
        stripped = content.lstrip()
        if not stripped.startswith(trigger):
            return None
        rest = stripped[len(trigger):]
        # The trigger must stand on its own: "::before { color: red }" is CSS the user
        # pasted, not a request to rewrite. A space (or nothing) after it is the marker.
        if rest and not rest[0].isspace():
            return None
        body = rest.strip()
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
        # Swap the message only when there is a real rewrite to swap in. A skipped
        # verdict (short, plain question, already structured) or a rewrite full of
        # [TODO]s is not better than the author's own words — but the trigger must
        # still be dropped, or the model reads "---" as a horizontal rule.
        swap = bool(out.get("ready")) and bool(improved) and improved != body
        patched = [dict(m) for m in messages[:-1]]
        if swap:
            patched.append({**last, "content": improved})
            logger.info("improve-prompt: rewrote a %s-char message in place", len(body))
            return {"request": {**(request or {}), "messages": patched},
                    "reason": "improve-prompt trigger"}
        patched.append({**last, "content": body})
        logger.info(
            "improve-prompt: kept the original text (%s, %s open question(s))",
            out.get("note") or "no rewrite", out.get("placeholders"),
        )
        return {"request": {**(request or {}), "messages": patched},
                "reason": "improve-prompt trigger stripped"}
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
    ctx.register_command(
        "improve",
        handler=_handle_command,
        description="Rewrite a prompt into a structured one (cheap auxiliary call).",
        args_hint="<prompt> | --raw <prompt>",
    )
    ctx.register_middleware("llm_request", _on_llm_request)
