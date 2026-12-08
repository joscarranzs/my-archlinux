"""improve-prompt — rewrite a prompt so it reads better, without changing what it says.

Three doors, one cheap rewrite:

* middleware ``llm_request``  — every user message is analysed and, when the
  verdict says so, rewritten *in place* before the model sees it. There is no
  trigger to type; ``auto.enabled`` (default on, ``/autoimprove`` toggles it) is
  the switch.
* tool ``improve_prompt``     — the agent calls it on a prompt it was given.
* command ``/improve [tono] <texto>`` — you call it on your own message: the
  rewrite is submitted as your next turn (``ctx.inject_message``), as if you had
  typed it and pressed Enter.

What a rewrite is: the same content, written again as a new text in the register
asked for (``humano`` by default / ``estandar`` / ``formal`` / ``informal``). It
builds its own order instead of mirroring the author's sentences, paragraphs or
list layout: it may reorder clauses, split run-on sentences, merge fragments and
drop filler. It never adds a requirement, heading, label, example or code change,
and the author's facts, names, numbers, paths and quotes survive verbatim.
``mode="polish"`` keeps the narrower grammar-only pass.

Cost model, deliberately split in two:

1. ``analysis.py`` runs first, free and deterministic. A short message, a plain
   question or a prompt that already carries structure and no vague terms never
   reaches a model.
2. The rewrite itself is one ``ctx.llm.complete`` call on a plugin-registered
   auxiliary task (``improve_prompt``), so the route is pinnable in
   ``auxiliary.improve_prompt`` and defaults to the cheapest usable model on this
   machine.

Code is verified, not trusted: every code payload (fenced or inline) must come
back byte for byte — ``analysis.code_preserved`` checks it, and a rewrite that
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
# Haiku 5.5 beats glm-5.3-flash at the one thing this plugin sells: rewriting as
# natural prose instead of a patched copy of the original. Same $0.5/M output,
# cheaper input, and it reorders the request to the front on its own.
DEFAULT_ROUTE = {"provider": "opencode-go", "model": "claude-haiku-5-5", "timeout": 60}

MAX_INPUT_CHARS = 12000  # a prompt, not a transcript; refuse to burn tokens on a paste
# Up to this many words the model only corrects spelling, accents and punctuation;
# beyond it the text is a task statement and gets the full polish.
SHORT_TEXT_WORDS = 10
_CACHE_LIMIT = 32
_CACHE: dict[str, str] = {}


# Two strengths, one call. ``polish`` is the old grammar pass: same structure,
# same order, only the mistakes fixed. ``rewrite`` is what the user asked for:
# the same content, reorganised so it reads in the order a reader needs it,
# without inventing a single requirement.
MODE_POLISH = "polish"
MODE_REWRITE = "rewrite"
MODES = (MODE_POLISH, MODE_REWRITE)

# Register. Neutral by default: "estandar" is what a competent colleague sounds
# like — no slang, no bureaucratic padding. The other two exist because most
# writing tools ask for exactly these three. Each one also decides what happens to
# the author's fillers: removing "o sea" is right in a formal brief and wrong in a
# message that is supposed to sound like the person who wrote it.
TONES = {
    "humano": {
        "prompt": (
            "natural, contemporary, human: how a sharp colleague explains the task out "
            "loud, cleaned up. No corporate filler, no stiff connectives, no template "
            "opening, no closing recap. The reader must not be able to tell a model wrote it."
        ),
        "filler": (
            "Remove filler, repetition, hedging and anything that only exists to sound "
            "polite (\"o sea\", \"básicamente\", \"de alguna manera\", \"kind of\", \"just\", "
            "\"really\"); keep the author's voice, emphasis and rhythm, and never trade a "
            "plain word for a fancier one."
        ),
    },
    "estandar": {
        "prompt": (
            "neutral, current, professional: no slang, no bureaucratic padding, no "
            "ornament. The register you would use with a competent colleague."
        ),
        "filler": (
            "Remove filler, repetition and hedging (\"o sea\", \"básicamente\", \"de alguna "
            "manera\", \"kind of\", \"just\", \"really\"): this text is read by someone at work."
        ),
    },
    "formal": {
        "prompt": (
            "formal: complete sentences, no contractions, no colloquialisms, no filler "
            "openers; sober and precise, never legalese or officialese."
        ),
        "filler": (
            "Remove every colloquial filler and hedge (\"o sea\", \"pues\", \"la verdad\", "
            "\"kind of\") and replace it with a full connective (\"es decir\", \"por tanto\", "
            "\"además\"); never leave a sentence starting with a filler."
        ),
    },
    "informal": {
        "prompt": (
            "informal: close and conversational, short sentences, direct address when the "
            "author already used it; no slang that will age badly, no exclamation marks "
            "the author did not write."
        ),
        "filler": (
            "Keep the author's colloquial fillers (\"o sea\", \"pues\", \"la verdad\") — they "
            "carry the voice. Remove only repetition and words that add nothing at all; do "
            "not replace them with formal connectives."
        ),
    },
}
DEFAULT_TONE = "humano"

# Accepted aliases so `/improve --standard` and `/improve --casual` work.
TONE_ALIASES = {
    "humano": "humano", "humanizador": "humano", "humanizado": "humano",
    "natural": "humano", "humanizer": "humano",
    "estandar": "estandar", "estándar": "estandar", "standard": "estandar",
    "neutral": "estandar", "neutro": "estandar", "normal": "estandar",
    "formal": "formal", "serio": "formal",
    "informal": "informal", "casual": "informal", "coloquial": "informal",
    "cercano": "informal",
}

SYSTEM_POLISH = """You polish a message so it reads clearly, without changing what it says.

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

