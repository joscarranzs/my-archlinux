#!/usr/bin/env python3
"""Keep the TUI patches that this machine wants across `hermes update`.

Two groups, each applied as a unit:

1. ``echo`` — `/improve <texto>` makes the Ink TUI paint the whole typed command
   as a system row *before* the plugin delivers the rewrite, so the transcript
   showed the original prompt and then the rewrite. That echo lives in the client
   (src/app/useSubmission.ts) and no plugin seam can reach it.
2. ``auto-improve`` — a draft worth rewriting is submitted as `/improve <draft>`,
   which delivers the rewrite as the next turn. With the echo gone, the
   transcript shows the rewrite once and never the raw draft, so the command does
   not have to be typed any more. The filter is deliberate: short replies,
   commands and big pastes never pay for a rewrite.

Target is the SOURCE, not ui-tui/dist/entry.js: the launcher rebuilds the bundle
whenever the sources are newer, which silently overwrote a dist-only patch.

`hermes update` replaces this tree, so the `hermes` wrapper re-applies this on
every launch: patched -> no-op, fresh tree -> patch it (the next launch rebuilds
the bundle and keeps it), unknown shape -> leave that group alone (fail open: a
stale echo is not worth a broken TUI).

A group is all-or-nothing on purpose. Applying half of ``auto-improve`` would
leave the client calling an undefined function, which is worse than no patch.

usage: tui-patch.py [--check] [--revert]
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

# --- group: echo ----------------------------------------------------------- #

ECHO_ORIGINAL = (
    "        const slash = prepareSlashSubmission(full, submissionTokens)\n"
    "\n"
    "        appendMessage({ kind: 'slash', role: 'system', text: slash.display })\n"
    "        composerActions.pushHistory(toHistory)\n"
    "\n"
    "        const parsed = parseSlashCommand(full)\n"
)
ECHO_PATCHED = (
    "        const slash = prepareSlashSubmission(full, submissionTokens)\n"
    "        const parsed = parseSlashCommand(full)\n"
    "\n"
    "        // `/improve` rewrites the draft into its own message, so echoing the\n"
    "        // command line would print the same words twice in the transcript.\n"
    "        if (parsed.name !== 'improve') {\n"
    "          appendMessage({ kind: 'slash', role: 'system', text: slash.display })\n"
    "        }\n"
    "\n"
    "        composerActions.pushHistory(toHistory)\n"
)
ECHO_MARKER = "if (parsed.name !== 'improve') {"

# --- group: auto-improve --------------------------------------------------- #

HELPER_ORIGINAL = (
    "export const shouldInterpolateSubmission = (display: string) => hasInterpolation(display)\n"
)
HELPER_PATCHED = HELPER_ORIGINAL + (
    "\n"
    '/** Replies that carry no text to polish: "sí", "no, dale", "ok gracias". */\n'
    "const ACKS = new Set([\n"
    "  'si', 'sí', 'no', 'nop', 'sip', 'ok', 'okay', 'okey', 'vale', 'dale', 'listo',\n"
    "  'gracias', 'perfecto', 'claro', 'bien', 'ya', 'genial', 'correcto', 'exacto',\n"
    "  'entendido', 'bueno', 'de', 'acuerdo', 'mejor', 'pues', 'eso', 'es'\n"
    "])\n"
    "\n"
    "export const isAcknowledgement = (body: string) => {\n"
    "  const words = body.toLowerCase().replace(/[^\\p{L}\\s]/gu, ' ').split(/\\s+/).filter(Boolean)\n"
    "\n"
    "  return words.length > 0 && words.length <= 3 && words.every(word => ACKS.has(word))\n"
    "}\n"
    "\n"
    "/**\n"
    " * Which drafts are worth the extra call. The floor is four words: three words are\n"
    ' * an acknowledgement or a fragment ("arregla eso ya"), and the plugin gets to\n'
    " * decide how much to touch — spelling only up to ten words, full polish beyond.\n"
    " * Commands, pastes and the plugin's own output never pay.\n"
    " */\n"
    "export const shouldAutoImprove = (text: string) => {\n"
    "  const body = text.trim()\n"
    "\n"
    "  if (!body || body.length > 1200) {\n"
    "    return false\n"
    "  }\n"
    "\n"
    "  if (body.startsWith('/') || body.startsWith('!')) {\n"
    "    return false\n"
    "  }\n"
    "\n"
    "  if (isAcknowledgement(body)) {\n"
    "    return false\n"
    "  }\n"
    "\n"
    "  if (body.startsWith('[') && /^\\[(contexto|objetivo|tarea)\\]/i.test(body)) {\n"
    "    return false\n"
    "  }\n"
    "\n"
    "  const words = body.split(/\\s+/).filter(Boolean)\n"
    "\n"
    "  // A single token only earns a call when it is a word: \"Informacion\" wants its\n"
    "  // accent, while \"2026\", \"t_84a74bf1\" and \"https://x.dev\" want to be left alone\n"
    "  // (the model has nothing to fix and could reformat an identifier).\n"
    "  if (words.length === 1) {\n"
    "    const word = words[0]\n"
    "      .replace(/^[¿¡\"'([]+/u, '')\n"
    "      .replace(/[.,;:!?¡¿\"'()\\]]+$/u, '')\n"
    "\n"
    "    return /^\\p{L}{4,}$/u.test(word)\n"
    "  }\n"
    "\n"
    "  return words.length >= 4\n"
    "}\n"
)
HELPER_MARKER = "export const shouldAutoImprove"

SUBMIT_ORIGINAL = (
    "      const full = input\n"
    "\n"
    "      if (!full.trim()) {\n"
    "        return\n"
    "      }\n"
)
SUBMIT_PATCHED = (
    "      let full = input\n"
    "\n"
    "      if (!full.trim()) {\n"
    "        return\n"
    "      }\n"
    "\n"
    "      // A vague prompt is submitted as /improve, which rewrites it and delivers\n"
    "      // the rewrite as the next turn. The command echo is suppressed, so the\n"
    "      // transcript shows the rewrite once and never the raw draft.\n"
    "      //\n"
    "      // Opt-in by environment: the vendored test suite drives this exact function\n"
    "      // and asserts the text it sends, so the wrap stays out of its way unless the\n"
    "      // `hermes` wrapper asks for it (HERMES_AUTO_IMPROVE=1).\n"
    "      if (process.env.HERMES_AUTO_IMPROVE === '1' && shouldAutoImprove(full)) {\n"
    "        full = `/improve ${full}`\n"
    "      }\n"
)
SUBMIT_MARKER = "let full = input"

# --- group: markers -------------------------------------------------------- #

ROLES_ORIGINAL = (
    "export const ROLE: Record<Role, (t: Theme) => { body: string; glyph: string; prefix: string }> = {\n"
    "  assistant: t => ({ body: t.color.text, glyph: t.brand.tool, prefix: t.color.border }),\n"
    "  system: t => ({ body: '', glyph: '·', prefix: t.color.muted }),\n"
    "  tool: t => ({ body: t.color.muted, glyph: '⚡', prefix: t.color.muted }),\n"
    "  user: t => ({ body: t.color.label, glyph: t.brand.prompt, prefix: t.color.label })\n"
    "}\n"
)
ROLES_PATCHED = (
    "export const ROLE: Record<Role, (t: Theme) => { body: string; glyph: string; prefix: string }> = {\n"
    "  // Claude Code's transcript markers: ⏺ opens every assistant block and tool\n"
    "  // row, ✻ marks reasoning. The user row keeps the composer's own prompt\n"
    "  // symbol — it is the echo of what was typed, and the vendored contrast\n"
    "  // tests assert it. Glyphs are layout, so they are literals, not theme keys.\n"
    "  assistant: t => ({ body: t.color.text, glyph: '⏺', prefix: t.color.muted }),\n"
    "  system: t => ({ body: '', glyph: '✻', prefix: t.color.muted }),\n"
    "  tool: t => ({ body: t.color.muted, glyph: '⏺', prefix: t.color.muted }),\n"
    "  user: t => ({ body: t.color.label, glyph: t.brand.prompt, prefix: t.color.label })\n"
    "}\n"
)
ROLES_MARKER = "glyph: '⏺'"

GROUPS: list[tuple[str, str, list[tuple[str, str, str]]]] = [
    ("echo", "src/app/useSubmission.ts", [(ECHO_ORIGINAL, ECHO_PATCHED, ECHO_MARKER)]),
    (
        "auto-improve",
        "src/app/useSubmission.ts",
        [
            (HELPER_ORIGINAL, HELPER_PATCHED, HELPER_MARKER),
            (SUBMIT_ORIGINAL, SUBMIT_PATCHED, SUBMIT_MARKER),
        ],
    ),
    ("markers", "src/domain/roles.ts", [(ROLES_ORIGINAL, ROLES_PATCHED, ROLES_MARKER)]),
]


def source_path(relative: str) -> Path:
    home = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")
    return home / "hermes-agent" / "ui-tui" / relative


def _state(src: str, group: list[tuple[str, str, str]]) -> str:
    """``applied`` when every marker is in place, ``fresh`` when every anchor is."""
    if all(marker in src for _, _, marker in group):
        return "applied"
    if all(src.count(anchor) == 1 for anchor, _, _ in group):
        return "fresh"
    return "unknown"


def _apply(src: str, group: list[tuple[str, str, str]]) -> str:
    for anchor, replacement, _ in group:
        src = src.replace(anchor, replacement, 1)
    return src


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="report state, change nothing")
    ap.add_argument("--revert", action="store_true", help="restore the backup")
    args = ap.parse_args()

    if args.check:
        for name, relative, group in GROUPS:
            path = source_path(relative)
            if not path.is_file():
                continue
            print(f"{name}: {_state(path.read_text(encoding='utf-8'), group)}")
        return 0

    if args.revert:
        for name, relative, _ in GROUPS:
            path = source_path(relative)
            backup = path.with_name(f"{path.name}.pre-{name}-patch")
            if backup.is_file():
                shutil.copy2(backup, path)
                print(f"reverted {name} -> {path}")
        return 0

    for name, relative, group in GROUPS:
        path = source_path(relative)
        if not path.is_file():
            continue  # no TUI sources (CLI-only install): nothing to do

        src = path.read_text(encoding="utf-8")
        state = _state(src, group)
        if state == "applied":
            continue
        if state == "unknown":
            # A new source shape: leave this group alone rather than guess.
            print(f"skip {name}: anchors do not match the current source", file=sys.stderr)
            continue

        backup = path.with_name(f"{path.name}.pre-{name}-patch")
        if not backup.is_file():
            shutil.copy2(path, backup)
        path.write_text(_apply(src, group), encoding="utf-8")
        print(f"patched {name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
