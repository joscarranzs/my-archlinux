#!/usr/bin/env python3
"""Propose source-to-sink candidates. Triage, not proof.

Usage: python3 sink_scan.py <repo> [--min-confidence low|medium|high] [--json] [--max N]

For each dangerous sink call it reports file:line, the sink class, and a confidence:
  high   - a source token (request/argv/params/input) is on the same line
  medium - a variable assigned from a source earlier in the same file
  low    - sink with a non-literal argument and no visible source
Every finding needs a human trace before it becomes a finding. Stdlib only.
Exit codes: 0 ok, 2 unreadable path.
"""

import argparse
import json
import re
import sys
from pathlib import Path

EXCLUDE = {".git", "node_modules", "dist", "build", "__pycache__", ".venv", "vendor", "target", "tests", "test"}
EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rb", ".php", ".java", ".rs", ".cs"}

SINKS = {
    "sql": re.compile(r"(execute\s*\(|\.raw\s*\(|whereRaw|queryRawUnsafe|createQuery\s*\(|cursor\.execute)"),
    "shell": re.compile(r"(subprocess\.(?:run|Popen|call|check_output)|os\.system|os\.popen|child_process\.exec|exec\.Command)"),
    "http_out": re.compile(r"(requests\.(?:get|post|put|delete)|httpx\.\w+\(|urllib\.request|axios\.\w+\(|fetch\s*\(|http\.Get\()"),
    "file": re.compile(r"(open\s*\(|readFile|readFileSync|send_file|sendFile|os\.path\.join|path\.join|File\.read)"),
    "template": re.compile(r"(render_template_string|Template\s*\(|render_to_string|Handlebars\.compile|new Function)"),
    "html": re.compile(r"(innerHTML\s*=|outerHTML\s*=|dangerouslySetInnerHTML|v-html|document\.write)"),
    "deserialize": re.compile(r"(pickle\.loads|yaml\.load\s*\(|marshal\.loads|ObjectInputStream|unserialize\s*\(|JSON\.parse)"),
    "eval": re.compile(r"(\beval\s*\(|exec\s*\(|Function\s*\()"),
}
SOURCE = re.compile(r"(request\.|req\.|\bargv\b|params\[|query\[|form\[|args\.|getParameter|input\(|os\.environ|process\.env|body\.|\bpayload\b)")
ASSIGN = re.compile(r"^\s*([A-Za-z_][\w\.]*)\s*=\s*(.+)$")
RANK = {"low": 0, "medium": 1, "high": 2}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--min-confidence", choices=list(RANK), default="low")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max", type=int, default=60)
    args = ap.parse_args()

    root = Path(args.repo).expanduser()
    if not root.exists():
        print(f"FAIL  {root}: no such path", file=sys.stderr)
        return 2
    if root.is_file():
        root = root.parent

    findings = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix not in EXT or any(p in EXCLUDE for p in path.parts):
            continue
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        tainted_vars = set()
        for lineno, line in enumerate(lines, 1):
            if len(line) > 500 or line.lstrip().startswith(("#", "//")):
                continue
            assign = ASSIGN.match(line)
            if assign and SOURCE.search(assign.group(2)):
                tainted_vars.add(assign.group(1))
            for sink_class, pattern in SINKS.items():
                match = pattern.search(line)
                if not match:
                    continue
                snippet = line.strip()[:140]
                if SOURCE.search(line):
                    conf = "high"
                elif any(var and re.search(rf"\b{re.escape(var)}\b", line) for var in tainted_vars):
                    conf = "medium"
                elif not re.search(r"\(\s*(['\"])", line):
                    conf = "low"
                else:
                    continue
                findings.append({
                    "sink": sink_class, "confidence": conf,
                    "file": str(path.relative_to(root)), "line": lineno, "code": snippet,
                })
                break

    findings = [f for f in findings if RANK[f["confidence"]] >= RANK[args.min_confidence]]
    findings.sort(key=lambda f: (-RANK[f["confidence"]], f["file"], f["line"]))

    if args.json:
        print(json.dumps({"root": str(root), "count": len(findings), "findings": findings}, indent=2))
        return 0

    print(f"repo    {root}")
    print(f"candidates {len(findings)} (confidence >= {args.min_confidence})")
    for item in findings[: args.max]:
        print(f"  {item['confidence']:<6} {item['sink']:<11} {item['file']}:{item['line']:<5} {item['code'][:80]}")
    if len(findings) > args.max:
        print(f"  ... {len(findings) - args.max} more (--max / --json)")
    print("\nEvery line above needs a manual trace: source -> assignments -> sink.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