SYSTEM_REWRITE = """You rewrite a message into a finished prompt that a person would have written on a good
day. Same content, new words, new order: this is writing, not a corrected copy.

The rewrite must not inherit the author's shape:
1. Do not mirror their sentence order, paragraph breaks, repetitions or list layout. Build
   the order the work needs — what to do, on what, under which conditions, what result is
   expected — and move anything that buries the request.
2. Write in the author's language, as continuous prose. A new paragraph only when the
   subject changes. No headings, no labels, no bold, no bullets, unless the author wrote
   three or more separate items that prose would hide. Inline `code` only around a literal
   path, command or identifier, never around an ordinary word.
3. {filler} Sound human: active voice, concrete verbs, varied sentence length, connectives people
   actually say. No AI or marketing tics ("cabe destacar", "es importante señalar", "en
   resumen", "sumérgete", "delve", "moreover", "it is worth noting"), no rhetorical
   questions, no opening that announces the text, no closing that summarises it.
4. Grammar and orthography are perfect: agreement, tense, accents, punctuation, one term
   per concept, no run-on sentence. In Spanish every question carries its opening `¿` and
   every exclamation its opening `¡`, even when the author wrote only the closing mark.

What you must not do:
5. Never add a requirement, example, cause, metric, opinion or question of your own. A
   missing detail stays missing: no placeholders, no `[TODO]`, no `[assumption]`.
6. Keep every fact, name, number, path, command and quote, and keep the author's jargon:
   a widget, field or API they call "slider" stays "slider", never translated into a tidy
   synonym. Never touch code of any kind —
   fenced, inline, shell, HTML, YAML, JSON, SQL, config: copy it byte for byte, indentation,
   comments and typos included. Never reformat, reindent, rename or translate it.
7. Never change a degree, a quantity or a modality: "más" is not "demasiado", "puede" is
   not "debe", "algunos" is not "todos", and a doubt stays a doubt. "Necesito que…",
   "quiero…" or "me gustaría…" is a wish, not an imperative: never upgrade a wish into an
   order, never soften an order into a suggestion, and never change the grammatical person
   ("que revises" is tú; "que revise" is usted).
8. Length: within about a fifth of the original, either way. Cutting content to sound tidy
   is a defect; padding to sound thorough is a worse one.
9. Register — {tone}
10. Output only the rewritten text. No preamble, no quotes around it, no "Here is", no note
    about what you changed.
"""


def config_max_words(ctx: Any) -> int:
    """Word budget from config: ``rewrite.max_words`` now, the flat key still read."""
    try:
        value = ctx.get_config("rewrite.max_words", None)
        if value is None:
            value = ctx.get_config("max_words", 220)
        return int(value or 220)
    except Exception:  # a bad config value must not cost the user a rewrite
        return 220


def normalize_tone(tone: str | None) -> str:
    """Map a user-typed tone onto one of the three registers; default neutral."""
    key = (tone or "").strip().lower().lstrip("-")
    return TONE_ALIASES.get(key, DEFAULT_TONE)


def normalize_mode(mode: str | None) -> str:
    key = (mode or "").strip().lower()
    return key if key in MODES else MODE_REWRITE


