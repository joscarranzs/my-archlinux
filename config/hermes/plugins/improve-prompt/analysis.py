"""Deterministic analysis of a user prompt, before any model is paid for.

The plugin has two cost levels: this module (free, pure Python) and the rewrite
call (one cheap auxiliary LLM call). Keeping the judgement here buys three
things:

1. A trivial message never reaches the model — "hola" is not a prompt to
   improve, and paying to find that out is silly.
2. The rewrite prompt lists what the analysis already found missing, so the
   model fills gaps deliberately instead of hallucinating structure.
3. Every rule is testable without a network or a model.

Nothing here invents content: ``scaffold`` copies the user's own words and
marks the gaps with ``[TODO: ...]`` so a human sees exactly what is unknown.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

# Below this many words there is nothing to structure. A prompt of six words can
# be perfectly clear ("borra el archivo temporal") and rewriting it only adds noise.
MIN_WORDS_TO_REWRITE = 8

# Above this, the prompt is usually a transcript pasted whole. Structure helps
# more than compression, but the rewrite must keep every constraint.
LONG_PROMPT_WORDS = 320

VAGUE_TERMS = (
    # Spanish — adjectives and pronouns, not verbs: "arregla el borde" is a task,
    # "arregla eso" is a shrug. Only the shrug is flagged.
    "mejor", "mejores", "bonito", "bonita", "bien", "lindo", "prolijo",
    "limpio", "moderno", "elegante", "rapido", "rápido", "optimo", "óptimo",
    "eso", "esto", "algo", "lo de", "cosas", "varias cosas",
    "funcione", "funcione bien", "como sea", "mas o menos", "más o menos",
    "lo antes posible", "bien hecho",
    # English
    "better", "nice", "clean", "modern", "pretty", "cool", "stuff", "things",
    "fix it", "sort it out", "asap", "somehow", "improve it", "make it work",
)

# Section markers already present in the text. Detection is deliberately blunt:
# a prompt that says "output:" anywhere already learned the lesson.
SECTION_MARKERS = {
    "goal": ("goal", "objective", "task:", "objetivo", "tarea:"),
    "context": ("context", "contexto", "background", "antecedentes", "currently"),
    "constraints": ("constraint", "restricción", "restriccion", "must not", "no toques",
                    "limitations", "requisitos", "requirements"),
    "output": ("output", "salida", "format", "formato", "returns", "responde en",
               "answer in", "json", "markdown"),
    "acceptance": ("acceptance", "done when", "criterio", "verifica", "verify",
                   "definition of done", "test", "prueba"),
    "examples": ("example", "ejemplo", "for instance", "e.g."),
}

QUESTION_STARTS = (
    "qué", "que ", "cómo", "como ", "cuál", "cual ", "cuándo", "cuando ", "dónde",
    "donde ", "por qué", "porque ", "quién", "quien ", "what", "how", "why", "when",
    "where", "which", "who", "is ", "are ", "can ", "could ", "should ", "do ", "does ",
)

IMPERATIVE_STARTS = (
    "crea", "crear", "haz", "hacer", "arregla", "arreglar", "borra", "borrar",
    "agrega", "añade", "anade", "implementa", "refactoriza", "revisa", "analiza",
    "escribe", "genera", "instala", "configura", "migra", "investiga", "busca",
    "explica", "resume", "traduce", "build", "create", "write", "fix", "add",
    "implement", "refactor", "review", "analyze", "generate", "install", "configure",
    "migrate", "research", "search", "explain", "summarize", "translate", "make",
)

# A prompt asking for two unrelated things at once is the most common reason a
# reply half-answers. Counting sentences is not a proxy for that — a well-written
# single task has several sentences — so the count only moves on imperative
# clause starts and explicit joiners ("y luego", "and also", "además").
_JOINERS = re.compile(r"\b(?:y también|y luego|y despues|y después|and also|and then|además|ademas)\b", re.I)
_SENTENCE_START = re.compile(r"(?:^|[.;:]\s+|\n\s*[-*]\s+)([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)")

# Code is a payload, not prose: a rewrite that reindents a snippet has changed
# the answer, no matter how good the surrounding English reads. Everything fenced
# and everything inline is extracted verbatim and checked again after the rewrite.
_FENCE = re.compile(r"(?P<fence>`{3,}|~{3,})[^\n]*\n(?P<body>.*?)(?P=fence)", re.S)
_INLINE = re.compile(r"(?<!`)`+(?!`)(?:[^`\n]+?)`+(?!`)")
# Markdown's other code form: four spaces or a tab. Two non-bullet lines minimum,
# so a normally indented paragraph or a nested list is not mistaken for a snippet.
_INDENTED = re.compile(r"(?:\A|\n)((?:(?: {4}|\t)[^\n]*\n?)+)")
_BULLET = re.compile(r"^(?:[-*+>]|\d+[.)])\s")


def _indented_code(text: str) -> list[str]:
    blocks: list[str] = []
    for match in _INDENTED.finditer(text):
        block = match.group(1).rstrip("\n")
        lines = [ln for ln in block.splitlines() if ln.strip()]
        if len(lines) < 2 or all(_BULLET.match(ln.strip()) for ln in lines):
            continue
        blocks.append(block)
    return blocks


def extract_code(text: str) -> list[str]:
    """Every code payload in *text*, exactly as written: fenced, inline, indented."""
    blocks = [m.group(0) for m in _FENCE.finditer(text)]
    rest = _FENCE.sub("", text)
    blocks += [m.group(0) for m in _INLINE.finditer(rest)]
    rest = _INLINE.sub("", rest)
    blocks += _indented_code(rest)
    return blocks


def code_preserved(original: str, rewrite: str) -> tuple[bool, list[str]]:
    """True when every code payload survived the rewrite byte for byte.

    Presence is checked as a substring count, never by re-parsing the rewrite: a
    rewrite that wraps the whole prompt in its own fence would confuse the fence
    regex. Returns the blocks the rewrite dropped or altered, so the caller can
    say why it refused the result instead of silently keeping the original.
    """
    normalized = rewrite.replace("\r\n", "\n")
    blocks = extract_code(original.replace("\r\n", "\n"))
    missing = [b for b, need in Counter(blocks).items() if normalized.count(b) < need]
    return (not missing, missing)


@dataclass
class Analysis:
    """What the deterministic pass observed. All fields are evidence, not opinion."""

    words: int
    sentences: int
    intent: str
    format: dict[str, bool]
    sections: dict[str, bool]
    vague: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    asks: int = 1
    verdict: str = "rewrite"

    def as_dict(self) -> dict[str, Any]:
        return {
            "words": self.words,
            "sentences": self.sentences,
            "intent": self.intent,
            "has_structure": any(self.format.values()) or any(self.sections.values()),
            "format": {k: v for k, v in self.format.items() if v},
            "sections_present": [k for k, v in self.sections.items() if v],
            "vague_terms": self.vague,
            "missing": self.missing,
            "asks": self.asks,
            "verdict": self.verdict,
        }


def _words(text: str) -> list[str]:
    return re.findall(r"[\wáéíóúüñÁÉÍÓÚÜÑ'-]+", text)


def detect_format(text: str) -> dict[str, bool]:
    """Cheap shape markers: has the author already used structure?"""
    lines = text.splitlines()
    return {
        "headings": any(re.match(r"^\s{0,3}#{1,4}\s+\S", line) for line in lines),
        "bullets": any(re.match(r"^\s*[-*•]\s+\S", line) for line in lines),
        "numbered": any(re.match(r"^\s*\d+[.)]\s+\S", line) for line in lines),
        "code_fence": "```" in text,
        "xml_tags": bool(re.search(r"</?[a-zA-Z][\w-]*>", text)),
        "blank_lines": sum(1 for line in lines if not line.strip()) >= 2,
    }


def detect_sections(text: str) -> dict[str, bool]:
    lowered = text.lower()
    return {
        name: any(marker in lowered for marker in markers)
        for name, markers in SECTION_MARKERS.items()
    }


def detect_intent(text: str) -> str:
    stripped = text.strip().lower()
    if stripped.endswith("?") or stripped.startswith(QUESTION_STARTS):
        return "question"
    first = _words(stripped)[:1]
    if first and first[0] in IMPERATIVE_STARTS:
        return "instruction"
    return "statement"


def find_vague(text: str) -> list[str]:
    lowered = text.lower()
    found: list[str] = []
    for term in VAGUE_TERMS:
        if re.search(rf"(?<!\w){re.escape(term)}(?!\w)", lowered) and term not in found:
            found.append(term)
    return found


def count_asks(text: str) -> int:
    """How many distinct requests share one message.

    Only imperative clause starts and explicit joiners count. A multi-sentence
    statement of one task stays at 1, which is what keeps a well-written prompt
    out of the rewrite path.
    """
    clean = text.strip()
    if not clean:
        return 1
    imperatives = 0
    for match in _SENTENCE_START.finditer(clean):
        if match.group(1).lower() in IMPERATIVE_STARTS:
            imperatives += 1
    joiners = len(_JOINERS.findall(clean))
    return max(1, imperatives, joiners + 1 if joiners else 1)


def missing_blocks(sections: dict[str, bool], words: int) -> list[str]:
    """Which blocks the rewrite should add, in the order they are worth adding."""
    missing: list[str] = []
    if not sections["context"]:
        missing.append("context")
    if not sections["constraints"]:
        missing.append("constraints")
    if not sections["output"]:
        missing.append("output")
    if not sections["acceptance"] and words >= MIN_WORDS_TO_REWRITE:
        missing.append("acceptance")
    return missing


def analyze(text: str) -> Analysis:
    """Run every cheap check. Never raises on odd input; empty text is a skip."""
    raw = text or ""
    words = _words(raw)
    sentences = max(1, len(re.findall(r"[.!?]+(?:\s|$)", raw)))
    fmt = detect_format(raw)
    sections = detect_sections(raw)
    intent = detect_intent(raw)
    vague = find_vague(raw)
    asks = count_asks(raw)
    structured = any(fmt.values()) or sum(sections.values()) >= 3

    if len(words) < MIN_WORDS_TO_REWRITE:
        verdict = "skip:short"
    elif intent == "question" and asks == 1 and not vague:
        verdict = "skip:question"
    elif structured and not vague and asks == 1:
        verdict = "skip:already-structured"
    else:
        verdict = "rewrite"

    return Analysis(
        words=len(words),
        sentences=sentences,
        intent=intent,
        format=fmt,
        sections=sections,
        vague=vague,
        missing=missing_blocks(sections, len(words)),
        asks=asks,
        verdict=verdict,
    )


def should_rewrite(analysis: Analysis) -> bool:
    return analysis.verdict == "rewrite"


# The one shape, mirrored from ``SHAPE`` in __init__.py so the free scaffold and the
# paid rewrite never drift apart. Four headings are mandatory, three are dropped when
# there is nothing to put in them.
HEADINGS = (
    "# TIPO DE PETICIÓN",
    "# CONTEXTO",
    "# OBJETIVO",
    "# ALCANCE Y CRITERIOS",
    "# INSTRUCCIONES",
    "# FORMATO DE SALIDA",
    "# RESTRICCIONES",
)
_MANDATORY = ("# TIPO DE PETICIÓN", "# CONTEXTO", "# OBJETIVO", "# FORMATO DE SALIDA")

# A gap the analysis found, and where in the shape it belongs.
_GAP_BLOCKS = {
    "context": "# CONTEXTO",
    "acceptance": "# ALCANCE Y CRITERIOS",
    "output": "# FORMATO DE SALIDA",
    "constraints": "# RESTRICCIONES",
}
_GAP_HINTS = {
    "context": "dónde vive esto — stack, archivos o enlace, y el estado actual",
    "acceptance": "un criterio verificable — un comando, un test, una medida",
    "output": "forma exacta — archivo, diff, longitud, idioma",
    "constraints": "qué no debe cambiar, límites, lo ya intentado",
}
# Only the intent the deterministic pass can prove, never a guess at a finer taxonomy.
_KINDS = {"question": "consulta", "instruction": "instrucción", "statement": "declaración"}


def scaffold(text: str, analysis: Analysis) -> str:
    """Build the shape from the user's own words plus explicit gaps.

    The original text is copied verbatim under ``# OBJETIVO``: nothing is reworded, so
    the author can spot a misreading immediately. Nothing here is invented — an unknown
    is a ``[TODO: ...]`` and an optional block with no evidence simply disappears.
    """
    blocks: dict[str, list[str]] = {heading: [] for heading in HEADINGS}
    blocks["# TIPO DE PETICIÓN"] = [f"- {_KINDS.get(analysis.intent, 'declaración')}"]
    blocks["# OBJETIVO"] = [text.strip() or "- [TODO: escribe la petición]"]
    for gap in analysis.missing:
        heading = _GAP_BLOCKS[gap]
        blocks[heading].append(f"- [TODO: {_GAP_HINTS[gap]}]")
    for heading in _MANDATORY:  # present even when the author already answered it
        if not blocks[heading]:
            blocks[heading].append("- Ya indicado en la petición original.")
    if analysis.asks > 1:
        blocks["# INSTRUCCIONES"].append(
            f"- [TODO: ordena las {analysis.asks} peticiones; la primera va primero]"
        )
    if analysis.vague:
        blocks["# ALCANCE Y CRITERIOS"].append(
            f"- Términos vagos detectados: {', '.join(analysis.vague)}. "
            "Di la propiedad medible en su lugar."
        )
    if analysis.words > LONG_PROMPT_WORDS:
        blocks["# RESTRICCIONES"].append(
            f"- {analysis.words} palabras: conserva las restricciones y recorta la narración."
        )
    lines: list[str] = []
    for heading in HEADINGS:
        if blocks[heading]:
            lines += [heading, *blocks[heading], ""]
    return "\n".join(lines).strip() + "\n"


def render_report(text: str, analysis: Analysis) -> str:
    """Human-facing summary for the slash command when no rewrite is requested."""
    data = analysis.as_dict()
    lines = [
        f"verdict: {data['verdict']}",
        f"words: {data['words']} · intent: {data['intent']} · asks: {data['asks']}",
        f"structure: {', '.join(data['format']) or 'none'}"
        f" · sections: {', '.join(data['sections_present']) or 'none'}",
    ]
    if data["vague_terms"]:
        lines.append(f"vague: {', '.join(data['vague_terms'])}")
    if data["missing"]:
        lines.append(f"missing: {', '.join(data['missing'])}")
    return "\n".join(lines)
