#!/usr/bin/env python3
"""Read-only preflight for a git repo or worktree.

Usage: python3 git-preflight.py [repo] [--require-clean] [--limit N]

Prints root, branch, upstream divergence, dirty files, worktrees and recent
commits, and fails when the staged diff looks like it carries a secret.
Exit codes: 0 clean audit, 1 staged secret or dirty tree with --require-clean,
2 not a git repository or git missing. Stdlib only; never writes.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|(?i:(?:password|passwd|api[_-]?key|secret|token)\s*[:=]\s*[\"']?[A-Za-z0-9_\-/.]{16,}))"
)
ENV_RE = re.compile(r"(^|/)\.env(\.|$)|(^|/)[^/]*\.(pem|key|p12)$|(^|/)auth\.json$")


def git(repo: Path, *args: str):
    return subprocess.run(
        ["git", "--no-pager", "-C", str(repo), *args],
        capture_output=True, text=True, check=False,
    )


def out(repo: Path, *args: str) -> str:
    return git(repo, *args).stdout.strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--require-clean", action="store_true")
    ap.add_argument("--limit", type=int, default=5)
    args = ap.parse_args()

    repo = Path(args.repo).expanduser().resolve()
    probe = git(repo, "rev-parse", "--is-inside-work-tree")
    if probe.returncode != 0:
        print(f"FAIL  {repo}: not a git work tree", file=sys.stderr)
        return 2

    root = Path(out(repo, "rev-parse", "--show-toplevel") or repo)
    branch = out(repo, "rev-parse", "--abbrev-ref", "HEAD") or "(unknown)"
    print(f"repo    {root}")
    print(f"branch  {branch}")

    up = git(repo, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if up.returncode == 0 and up.stdout.strip():
        counts = out(repo, "rev-list", "--left-right", "--count", "@{u}...HEAD").split()
        behind, ahead = (counts + ["?", "?"])[:2]
        print(f"upstream {up.stdout.strip()}  (behind {behind}, ahead {ahead})")
    else:
        print("upstream (none)")

    staged = [p for p in out(repo, "diff", "--cached", "--name-only", "--diff-filter=ACMR").splitlines() if p]
    unstaged = [p for p in out(repo, "diff", "--name-only").splitlines() if p]
    untracked = [p for p in out(repo, "ls-files", "--others", "--exclude-standard").splitlines() if p]
    stash = out(repo, "stash", "list").splitlines()
    print(f"dirty   staged={len(staged)} unstaged={len(unstaged)} untracked={len(untracked)} stash={len(stash)}")
    for label, items in (("staged", staged), ("unstaged", unstaged), ("untracked", untracked)):
        for item in items[:10]:
            print(f"  {label:<9} {item}")
        if len(items) > 10:
            print(f"  {label:<9} ... {len(items) - 10} more")

    trees = []
    for line in out(repo, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            trees.append([line.split(" ", 1)[1], ""])
        elif line.startswith("branch ") and trees:
            trees[-1][1] = line.split("refs/heads/", 1)[-1]
    if len(trees) > 1:
        print("worktrees")
        for path, ref in trees:
            print(f"  {ref or '(detached)':<24} {path}")

    print("recent")
    for line in out(repo, "log", "--oneline", f"-{args.limit}").splitlines():
        print(f"  {line}")

    findings = []
    for path in staged:
        if ENV_RE.search(path):
            findings.append(f"staged sensitive filename: {path}")
    diff = git(repo, "diff", "--cached", "-U0", "--diff-filter=ACMR")
    pending_file = "?"
    for line in diff.stdout.splitlines():
        if line.startswith("+++ b/"):
            pending_file = line[6:]
        elif line.startswith("+") and not line.startswith("+++"):
            hit = SECRET_RE.search(line)
            if hit:
                findings.append(f"possible secret in staged {pending_file}: {hit.group(1)[:6]}...redacted")

    dirty = bool(staged or unstaged or untracked)
    for finding in findings:
        print(f"ERROR {finding}")
    if findings:
        print("FAIL  staged diff looks like it carries a secret")
        return 1
    if args.require_clean and dirty:
        print("FAIL  working tree is dirty (--require-clean)")
        return 1
    print("OK    no staged secrets" + (", tree dirty" if dirty else ", tree clean"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