def build_system(tone: str | None = None, mode: str | None = None) -> str:
    """The system prompt for one call: register, then the strength of the pass."""
    tone_key = normalize_tone(tone)
    mode_key = normalize_mode(mode)
    if mode_key == MODE_POLISH:
        return SYSTEM_POLISH + f"\nRegister, applied only where it is a correction: {TONES[tone_key]['prompt']}\n"
    return SYSTEM_REWRITE.replace("{tone}", TONES[tone_key]["prompt"]).replace(
        "{filler}", TONES[tone_key]["filler"]
    )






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


def _budget_for(text: str, max_words: int, mode: str = MODE_REWRITE) -> int:
    """The word ceiling handed to the model: it grows with the original, not to a constant.

    A fixed 220 tells a model that eight words may become two hundred, and it does.
    Tying the ceiling to the author's own length keeps the rewrite conversational
    instead of turning it into a document. A structural rewrite needs a little more
    room than a spelling pass, because splitting a sentence adds connectors.
    """
    words = len((text or "").split())
    factor = 1.2 if normalize_mode(mode) == MODE_POLISH else 1.5
    return min(int(max_words), max(80, int(words * factor)))


def _build_messages(text: str, max_words: int, found: an.Analysis,
                    tone: str | None = None,
                    mode: str | None = None) -> list[dict[str, str]]:
    tone_key = normalize_tone(tone)
    mode_key = normalize_mode(mode)
    budget = _budget_for(text, max_words, mode_key)
    words = len((text or "").split())
    if words <= SHORT_TEXT_WORDS:
        # A short message is a line of chat, not a task statement: correcting the
        # spelling is the whole job. Rephrasing "Tengo dudas." teaches nobody
        # anything and costs the author a second read.
        mode_line = (
            f"This is a short message ({words} words). Fix only spelling, accents, "
            "punctuation and obvious typos: do not rephrase, do not reorder, do not "
            "add or remove words. Add the Spanish opening marks (`¿`, `¡`) when the "
            "author wrote only the closing one. If nothing is wrong, return the text "
            "identical.\n"
        )
    elif mode_key == MODE_POLISH:
        mode_line = (
            "Polish the prose only: spelling, accents, punctuation, grammar, "
            "agreement, word order and coherence, within a few words of the original. "
            "Keep the author's structure, order and paragraphs as they are.\n"
        )
    else:
        mode_line = (
            "Rewrite it as a new text: same content, your own order and wording, natural "
            "human prose. Lead with the action, bury nothing the reader needs, and leave no "
            "trace of the author's sentence-by-sentence layout — no mirrored paragraphs, no "
            "recycled connectors. Grammar, agreement and accents perfect. Keep the length "
            "within a fifth of the original.\n"
        )
    user = (
        f"Register: {tone_key} — {TONES[tone_key]['prompt']}\n"
        f"{mode_line}"
        f"Hard ceiling: {budget} words; the original is {words}, so stay close to it "
        "instead of filling the ceiling. Add no requirement, example, heading or label "
        "that the author did not write.\n"
        "Code policy: every fenced block, inline snippet, command and config line is "
        "reproduced byte for byte. You only touch the prose around it.\n\n"
        f"--- TEXT START ---\n{text}\n--- TEXT END ---"
    )
    return [
        {"role": "system", "content": build_system(tone_key, mode_key)},
        {"role": "user", "content": user},
    ]


