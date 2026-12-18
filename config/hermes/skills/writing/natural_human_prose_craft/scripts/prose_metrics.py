#!/usr/bin/env python3
"""Advisory prose metrics: sentence rhythm, filler phrases and AI-tell words.

Usage:
    python3 prose_metrics.py draft.md [more files ...]
    python3 prose_metrics.py -            # read stdin

Prints sentence count, average length, standard deviation (rhythm variation),
short/long sentence share, paragraph stats, and flags filler phrases, AI-ish
vocabulary, contrast frames, em-dash density and repeated sentence openings.

Advisory only: exits 0 after reporting, 2 on usage/IO errors. A flag is a
prompt to reread a line, not a verdict about who wrote it.
"""
from __future__ import annotations

import re
import statistics
import sys
from pathlib import Path

FILLER = [
    r"in conclusion", r"in summary", r"to sum up", r"overall,", r"ultimately,",
    r"it is worth noting", r"it's worth noting", r"it is important to note",
    r"in today's", r"in the realm of", r"when it comes to",
    r"en resumen", r"en conclusi[oó]n", r"en definitiva", r"cabe destacar",
    r"cabe mencionar", r"es importante se[ñn]alar", r"es importante destacar",
    r"en el mundo actual", r"hoy en d[ií]a",
]
AI_WORDS = [
    "delve", "tapestry", "testament", "pivotal", "underscore", "underscores", "underscoring",
    "showcase", "showcasing", "foster", "fostering", "landscape", "realm", "seamless",
    "robust", "comprehensive", "crucial", "vibrant", "intricate", "meticulous", "meticulously",
    "unwavering", "myriad", "plethora", "leverage", "leveraging", "navigate", "paradigm",
    "holistic", "synergy", "transformative", "cutting-edge", "groundbreaking", "revolutionize",
    "empower", "unlock", "elevate", "streamline", "facilitate", "utilize", "furthermore",
    "moreover", "additionally",
    "sumergirse", "aprovechar", "sinergia", "hol[ií]stico", "transformador", "revolucionario",
    "vanguardia", "empoderar", "desbloquear", "optimizar", "facilitar", "utilizar", "asimismo",
    "por consiguiente", "fundamental", "robusto", "integral", "vibrante", "intrincado",
    "meticuloso", "inquebrantable", "mir[ií]ada", "pl[eé]tora", "paisaje", "[aá]mbito",
    "testimonio", "juega un papel", "papel crucial",
]
CONTRAST = [
    r"not only .{0,80}? but also", r"it'?s not (?:just|only) .{0,60}? it'?s",
    r"no solo .{0,80}? sino tambi[eé]n", r"no es solo .{0,60}? es ",
]
ABBREV = ["et al.", "e.g.", "i.e.", "vs.", "Dr.", "Mr.", "Mrs.", "Ms.", "p. ej.", "etc.", "Sr.", "Sra."]


def clean(text: str) -> str:
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.M)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = text.replace("**", "").replace("__", "").replace("`", "")
    return text


def split_sentences(paragraph: str) -> list[str]:
    guarded = paragraph
    for index, abbr in enumerate(ABBREV):
        guarded = guarded.replace(abbr, abbr.replace(".", f"\u2024{index}"))
    parts = re.split(r"(?<=[.!?\u2026])\s+", guarded)
    out = []
    for part in parts:
        for index in range(len(ABBREV)):
            part = part.replace(f"\u2024{index}", ".")
        if part.strip():
            out.append(part.strip())
    return out


def words_of(text: str) -> list[str]:
    return re.findall(r"[A-Za-z\u00c0-\u024f0-9][A-Za-z\u00c0-\u024f0-9'\-]*", text)


def analyze(label: str, raw: str) -> None:
    text = clean(raw)
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    sentences: list[str] = []
    for paragraph in paragraphs:
        sentences.extend(split_sentences(paragraph.replace("\n", " ")))
    lengths = [len(words_of(s)) for s in sentences if words_of(s)]
    words = words_of(text)
    print(f"== {label}")
    if not lengths:
        print("no sentences found")
        return
    mean = statistics.mean(lengths)
    stdev = statistics.pstdev(lengths) if len(lengths) > 1 else 0.0
    short = sum(1 for n in lengths if n < 10)
    long_ = sum(1 for n in lengths if n > 25)
    print(f"words={len(words)} sentences={len(lengths)} paragraphs={len(paragraphs)}")
    print(f"sentence length: mean={mean:.1f} stdev={stdev:.1f} min={min(lengths)} max={max(lengths)}")
    print(f"short(<10)={short * 100 // len(lengths)}% long(>25)={long_ * 100 // len(lengths)}%")
    if stdev < 4.0:
        print("flag rhythm: sentence lengths are very uniform (stdev < 4.0); vary short and long sentences")

    lowered = text.lower()
    for phrase in FILLER:
        hits = re.findall(phrase, lowered)
        if hits:
            print(f"flag filler: '{phrase}' x{len(hits)}")
    word_hits: dict[str, int] = {}
    for word in AI_WORDS:
        count = len(re.findall(rf"\b{word}\b", lowered))
        if count:
            word_hits[word] = count
    if word_hits:
        top = ", ".join(f"{w} x{n}" for w, n in sorted(word_hits.items(), key=lambda kv: -kv[1])[:12])
        print(f"flag vocabulary: {top}")
    for pattern in CONTRAST:
        hits = re.findall(pattern, lowered)
        if hits:
            print(f"flag contrast-frame: /{pattern}/ x{len(hits)}")
    dashes = text.count("\u2014")
    if dashes:
        per100 = dashes * 100.0 / max(len(words), 1)
        print(f"em-dashes={dashes} ({per100:.1f} per 100 words)")
        if per100 > 1.5:
            print("flag punctuation: em dashes are dense; prefer commas, colons or parentheses")
    firsts = [words_of(s)[0].lower() for s in sentences if words_of(s)]
    run_word, run_len = None, 0
    for first in firsts:
        if first == run_word:
            run_len += 1
        else:
            run_word, run_len = first, 1
        if run_len == 3:
            print(f"flag openings: three consecutive sentences start with '{first}'")
    print()


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("Usage: python3 prose_metrics.py draft.md [more ...] | -", file=sys.stderr)
        return 2
    for raw in argv[1:]:
        if raw == "-":
            analyze("stdin", sys.stdin.read())
            continue
        path = Path(raw)
        if not path.is_file():
            print(f"not a file: {raw}", file=sys.stderr)
            return 2
        analyze(str(path), path.read_text(encoding="utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
