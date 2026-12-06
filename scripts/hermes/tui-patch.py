#!/usr/bin/env python3
"""Keep the TUI patch that silences /improve's command echo across updates.

Why: `/improve <texto>` makes the Ink TUI paint the whole typed command as a
local system row *before* the plugin delivers the rewrite, so the transcript
shows the original prompt and then the rewrite. That echo lives in the client
(src/app/useSubmission.ts) and no plugin seam can reach it. This script only
drops the row for the `improve` command; every other slash keeps its echo.

Target is the SOURCE, not ui-tui/dist/entry.js: the launcher rebuilds the
bundle whenever the sources are newer, which silently overwrote a dist-only
patch. Patching the source means the next build carries it into the bundle.

`hermes update` replaces this tree, so the `hermes` wrapper re-applies it on
every launch: patched -> no-op, fresh tree -> patch it (the next launch
rebuilds the bundle and keeps it), unknown shape -> leave it alone (fail open:
a stale echo is not worth a broken TUI).

One anchor, one replacement: a second anchored edit would let the tree end up
half-patched when upstream drifts. The anchor spans the echo row and the
`parseSlashCommand` call after it, because the guard reuses that parse instead
of running it twice.

usage: tui-patch.py [--check] [--revert]
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

ORIGINAL = (
    "        const slash = prepareSlashSubmission(full, submissionTokens)\n"
    "\n"
    "        appendMessage({ kind: 'slash', role: 'system', text: slash.display })\n"
    "        composerActions.pushHistory(toHistory)\n"
    "\n"
    "        const parsed = parseSlashCommand(full)\n"
)
PATCHED = (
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
MARKER = "if (parsed.name !== 'improve') {"


def source_path() -> Path:
    home = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")
    return home / "hermes-agent" / "ui-tui" / "src" / "app" / "useSubmission.ts"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="report state, change nothing")
    ap.add_argument("--revert", action="store_true", help="restore the backup")
    args = ap.parse_args()

    path = source_path()
    if not path.is_file():
        return 0  # no TUI sources (CLI-only install): nothing to do

    src = path.read_text(encoding="utf-8")
    backup = path.with_name("useSubmission.ts.pre-echo-patch")

    if args.check:
        print(f"{path}: {'patched' if MARKER in src else 'unpatched'}")
        return 0

    if args.revert:
        if not backup.is_file():
            print(f"no backup at {backup}", file=sys.stderr)
            return 1
        shutil.copy2(backup, path)
        print(f"reverted {path}")
        return 0

    if MARKER in src:
        return 0
    if src.count(ORIGINAL) != 1:
        # A new source shape: leave it alone rather than guess.
        print(
            f"skip: expected 1 echo site in {path}, found {src.count(ORIGINAL)}",
            file=sys.stderr,
        )
        return 0

    if not backup.is_file():
        shutil.copy2(path, backup)
    path.write_text(src.replace(ORIGINAL, PATCHED), encoding="utf-8")
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