def _rewrite(ctx: Any, text: str, max_words: int, found: an.Analysis,
             tone: str | None = None, mode: str | None = None) -> dict[str, Any]:
    """One auxiliary completion. Returns the text plus attribution for the audit."""
    tone_key = normalize_tone(tone)
    mode_key = normalize_mode(mode)
    # The register, the strength and the prompt itself are part of the key: the same
    # text rewritten as "formal" is a different product, and a cached rewrite must not
    # outlive an edit to the system prompt.
    system = build_system(tone_key, mode_key)
    stamp = hashlib.sha1(system.encode("utf-8")).hexdigest()[:8]
    key = _cache_key(f"{mode_key}|{tone_key}|{stamp}|{text}", max_words)
    if key in _CACHE:
        return {"text": _CACHE[key], "cached": True, "model": "", "provider": "", "usage": None}
    result = ctx.llm.complete(
        messages=_build_messages(text, max_words, found, tone=tone_key, mode=mode_key),
        task=AUX_TASK,
        temperature=0.55 if mode_key == MODE_REWRITE else 0.2,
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
            rewrite: bool = True, force: bool = False,
            tone: str | None = None, mode: str | None = None) -> dict[str, Any]:
    """Analyse, then optionally rewrite. The single entry point for every door.

    ``mode`` picks the strength: ``polish`` fixes grammar in place, ``rewrite``
    reorganises the same content for clarity. ``tone`` picks the register
    (``estandar`` / ``formal`` / ``informal``); the content survives either way.

    ``force`` skips the deterministic gate. The command door passes it: when the
    author asked for a rewrite, a verdict of "already clear" is not an answer.
    """
    raw = (text or "").strip()
    tone_key = normalize_tone(tone)
    mode_key = normalize_mode(mode)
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
        "tone": tone_key,
        "mode": mode_key,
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
        rewritten = _rewrite(ctx, raw, max_words, found, tone=tone_key, mode=mode_key)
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
        "Rewrite a user's prompt as a new, naturally written text: same content "
        "and facts, its own order and wording instead of a copy of the author's "
        "structure, in the requested register "
        "(humano, estandar, formal, informal). It may reorder clauses, split run-on "
        "sentences and drop filler; it never adds requirements, headings or code "
        "changes. Mode 'polish' restricts it to grammar and spelling in place. "
        "Runs a free deterministic analysis first and skips the rewrite when the prompt is "
        "fine. The llm_request middleware already rewrites every vague user message "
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
            "tone": {
                "type": "string",
                "enum": ["humano", "estandar", "formal", "informal"],
                "description": "Register of the rewrite. Default humano (natural).",
            },
            "mode": {
                "type": "string",
                "enum": ["rewrite", "polish"],
                "description": "rewrite reorganises the content for clarity; polish only fixes grammar in place.",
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
        tone=params.get("tone"),
        mode=params.get("mode"),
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
            max_words=config_max_words(_CTX),
            rewrite=True,
            tone=_CTX.get_config("tone.default", DEFAULT_TONE),
            mode=_CTX.get_config("mode.default", MODE_REWRITE),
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
    "uso: /improve [tono] <texto>\n"
    "  tono: humano (por defecto, natural) · estandar (neutro) · formal · informal\n"
    "  ejemplo: /improve formal reescribe esto para que se entienda\n"
    "Reescribe el texto con el modelo auxiliar y lo envía como un mensaje tuyo en "
    "esta sesión, como si lo hubieras escrito y pulsado Enter."
)

# First-token flags. A bare tone word counts only as the first token and only when
# something follows it, so "formal: ..." is a tone and "formal" alone is a prompt.
TONE_FLAGS = {
    "-h": "humano", "--humano": "humano", "--humanizador": "humano", "--natural": "humano",
    "-e": "estandar", "--estandar": "estandar", "--estándar": "estandar",
    "--standard": "estandar", "--neutral": "estandar",
    "-f": "formal", "--formal": "formal",
    "-i": "informal", "--informal": "informal", "--casual": "informal",
}
MODE_FLAGS = {"--polish": MODE_POLISH, "--rewrite": MODE_REWRITE}


def parse_command_args(raw: str) -> tuple[str | None, str | None, str]:
    """Split ``/improve formal --rewrite <texto>`` into (tone, mode, text)."""
    tokens = (raw or "").strip().split()
    tone: str | None = None
    mode: str | None = None
    index = 0
    while index < len(tokens):
        token = tokens[index].lower()
        if token in TONE_FLAGS:
            tone = TONE_FLAGS[token]
        elif token in MODE_FLAGS:
            mode = MODE_FLAGS[token]
        elif index == 0 and token in TONE_ALIASES and len(tokens) > 1:
            tone = TONE_ALIASES[token]
        else:
            break
        index += 1
    return tone, mode, " ".join(tokens[index:])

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
    """/improve [tono] <texto> — rewrite the text and submit it as the user's message."""
    tone_arg, mode_arg, text = parse_command_args(raw_args)
    if not text:
        return COMMAND_USAGE
    if _CTX is None:
        return "/improve: el plugin no tiene contexto de sesión; reinicia Hermes."
    max_words = config_max_words(_CTX)
    tone = tone_arg or _CTX.get_config("tone.default", DEFAULT_TONE)
    mode = mode_arg or _CTX.get_config("mode.default", MODE_REWRITE)
    out = improve(_CTX, text, max_words=max_words, rewrite=True, force=True,
                  tone=tone, mode=mode)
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
    return _report(
        f"enviado · {len(text)}→{len(improved)} chars · {out.get('tone')}/{out.get('mode')}"
        f" · {out.get('model') or 'cache'}{tail}"
    )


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
        description="Rewrite a prompt for clarity in a chosen register, analysis first.",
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
