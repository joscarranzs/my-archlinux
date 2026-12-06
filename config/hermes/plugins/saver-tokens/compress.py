"""Deterministic compactor for tool output — the engine behind saver-tokens.

Everything here is pure: text in, a :class:`Shrink` out (or ``None`` to decline).
No network, no state, no logging side effects. The hooks in ``__init__.py`` own
the I/O, the ledger and the config.

Three rules govern the whole file:

1. **Payload is verbatim.** Error text, paths, counts, test summaries, added and
   removed diff lines, numeric values, keys and exit status are copied, never
   paraphrased. A sampler that rounds a number is worse than no sampler.
2. **Fail open.** Unknown shape, ambiguous evidence, thin win or any exception
   returns ``None`` and the caller ships the original bytes. The compactor is
   never the reason a result is missing.
3. **Documents and code are payload, not noise.** Prose, markdown, source
   listings and YAML/TOML config are refused outright: summarizing them is data
   loss with extra steps.

Shape choice is evidence-driven on purpose. A ``grep`` of Python symbols is not
a log; a README that says "3 failed" is not a test report. Guessing there is how
a compressor eats the answer.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

# --------------------------------------------------------------------------- #
# Thresholds (calibrated in scripts/bench.py against real captures)
# --------------------------------------------------------------------------- #

# Below this the footer costs more attention than the shrink saves.
MIN_BYTES = 1_500

# A shrink that keeps more than this share of the original is not worth the
# risk of dropping a fact. 0.70 = accept anything that saves 30% or more.
MAX_KEEP_RATIO = 0.70

# Ceiling on a summary. Past this, the oldest spans go first: in a log or a test
# run the interesting part is almost always the end.
MAX_SUMMARY_BYTES = 9_000

# One token per this many bytes. Only used for display; the savings RATIO is
# byte-exact, so a wrong constant never inflates a claim.
BYTES_PER_TOKEN = 3.5

# Above this, park the untouched text on disk so the footer can promise a real
# path. Below it, the model can simply re-run the command.
SPILL_MIN_BYTES = 8_000
SPILL_MAX_BYTES = 3_000_000


# --------------------------------------------------------------------------- #
# Result
# --------------------------------------------------------------------------- #


@dataclass
class Shrink:
    """What a compressor produced."""

    text: str
    kind: str
    note: str = ""
    extra: dict = field(default_factory=dict)

    def stats(self, original: str) -> dict:
        before = byte_len(original)
        after = byte_len(self.text)
        return {
            "kind": self.kind,
            "before_bytes": before,
            "after_bytes": after,
            "saved_bytes": before - after,
            "ratio": round(after / before, 4) if before else 1.0,
        }


def byte_len(text: str) -> int:
    return len(text.encode("utf-8", "replace"))


def est_tokens(text: str) -> int:
    return int(byte_len(text) / BYTES_PER_TOKEN)


def fmt_bytes(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


# --------------------------------------------------------------------------- #
# Normalisation (lossless)
# --------------------------------------------------------------------------- #

_ANSI = re.compile(
    r"\x1b\[[0-9;?]*[ -/]*[@-~]"          # CSI
    r"|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)"  # OSC
    r"|\x1b[@-Z\\-_]"                      # single-char escapes
    r"|[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]"   # control chars, keep \t \n \r
)


def strip_ansi(text: str) -> str:
    """Drop escape sequences and control bytes. Never payload in a tool result."""
    return _ANSI.sub("", text)


def unfold_progress(text: str) -> str:
    """Keep the final frame of carriage-return progress bars.

    ``pip``/``curl``/``npm`` redraw one line hundreds of times with ``\\r``; only
    the last frame carries information.
    """
    if "\r" not in text:
        return text
    out = []
    for line in text.split("\n"):
        if "\r" in line:
            frames = [f for f in line.split("\r") if f.strip()]
            line = frames[-1] if frames else line
        out.append(line)
    return "\n".join(out)


def collapse_runs(lines: list[str], min_run: int = 3) -> list[str]:
    """Collapse consecutive identical lines into ``line  (xN)``."""
    out: list[str] = []
    run = 0
    for line in lines:
        if out and line == out[-1] and line.strip():
            run += 1
            continue
        if run:
            out[-1] = f"{out[-1]}  (x{run + 1})"
        run = 0
        out.append(line)
    if run:
        out[-1] = f"{out[-1]}  (x{run + 1})"
    return out


_TRAILING_WS = re.compile(r"[ \t]+$", re.MULTILINE)
_BLANK_RUN = re.compile(r"\n{4,}")


def tidy(text: str) -> str:
    """Trailing whitespace and long blank runs. Alignment is not payload."""
    return _BLANK_RUN.sub("\n\n\n", _TRAILING_WS.sub("", text))


def normalise(text: str) -> str:
    unfolded = unfold_progress(strip_ansi(text))
    return tidy("\n".join(collapse_runs(unfolded.split("\n"))))


# --------------------------------------------------------------------------- #
# Shape evidence
# --------------------------------------------------------------------------- #

# Uppercase severity tokens, exception/traceback shapes and hard failure verbs
# are real signal. A bare lowercase "error" is not: structured logs carry
# ``"error": null`` on every line.
_HARD = re.compile(
    r"(?:"
    r"\b(?:FATAL|CRITICAL|PANIC|ERROR|WARNING|SEVERE|FAILED|FAIL)\b"
    r"|Traceback \(most recent call last\)"
    r'|^\s*File "[^"]+", line \d+'
    r"|\b[A-Z]\w*(?:Error|Exception|Warning|Exit):"
    r"|\b(?:panic:|fatal error:)"
    r"|(?i:\b(?:failed|failure|denied|refused|timed out|no such file"
    r"|permission denied|segfault|not found|connection reset)\b)"
    r"|^\s*E\s+\w"        # pytest assertion detail line
    r"|^\s*>\s+assert"    # pytest failing expression
    r")"
)

_TEST_MARKER = re.compile(
    r"^(?:Ran \d+ tests? in .*"
    r"|OK$|OK \(.*"
    r"|FAILED \(.*"
    r"|={3,} \d+ (?:passed|failed|error).*"
    r"|-{3,} \d+ (?:passed|failed|error).*"
    r"|(?:FAIL|ERROR): \S+"
    r"|\d+ (?:passed|failed|error|skipped)(?:, .*)? in \d+\.\d+s"
    r")",
    re.MULTILINE,
)

_TEST_SUMMARY = re.compile(
    r"^(?:Ran \d+ tests? in .*|OK$|OK \(.*|FAILED \(.*"
    r"|={3,} .*={3,}$|-{3,} .*-{3,}$"
    r"|.*\b\d+ (?:passed|failed|error[s]?|skipped)\b.*"
    r"|(?:FAIL|ERROR): \S+.*)$",
    re.MULTILINE,
)

# A prose document (markdown, or any text built on bullets, headings, quotes and
# fences) is the payload the user asked to read.
_MD_LINE = re.compile(r"^\s*(?:#{1,6} |[-*+>] |\d+\. |```|\| )")

# Source listings: refusal evidence.
_CODE_LINE = re.compile(
    r"^\s*(?:def |class |import |from \w+ import |function |const |let |var "
    r"|public |private |protected |#include|package |func |fn |impl |struct "
    r"|if \(|for \(|while \(|return |else:|elif |try:|except |@\w+|\}\s*$|\)\s*;?\s*$)"
)

_LOG_PREFIX = re.compile(
    r"^(?:[A-Z][a-z]{2} +\d+ \d\d:\d\d:\d\d \S+ [^:\s]+(?:\[\d+\])?: "
    r"|\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d[.,]?\d* +(?:[\w.]+ +)?"
    r"|\[\d{4}-\d\d-\d\d[ T][^\]]*\] )"
)

_LOG_LEVEL = re.compile(
    r"\b(?:TRACE|DEBUG|INFO|NOTICE|WARN|WARNING|ERROR|CRIT|CRITICAL|FATAL"
    r"|SEVERE|PANIC|EMERG|ALERT)\b"
)

_DIFF_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@")

_PATH_LINE = re.compile(r"^(?:\.{0,2}/|/|~\/|[A-Za-z]:\\)[\w./@+-]*\S*$")


def _lines(text: str) -> list[str]:
    return text.splitlines()


def looks_like_prose(text: str) -> bool:
    """True when the text is a document, not command noise."""
    lines = [ln for ln in _lines(text) if ln.strip()]
    if len(lines) < 20:
        return False
    marked = sum(1 for ln in lines if _MD_LINE.match(ln))
    return marked / len(lines) >= 0.20


def looks_like_code(text: str) -> bool:
    """True when the text reads like a source listing."""
    lines = [ln for ln in _lines(text) if ln.strip()]
    if len(lines) < 20:
        return False
    coded = sum(1 for ln in lines if _CODE_LINE.match(ln))
    return coded / len(lines) >= 0.25


def log_signal(text: str) -> bool:
    """True when the text looks like a log, not source code or a listing."""
    lines = [ln for ln in _lines(text) if ln.strip()]
    if len(lines) < 10:
        return False
    if "Traceback (most recent call last)" in text:
        return True
    stamped = sum(1 for ln in lines if _LOG_PREFIX.match(ln))
    leveled = sum(1 for ln in lines if _LOG_LEVEL.search(ln))
    return stamped / len(lines) >= 0.20 or leveled / len(lines) >= 0.20


def path_signal(text: str) -> bool:
    lines = [ln for ln in _lines(text) if ln.strip()]
    if len(lines) < 30:
        return False
    hits = sum(1 for ln in lines if _PATH_LINE.match(ln))
    return hits / len(lines) >= 0.85


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #


def _spans(indices: list[int]) -> list[tuple[int, int]]:
    """Collapse sorted line indices into contiguous runs."""
    out: list[tuple[int, int]] = []
    start = prev = -1
    for index in indices:
        if start < 0:
            start = prev = index
        elif index == prev + 1:
            prev = index
        else:
            out.append((start, prev))
            start = prev = index
    if start >= 0:
        out.append((start, prev))
    return out


def _dedupe(lines: list[str]) -> list[str]:
    """Collapse consecutive lines that differ only in their timestamp/level."""
    out: list[str] = []
    run_key = None
    run_count = 0
    for line in lines:
        key = _LOG_PREFIX.sub("", line).strip()
        if out and key == run_key:
            run_count += 1
            continue
        if run_count:
            out[-1] = f"{out[-1].rstrip()}  (x{run_count + 1})"
        run_key = key
        run_count = 0
        out.append(line)
    if out and run_count:
        out[-1] = f"{out[-1].rstrip()}  (x{run_count + 1})"
    return out


def _budget(lines: list[str], keep: int, note: str, at: int = 12) -> list[str]:
    """Trim the middle of a summary until it fits, saying how much went."""
    body = list(lines)
    dropped = 0
    while body and byte_len("\n".join(body)) > keep:
        # Drop one line out of every three from the middle: distinct spans at
        # the end (recent, usually decisive) survive longer than the head.
        if len(body) < 12:
            body = body[:-1]
            dropped += 1
            continue
        cut = max(1, len(body) // 8)
        mid = max(1, len(body) // 3)
        del body[mid : mid + cut]
        dropped += cut
    if dropped:
        body.insert(min(len(body), at), f"  [{note}: {dropped} lines]")
    return body


def _num(n: int) -> str:
    return f"{n:,}"


# --------------------------------------------------------------------------- #
# JSON
# --------------------------------------------------------------------------- #

_MAX_SAMPLE_ITEMS = 3
_CONSTANT_SCAN = 40


def _summarise_objects(items: list[dict]) -> str:
    """Shape, count, constant fields and a head/tail sample. Keys always survive."""
    keys: list[str] = []
    for item in items[:_CONSTANT_SCAN]:
        for key in item:
            if key not in keys:
                keys.append(key)

    constants: list[str] = []
    for key in keys:
        held = [item.get(key) for item in items[:_CONSTANT_SCAN] if key in item]
        if len(held) >= min(len(items), 3) and all(v == held[0] for v in held):
            value = json.dumps(held[0], ensure_ascii=False)
            if len(value) <= 120:
                constants.append(f"{key}={value}")

    sample = items[:_MAX_SAMPLE_ITEMS]
    if len(items) > _MAX_SAMPLE_ITEMS + 1:
        sample = sample + ["..."]
    sample = sample + items[-2:] if len(items) > 5 else items

    head = f"JSON array, {_num(len(items))} objects"
    if constants:
        head += f"\nconstant: {', '.join(constants)}"
    body = json.dumps(sample, ensure_ascii=False, indent=1)
    return f"{head}\nkeys: {', '.join(keys[:40])}\nhead/tail sample:\n{body}"


def _shrink_json_value(data) -> str | None:
    if isinstance(data, dict):
        keys = list(data.keys())
        if len(keys) == 1 and isinstance(next(iter(data.values())), (list, dict)):
            return _shrink_json_value(next(iter(data.values())))
        scalars = {k: v for k, v in data.items() if not isinstance(v, (list, dict))}
        containers = {k: v for k, v in data.items() if isinstance(v, (list, dict))}
        parts = [f"JSON object, {len(keys)} keys: {', '.join(keys[:40])}"]
        if scalars and len(json.dumps(scalars, ensure_ascii=False)) <= 400:
            parts.append(
                "scalars: " + ", ".join(
                    f"{k}={json.dumps(v, ensure_ascii=False)[:60]}" for k, v in scalars.items()
                )[:400]
            )
        for key, value in containers.items():
            if isinstance(value, list):
                parts.append(f"{key}: array[{len(value)}]")
            else:
                parts.append(f"{key}: object{{{len(value)} keys}}")
        return "\n".join(parts)

    if isinstance(data, list):
        if not data:
            return None
        if all(isinstance(item, dict) for item in data):
            return _summarise_objects(data)
        scalars = [item for item in data if not isinstance(item, (list, dict))]
        if len(scalars) == len(data):
            head = ", ".join(json.dumps(v, ensure_ascii=False)[:80] for v in data[:20])
            tail = "" if len(data) <= 20 else f" … last: {json.dumps(data[-1], ensure_ascii=False)[:80]}"
            return f"JSON array of {_num(len(data))} scalars: {head}{tail}"
        return f"JSON array of {len(data)} mixed values"

    return None


def shrink_json(text: str) -> str | None:
    data = json.loads(text)
    return _shrink_json_value(data)


def shrink_jsonl(text: str) -> str | None:
    """JSON Lines: parse what is parseable, summarise as an array."""
    if "\n" not in text:
        return None
    rows = []
    for line in _lines(text)[:500]:
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except (ValueError, TypeError):
            return None
    if len(rows) < 20 or not all(isinstance(r, dict) for r in rows):
        return None
    return f"{_summarise_objects(rows)}\n({len(rows)} lines parsed; file may hold more)"


# --------------------------------------------------------------------------- #
# Logs
# --------------------------------------------------------------------------- #


# Lines longer than this are cut in the middle when they carry no failure.
# A journal line from docker/k8s re-states context in a 300-char JSON; the head
# identifies who spoke and the tail carries the detail. The middle is padding.
_ELIDE_OVER = 190
_ELIDE_HEAD = 105
_ELIDE_TAIL = 70


def elide_middle(line: str) -> str:
    """Cut the middle of an over-long, non-decisive line, and say how much went.

    Never applied to a line that carries a failure or a severity token: those
    must survive character for character (``test_sparse_log_keeps_every_error_verbatim``).
    """
    size = len(line)
    if size <= _ELIDE_OVER or _HARD.search(line):
        return line
    if re.search(r"\b(?:ERROR|FATAL|CRITICAL|PANIC|SEVERE|WARN|WARNING|Traceback)\b", line):
        return line
    dropped = size - _ELIDE_HEAD - _ELIDE_TAIL
    if dropped < 40:
        return line
    return f"{line[:_ELIDE_HEAD]} …[{dropped} chars elided]… {line[-_ELIDE_TAIL:]}".strip()


def shrink_log(text: str) -> str | None:
    """Keep decisive lines plus local context; collapse repeats.

    The span cap is loose on purpose: ``_budget`` already enforces a byte
    ceiling and reports what it dropped, so an arbitrary span limit would only
    add a second, silent way to lose a failure line.
    """
    lines = _lines(text)
    wanted: list[int] = []
    for index, line in enumerate(lines):
        if _HARD.search(line):
            wanted.extend(range(max(0, index - 2), min(len(lines), index + 3)))
    if not wanted:
        return None

    kept: list[str] = []
    spans = _spans(sorted(set(wanted)))
    for start, end in spans[:200]:
        if kept:
            kept.append("  ...")
        kept.extend(elide_middle(line) for line in _dedupe(lines[start : end + 1]))
    if len(spans) > 200:
        kept.append(f"  ... and {len(spans) - 200} more spans")

    errors = sum(1 for ln in lines if re.search(r"\b(?:ERROR|FATAL|CRITICAL|PANIC|SEVERE)\b", ln))
    warnings = sum(1 for ln in lines if re.search(r"\b(?:WARN|WARNING)\b", ln))
    header = (
        f"{_num(len(lines))} log lines → {len(spans)} relevant spans"
        f" (severity {errors}E/{warnings}W, tracebacks, failures, ±2 context):"
    )
    return "\n".join(_budget([header, *kept], MAX_SUMMARY_BYTES, "older spans dropped to fit"))


# --------------------------------------------------------------------------- #
# Tests
# --------------------------------------------------------------------------- #


def shrink_tests(text: str) -> str | None:
    lines = _lines(text)
    kept: list[str] = []
    for index, line in enumerate(lines):
        if _TEST_SUMMARY.match(line):
            kept.append(line)
        elif _HARD.search(line):
            # A failing assertion needs its own line and what came next
            # (`E   assert 3 == 4` / `AttributeError: ...`).
            kept.extend(lines[index : min(len(lines), index + 2)])
    if not kept:
        return None
    kept = _dedupe(kept)
    body = [f"test output: {_num(len(lines))} lines → decisive lines only (failures + summary):"]
    body.extend(kept[:150])
    if len(kept) > 150:
        body.append(f"  ... and {len(kept) - 150} more")
    return "\n".join(_budget(body, MAX_SUMMARY_BYTES, "lines dropped to fit"))


# --------------------------------------------------------------------------- #
# Diffs
# --------------------------------------------------------------------------- #


# Context trimming alone rarely passes 30%, but a reviewable diff is payload:
# dropping hunks is how a reviewer misses half a patch. The ceiling is high on
# purpose, and the note goes at the top so it cannot split a `diff --git` block.
MAX_DIFF_BYTES = 30_000


def shrink_diff(text: str) -> str | None:
    """All added/removed lines verbatim; unchanged context trimmed to 1 line per side.

    Only lines that start with a single space *inside a hunk* are dropped —
    commit headers, mode lines, ``\\ No newline`` markers and every +/- line are
    copied. The previously-tried "keep only diff-ish lines" rule ate commit
    messages, which is exactly the payload of ``git log -p``.
    """
    lines = _lines(text)
    if not any(_DIFF_HUNK.match(ln) for ln in lines):
        return None

    out: list[str] = []
    in_hunk = False
    contexts_in_run = 0
    for line in lines:
        if _DIFF_HUNK.match(line):
            in_hunk = True
            contexts_in_run = 0
            out.append(line)
            continue
        if in_hunk and line.startswith(" "):
            contexts_in_run += 1
            if contexts_in_run <= 1:
                out.append(line)
            continue
        if in_hunk and line.startswith(("+", "-", "\\")):
            contexts_in_run = 0
            out.append(line)
            continue
        # Anything else ends the hunk (diff --git, commit header, blank line,
        # trailing prose) and is kept verbatim.
        in_hunk = False
        out.append(line)

    if len(out) >= len(lines):
        return None
    files = sum(1 for ln in lines if ln.startswith("diff --git"))
    added = sum(1 for ln in lines if ln.startswith("+") and not ln.startswith("+++"))
    removed = sum(1 for ln in lines if ln.startswith("-") and not ln.startswith("---"))
    header = (
        f"diff: {files} file(s), +{added}/-{removed} lines. "
        "Every added and removed line is verbatim; unchanged context trimmed to 1 line per side."
    )
    kept = _budget([header, *out], MAX_DIFF_BYTES, "hunks dropped to fit", at=0)
    note = "" if len(kept) <= len(out) + 1 else "and budget-trimmed"
    if note:
        kept[0] = header.replace("trimmed to 1 line per side.", "trimmed to 1 line per side; " + note + ".")
    return "\n".join(kept)


# --------------------------------------------------------------------------- #
# Path listings
# --------------------------------------------------------------------------- #


def _common_dir_prefix(lines: list[str]) -> str:
    """Longest shared prefix that ends on a directory boundary, or ``""``.

    Ending on ``/`` is what keeps this safe: a shared run of indentation is not
    a path prefix, and eliding it would corrupt a source listing.
    """
    if not lines:
        return ""
    prefix = lines[0]
    for line in lines[1:]:
        while not line.startswith(prefix):
            # Peel the trailing separator before searching, or a prefix that
            # already ends in "/" finds its own last character and never shrinks.
            body = prefix[:-1] if prefix.endswith(("/", "\\")) else prefix
            cut = max(body.rfind("/"), body.rfind("\\"))
            if cut <= 0:
                return ""
            shorter = prefix[: cut + 1]
            if len(shorter) >= len(prefix):
                return ""
            prefix = shorter
    if len(prefix) < 12 or not prefix.endswith(("/", "\\")):
        return ""
    shared = sum(1 for line in lines if line.startswith(prefix))
    return prefix if shared >= len(lines) * 0.9 else ""


_VERSION = re.compile(r"^(?:[rv]?\d[\w.+~:]*|\d+)(?:[.\-+~:][\w.+~:\-]+)+$")
_TWO_COL = re.compile(r"^(\S+)[ \t]+(\S+)$")


def shrink_name_version(text: str) -> str | None:
    """``pacman -Q`` / ``pip freeze`` / ``npm ls``: every name, versions elided.

    The names are the payload — they answer "is X installed". The version column
    is half the bytes and is re-derivable with one targeted query, which is
    cheaper than shipping 400 versions the model will not read.

    Three guards keep prose and metric dumps out: every row two columns, every
    second column a dotted/separated version string, every name distinct. A list
    of ``cpu 12.5`` samples repeats its first column and is declined.
    """
    lines = [ln for ln in _lines(text) if ln.strip()]
    if len(lines) < 40:
        return None
    names: list[str] = []
    for line in lines:
        match = _TWO_COL.match(line.strip())
        if not match or not _VERSION.match(match.group(2)):
            return None
        names.append(match.group(1))
    if len(set(names)) != len(names):
        return None
    head = (f"name list: {_num(len(names))} entries, versions elided "
            f"(query one name for its version):")
    body = [head, *names]
    return "\n".join(_budget(body, MAX_SUMMARY_BYTES, "names dropped to fit", at=1))


def _dir_tally(paths: list[str]) -> list[tuple[str, int]]:
    counts: dict[str, int] = {}
    for path in paths:
        key = path.rsplit("/", 1)[0] + "/" if "/" in path else "."
        counts[key] = counts.get(key, 0) + 1
    return sorted(counts.items(), key=lambda kv: -kv[1])


def shrink_prefix(text: str) -> str | None:
    """Lossless: emit a repeated path prefix once, then the bare suffixes.

    ``find`` and ``grep -rn`` repeat the same 40-char directory on every line.
    Printing it once and stripping it is a pure win: any path is reconstructible
    exactly, so nothing is lost.

    With many distinct directories no single prefix exists; then the listing is
    grouped by directory with every path of a thin directory kept whole.
    """
    lines = [ln for ln in _lines(text) if ln.strip()]
    if len(lines) < 30:
        return None
    prefix = _common_dir_prefix(lines)
    if not prefix:
        return None
    tally = _dir_tally(lines)
    if len(tally) >= 8:
        # Grouped form: the shape of the tree is what is being asked for.
        out = [f"path list: {_num(len(lines))} entries in {_num(len(tally))} directories:"]
        rest = []
        for directory, count in tally:
            if count >= 4:
                out.append(f"  {count:>4}  {directory}")
            else:
                rest.append(directory)
        shown = [ln for ln in lines if (ln.rsplit("/", 1)[0] + "/" if "/" in ln else ".") in rest]
        if shown:
            short = _common_dir_prefix(shown) or ""
            out.append(f"  {_num(len(shown))} entries in {_num(len(rest))} thin directories "
                       f"(prefix `{short}` elided):" if short else
                       f"  {_num(len(shown))} entries in {_num(len(rest))} thin directories:")
            cut = [ln[len(short):] if short and ln.startswith(short) else ln for ln in shown]
            out.extend(f"    {ln}" for ln in cut[:80])
            if len(cut) > 80:
                out.append(f"    ... and {_num(len(cut) - 80)} more")
        return "\n".join(_budget(out, MAX_SUMMARY_BYTES, "entries dropped to fit", at=1))
    bare = [ln[len(prefix):] if ln.startswith(prefix) else ln for ln in lines]
    head = f"path list: {_num(len(lines))} entries under `{prefix}`"
    out = _budget([head, *bare], MAX_SUMMARY_BYTES, "entries dropped to fit")
    if len(out) < len(bare) + 1:
        out[0] = head + " — budget-trimmed, the rest needs a narrower command"
    return "\n".join(out)


def shrink_match_blocks(text: str) -> str | None:
    """Path-grouped search rows: elide the shared directory once. Lossless.

    The shape is ``<file path>`` on its own line, then indented ``N: content``
    rows. Only the repeated directory is stripped; every path suffix and every
    row survives character for character.
    """
    lines = text.splitlines()
    if len(lines) < 40:
        return None
    path_lines = [ln for ln in lines if ln.strip() and not ln[0].isspace()]
    row_lines = [ln for ln in lines if ln.strip() and ln[0].isspace()]
    if len(path_lines) < 3 or len(row_lines) < 30:
        return None
    if any(":" not in ln for ln in row_lines[:20]):
        return None
    prefix = _common_dir_prefix(path_lines)
    if not prefix:
        return None
    out = [f"search rows: {_num(len(row_lines))} matches in {len(path_lines)} files "
           f"(directory prefix `{prefix}` elided, every path ends with the part shown)"]
    for line in lines:
        if not line.strip():
            continue
        if line[0].isspace():
            out.append(line)
        elif line.startswith(prefix):
            out.append(f"[{line[len(prefix):]}]")
        else:
            out.append(line)
    return "\n".join(_budget(
        out, MAX_SUMMARY_BYTES,
        "rows withheld to fit — re-run with offset or a narrower pattern", at=1,
    ))


_SYSTEMD_TABLE = re.compile(r"^\s*UNIT\s+LOAD\s+ACTIVE\s+SUB\s+DESCRIPTION", re.MULTILINE)
_BORING_STATES = {"running", "exited", "plugged", "waiting", "mounted", "auto-restart", "active"}
_LOAD_STATES = {"loaded", "not-found", "error", "masked", "bad-setting", "not-loaded"}


def shrink_systemd(text: str) -> str | None:
    """Systemd-style table: header, tally of states, rows that need a look."""
    if not _SYSTEMD_TABLE.search(text):
        return None
    raw_lines = _lines(text)
    header = re.sub(r"\s{2,}", "  ", raw_lines[0].strip())
    rows = []
    for line in raw_lines[1:]:
        parts = line.split()
        if len(parts) >= 4 and parts[1] in _LOAD_STATES and ("." in parts[0] or "@" in parts[0]):
            rows.append((parts, line))
    if len(rows) < 20:
        return None
    interesting = [
        line for parts, line in rows
        if not (parts[2] == "active" and parts[3] in _BORING_STATES)
    ]
    counts: dict[str, int] = {}
    for parts, _ in rows:
        counts[parts[2]] = counts.get(parts[2], 0) + 1
    tally = ", ".join(f"{k}={v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1]))
    kept = [header, f"{len(rows)} rows ({tally}). Rows needing a look:"]
    if interesting:
        kept.extend(re.sub(r"\s{2,}", "  ", line.strip()) for line in interesting[:40])
    else:
        kept.append("  (none)")
    if len(interesting) > 40:
        kept.append(f"  ... and {len(interesting) - 40} more")
    return "\n".join(kept)


_SIZE = re.compile(r"^\s*([\d.]+)\s*([KMGTPE]?)i?B?\s+(.+)$", re.IGNORECASE)
_UNIT = {"": 1, "K": 1e3, "M": 1e6, "G": 1e9, "T": 1e12, "P": 1e15, "E": 1e18}


def shrink_size_list(text: str) -> str | None:
    """``du``/``ls -lS`` output: totals per directory, then the largest entries."""
    lines = [ln for ln in _lines(text) if ln.strip()]
    parsed = []
    for line in lines:
        match = _SIZE.match(line)
        if not match:
            continue
        size = float(match.group(1)) * _UNIT.get(match.group(2).upper(), 1)
        parsed.append((size, line.strip(), match.group(3).strip()))
    if len(parsed) < 40 or len(parsed) < len(lines) * 0.8:
        return None

    tally = _dir_tally([path for _, _, path in parsed])
    total = sum(size for size, _, _ in parsed)
    if len(tally) >= 8:
        kept = [f"size list: {_num(len(parsed))} entries, {_fmt_units(total)} total, "
                f"per directory:"]
        sums: dict[str, float] = {}
        for size, _, path in parsed:
            key = path.rsplit("/", 1)[0] + "/" if "/" in path else "."
            sums[key] = sums.get(key, 0.0) + size
        for directory, _ in tally[:15]:
            kept.append(f"  {_fmt_units(sums[directory]):>9}  {directory}")
        if len(tally) > 15:
            kept.append(f"  ... and {_num(len(tally) - 15)} more directories")
        parsed.sort(key=lambda pair: -pair[0])
        kept.append("largest entries:")
        kept.extend(line for _, line, _ in parsed[:12])
        return "\n".join(_budget(kept, MAX_SUMMARY_BYTES, "entries dropped to fit"))

    parsed.sort(key=lambda pair: -pair[0])
    kept = [f"size list: {_num(len(parsed))} entries, largest 60 first:"]
    kept.extend(line for _, line, _ in parsed[:60])
    if len(parsed) > 60:
        kept.append(f"  ... and {_num(len(parsed) - 60)} smaller entries")
    return "\n".join(_budget(kept, MAX_SUMMARY_BYTES, "entries dropped to fit"))


def _fmt_units(size: float) -> str:
    for unit, scale in (("G", 1e9), ("M", 1e6), ("K", 1e3)):
        if size >= scale:
            return f"{size / scale:.1f}{unit}"
    return f"{int(size)}B"


# --------------------------------------------------------------------------- #
# Tool-result envelopes
# --------------------------------------------------------------------------- #

# Fields that carry the payload of a JSON tool result.
_PAYLOAD_FIELDS = (
    "content", "matches_text", "results", "output", "stdout", "stderr",
    "text", "data", "body",
)

# Tools whose output IS the answer. Never touched, whatever the shape.
DENY_TOOLS = frozenset({
    "skill_view", "memory", "clarify", "todo_list", "vision_analyze",
    "image_generate", "text_to_speech", "task_intake", "manage_connections",
    "browser_vault", "tool_describe", "tool_search", "desktop_project",
})

# Extensions whose content is data, not source. Only these allow read_file
# payload compression.
DATA_EXTENSIONS = (
    ".json", ".jsonl", ".ndjson", ".log", ".csv", ".tsv", ".xml", ".diff",
    ".patch", ".svg", ".lock", ".txt", ".out", ".err",
)


def _ext_of(path: str | None) -> str:
    if not path:
        return ""
    lowered = path.lower()
    for ext in DATA_EXTENSIONS:
        if lowered.endswith(ext):
            return ext
    return ""


def shrink_text(text: str, *, path: str | None = None, command: str | None = None) -> Shrink | None:
    """Pick the cheapest correct reduction for bare text."""
    if not text or byte_len(text) < MIN_BYTES:
        return None

    stripped = text.lstrip()

    # JSON and JSON Lines first: unmistakable shape, biggest win.
    if stripped[:1] in ("{", "["):
        try:
            out = shrink_json(text)
            if out:
                return Shrink(out, "json")
        except (ValueError, TypeError, RecursionError):
            pass
        out = shrink_jsonl(text)
        if out:
            return Shrink(out, "jsonl")

    # Diffs announce themselves.
    if "diff --git" in text or ("\n+++ " in text and "\n@@" in text):
        out = shrink_diff(text)
        if out:
            return Shrink(out, "diff", "context lines trimmed")

    # Path-grouped search rows: unmistakable two-level shape.
    out = shrink_match_blocks(text)
    if out:
        return Shrink(out, "matches", "directory prefix elided, lossless")

    # Documents and code are payload: refuse before any lossy pass.
    if looks_like_prose(text) or looks_like_code(text):
        return None

    if _TEST_MARKER.search(text):
        out = shrink_tests(text)
        if out:
            return Shrink(out, "tests")

    if log_signal(text):
        out = shrink_log(text)
        if out:
            return Shrink(out, "log")

    out = shrink_name_version(text)
    if out:
        return Shrink(out, "names", "version column elided, every name kept")

    out = shrink_systemd(text)
    if out:
        return Shrink(out, "table")

    if path_signal(text) or _common_dir_prefix([ln for ln in _lines(text) if ln.strip()]):
        out = shrink_prefix(text)
        if out:
            return Shrink(out, "paths")

    out = shrink_size_list(text)
    if out:
        return Shrink(out, "sizes")

    # Last resort: the lossless normalisation alone (ANSI, progress frames,
    # repeated runs, trailing whitespace). No shape is invented.
    cleaned = normalise(text)
    if cleaned.strip() and byte_len(cleaned) < byte_len(text) * MAX_KEEP_RATIO:
        return Shrink(cleaned, "noise")
    return None


def _envelope_payload(data: dict) -> tuple[str | None, str | None]:
    """The largest payload field of a JSON tool result, and its name."""
    best = None
    for name in _PAYLOAD_FIELDS:
        value = data.get(name)
        if isinstance(value, str) and byte_len(value) >= MIN_BYTES:
            if best is None or byte_len(value) > byte_len(best[1]):
                best = (name, value)
    return best if best else (None, None)


def shrink_envelope(data: dict, *, tool: str | None, args: dict | None) -> Shrink | None:
    """Reduce the payload inside a JSON tool result, keeping every other field.

    Structural fields (path, total_lines, file_size, next_offset, hints) are
    copied untouched: they are how the model navigates, and how it re-reads.
    A wrapper can also be worth shrinking with no payload pass at all — the same
    rows are often present twice (rendered text + structured array).
    """
    if data.get("error") or data.get("success") is False:
        return None

    args = args or {}
    reduced = dict(data)

    # The duplicate first: it is free, exact, and independent of payload size.
    dropped = _drop_duplicate_arrays(reduced)

    payload_name, payload = _envelope_payload(reduced)
    body: str | None = payload
    if body and payload_name:
        if payload_name == "content":
            # read_file: only when the file itself is data, never source or docs.
            # The gutter ("12|") defeats shape detection; strip it for the
            # attempt and keep the reduction gutter-free (the model is told).
            body = _strip_gutter(body) if _ext_of(args.get("path")) in DATA_EXTENSIONS else None
    inner = shrink_text(body, path=str(args.get("path") or "")) if body else None

    if inner is None and not dropped:
        return None

    if inner is not None and body:
        reduced[payload_name] = inner.text
        note = (
            f"{inner.kind} pass applied to `{payload_name}` by saver-tokens; "
            "everything else in this object is untouched"
        )
        if payload_name == "content":
            note += "; line-number gutter removed by that pass"
        if dropped:
            note += f"; {dropped}"
        reduced["_saver"] = note
        kind = f"{tool or 'tool'}:{inner.kind}"
        extra = inner.stats(body)
    else:
        reduced["_saver"] = f"saver-tokens: {dropped}"
        kind = f"{tool or 'tool'}:duplicate"
        extra = {}

    return Shrink(json.dumps(reduced, ensure_ascii=False), kind, extra=extra)


_GUTTER = re.compile(r"^\s*\d+\|")


def _strip_gutter(text: str) -> str:
    lines = _lines(text)
    if not lines or sum(1 for ln in lines[:40] if _GUTTER.match(ln)) < min(5, len(lines)):
        return text
    return "\n".join(_GUTTER.sub("", ln) for ln in lines)


def _drop_duplicate_arrays(data: dict) -> str:
    """Drop `matches`/`files` when a rendered text block already carries them."""
    text_block = data.get("results")
    if not isinstance(text_block, str) or byte_len(text_block) < 500:
        return ""
    notes = []
    for key in ("matches", "files"):
        value = data.get(key)
        if isinstance(value, list) and value:
            count = len(value)
            data.pop(key, None)
            notes.append(f"`{key}` ({count} entries) omitted: same rows are in `results`")
    return "; ".join(notes)


# --------------------------------------------------------------------------- #
# Public entry point
# --------------------------------------------------------------------------- #


_ENVELOPE_MARKERS = frozenset({"success", "error", "total_count", "matches_format", "truncated"})


def is_envelope(data: dict) -> bool:
    """True when this JSON object is a tool result wrapper, not the payload.

    Matters for one reason: a wrapper must never be fed to the generic JSON
    summariser, which would answer "an object with 8 keys" and throw the file
    the model asked for into the bin. Wrappers get the payload-field pass or
    nothing at all.
    """
    return any(key in data for key in _PAYLOAD_FIELDS) or any(
        key in data for key in _ENVELOPE_MARKERS
    )


def compress(text: str, *, tool: str | None = None, args: dict | None = None,
             command: str | None = None) -> Shrink | None:
    """Return a reduction, or None to leave the surrounding result untouched."""
    try:
        if not isinstance(text, str) or byte_len(text) < MIN_BYTES:
            return None
        if tool in DENY_TOOLS:
            return None

        candidate = None
        fallthrough = True
        if text.lstrip()[:1] == "{":
            try:
                data = json.loads(text)
            except (ValueError, TypeError):
                data = None
            if isinstance(data, dict) and is_envelope(data):
                fallthrough = False
                candidate = shrink_envelope(data, tool=tool, args=args)

        if candidate is None and fallthrough:
            candidate = shrink_text(text, command=command)

        if candidate is None:
            return None
        if byte_len(candidate.text) > byte_len(text) * MAX_KEEP_RATIO:
            return None
        return candidate
    except Exception:
        # A compactor must never break a command's result.
        return None
