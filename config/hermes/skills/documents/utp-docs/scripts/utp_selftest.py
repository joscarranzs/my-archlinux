#!/usr/bin/env python3
"""Build and validate every example, so a change to the builders is not cargo cult.

Usage:
    python3 utp_selftest.py [-v]

Exit code 0 = everything built and validated; 1 = at least one example failed.
The check is the same one the skill asks of a real deliverable: build, then read the
artefact back with utp_verify.py (0 errors). Rendering is attempted with deckcraft-cli
when it is installed, because a file that validates can still look wrong.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parent / "examples"

CASES = [
    ("deck-layouts.json", "deck"),
    ("deck-sustentacion.md", "deck"),
    ("cover-full-metadata.json", "deck"),
    ("informe.md", "docx"),
]


def run(cmd: list[str], verbose: bool) -> tuple[int, str]:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    out = (proc.stdout or "") + (proc.stderr or "")
    if verbose or proc.returncode:
        print(out.rstrip())
    return proc.returncode, out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-v", "--verbose", action="store_true")
    ap.add_argument("--keep", action="store_true", help="keep the temp output")
    args = ap.parse_args()

    work = Path(tempfile.mkdtemp(prefix="utp-selftest-"))
    deckcraft = shutil.which("deckcraft-cli")
    failures: list[str] = []
    try:
        for name, kind in CASES:
            src = EXAMPLES / name
            if not src.exists():
                failures.append(f"{name}: example missing")
                print(f"FAIL {name}: example missing")
                continue
            out = work / (src.stem + (".docx" if kind == "docx" else ".pptx"))
            builder = HERE / ("utp_doc.py" if kind == "docx" else "utp_deck.py")
            print(f"== {name}")
            code, _ = run([sys.executable, str(builder), str(src), "-o", str(out)], args.verbose)
            if code != 0 or not out.exists():
                failures.append(f"{name}: build failed")
                print("  FAIL build")
                continue
            verify = [sys.executable, str(HERE / "utp_verify.py"), str(out)]
            if kind == "docx":
                verify += ["--faculty", "fisc"]
            code, text = run(verify, args.verbose)
            errors = [line for line in text.splitlines() if line.strip().startswith("FAIL")]
            if errors:
                failures.append(f"{name}: {len(errors)} verification error(s)")
                for line in errors:
                    print("  " + line.strip())
            elif code == 1:
                failures.append(f"{name}: verifier crashed")
            if kind == "deck" and deckcraft:
                png = work / (src.stem + ".png")
                code, _ = run([deckcraft, "render", str(out), "--slide", "0", "--scale", "1",
                               str(png)], args.verbose)
                if code != 0:
                    failures.append(f"{name}: render failed")

        print()
        if failures:
            print(f"selftest: {len(failures)} failure(s)")
            for f in failures:
                print(f"  - {f}")
            return 1
        print(f"selftest: {len(CASES)} examples built and verified"
              + (", rendered with deckcraft-cli" if deckcraft else ""))
        return 0
    finally:
        if args.keep:
            print(f"output kept in {work}")
        else:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
