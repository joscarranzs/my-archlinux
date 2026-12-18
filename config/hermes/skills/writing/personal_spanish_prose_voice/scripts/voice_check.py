#!/usr/bin/env python3
"""Check a Spanish draft against the user's personal prose voice profile.

Usage:
    python3 voice_check.py draft.txt

Checks:
  openers       every paragraph starts with a first-person marker (Quiero, Me..., Deseo, Pienso...)
  sentence-len  mean sentence length between 20 and 50 words; no sentence above 60
  commas        at least 1.2 commas per sentence (comma-chained clauses)
  banned        AI connectors/jargon (asimismo, en conclusion, sinergia, paisaje, ambito...)
  lists         no bullet or numbered list lines
  punctuation   no semicolons or em dashes
  length        no more than 5 paragraphs

Exit code 1 when any finding is reported, 0 when clean, 2 on usage/IO errors.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

OPENERS = {
    "quiero", "me", "deseo", "pienso", "siento", "creo", "espero", "necesito",
    "temo", "sueno", "sueño", "opino", "considero", "mi", "nos",
}
BANNED = [
    "asimismo", "por consiguiente", "en conclusión", "en conclusion", "en resumen",
    "en definitiva", "cabe destacar", "cabe mencionar", "es importante señalar",
    "es importante destacar", "sinergia", "paradigma", "holístico", "holistica",
    "holística", "robusto", "robusta", "integral", "vibrante", "intrincado",
    "meticuloso", "inquebrantable", "miríada", "plétora", "paisaje", "ámbito", "ambito",
    "testimonio", "juega un papel", "empoderar", "desbloquear", "transformador",
    "vanguardia", "optimizar", "facilitar", "utilizar", "además", "ademas",
    "hoy en día", "hoy en dia", "en el mundo actual",
]
WORD_RE = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+")
SENT_SPLIT = re.compile(r"(?<=[.!?…])\s+")
BULLET_RE = re.compile(r"^\s*(?:[-*•]\s+|\d+[.)]\s+)")


def analyze(label: str, raw: str) -> list[str]:
    findings: list[str] = []
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", raw) if p.strip()]
    sentences: list[str] = []
    for paragraph in paragraphs:
        sentences.extend(s.strip() for s in SENT_SPLIT.split(paragraph) if s.strip())
    lengths = [len(WORD_RE.findall(s)) for s in sentences]
    words = WORD_RE.findall(raw)
    commas = raw.count(",")
    semicolons = raw.count(";")
    dashes = raw.count("\u2014") + raw.count("\u2013")

    print(f"== {label}")
    print(f"paragraphs={len(paragraphs)} sentences={len(sentences)} words={len(words)}")
    if not lengths:
        findings.append("empty draft")
        return findings
    mean = sum(lengths) / len(lengths)
    per_sentence_commas = commas / len(sentences)
    print(f"mean_sentence_length={mean:.1f} min={min(lengths)} max={max(lengths)}")
    print(f"commas={commas} ({per_sentence_commas:.1f} per sentence) semicolons={semicolons} dashes={dashes}")

    if len(paragraphs) > 5:
        findings.append(f"length: {len(paragraphs)} paragraphs; keep the three-move structure within 5")
    if mean < 20:
        findings.append(f"sentence-len: mean {mean:.1f} is choppy for this voice; chain clauses to 25-45 words")
    if mean > 50:
        findings.append(f"sentence-len: mean {mean:.1f} is too long; split the worst sentence")
    for index, length in enumerate(lengths, start=1):
        if length > 60:
            findings.append(f"sentence-len: sentence {index} has {length} words; split it")
    if per_sentence_commas < 1.2:
        findings.append(f"commas: {per_sentence_commas:.1f} per sentence; this voice chains clauses with commas")
    if semicolons or dashes:
        findings.append("punctuation: semicolons or dashes found; use commas and periods")

    for index, paragraph in enumerate(paragraphs, start=1):
        match = WORD_RE.search(paragraph)
        first = match.group(0).lower() if match else ""
        if first not in OPENERS:
            findings.append(f"openers: paragraph {index} starts with '{first}'; open with a first-person marker")

    lowered = raw.lower()
    for phrase in BANNED:
        if re.search(rf"(?<![a-záéíóúñü]){re.escape(phrase)}(?![a-záéíóúñü])", lowered):
            findings.append(f"banned: '{phrase}' is out of voice")

    for lineno, line in enumerate(raw.splitlines(), start=1):
        if BULLET_RE.match(line):
            findings.append(f"lists: line {lineno} is a list item; this voice uses prose")

    for finding in findings:
        print(f"FAIL {finding}")
    if not findings:
        print("PASS voice profile")
    print()
    return findings


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python3 voice_check.py draft.txt", file=sys.stderr)
        return 2
    path = Path(argv[1])
    if not path.is_file():
        print(f"not a file: {path}", file=sys.stderr)
        return 2
    findings = analyze(str(path), path.read_text(encoding="utf-8", errors="replace"))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
