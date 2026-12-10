#!/usr/bin/env python3
"""Validate a Hermes skill directory against the house authoring standard.

Usage: python3 check_skill.py <skill_dir | path/to/SKILL.md>

Errors fail the check (exit 1). Warnings are advisory (exit stays 0).
Checks: frontmatter parses, name rules, the 60-char description budget,
section skeleton, support files referenced from the body (and vice versa),
body size, and a coarse secret scan. Stdlib only.
"""

import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
DESC_LIMIT = 60
MAX_BODY_CHARS = 100_000
BANNED_WORDS = ("powerful", "comprehensive", "seamless", "advanced", "robust", "cutting-edge")
SUPPORT_DIRS = ("references", "scripts", "templates", "assets")
SUPPORT_REF_RE = re.compile(r"(?<![\w/.-])((?:references|scripts|templates|assets)/[\w./-]+\.[A-Za-z0-9]+)")
SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}"
    r"|(?i:(?:password|passwd|api[_-]?key|secret|token)\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{12,}))"
)
REQUIRED_SECTIONS = ("## When to Use", "## Procedure", "## Verification")


def split_frontmatter(text: str):
    if not text.startswith("---"):
        return None, text
    lines = text.splitlines()
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            return lines[1:idx], "\n".join(lines[idx + 1:])
    return None, text


def parse_frontmatter(lines):
    data = {}
    for line in lines:
        if not line.strip() or line.startswith((" ", "\t", "#")):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        data[key.strip()] = value.strip().strip("'\"")
    return data


def main(argv):
    if len(argv) != 2:
        print("usage: check_skill.py <skill_dir | SKILL.md>", file=sys.stderr)
        return 2
    target = Path(argv[1]).expanduser()
    skill_dir = target if target.is_dir() else target.parent
    skill_md = skill_dir / "SKILL.md"
    errors, warnings = [], []

    if not skill_md.is_file():
        print(f"ERROR {skill_dir}: SKILL.md not found")
        return 1

    text = skill_md.read_text(encoding="utf-8-sig", errors="replace")
    fm_lines, body = split_frontmatter(text)
    if fm_lines is None:
        errors.append("SKILL.md must start with a closed YAML frontmatter (--- ... ---).")
        fm = {}
    else:
        fm = parse_frontmatter(fm_lines)

    name = fm.get("name", "")
    desc = fm.get("description", "")

    if not name:
        errors.append("frontmatter is missing 'name'.")
    elif not NAME_RE.match(name):
        errors.append(f"name '{name}' is invalid: lowercase letters, digits, '.', '_', '-', max 64, starts alphanumeric.")
    elif name != skill_dir.name:
        warnings.append(f"name '{name}' differs from directory '{skill_dir.name}'.")

    if not desc:
        errors.append("frontmatter is missing 'description'.")
    else:
        if len(desc) > DESC_LIMIT:
            errors.append(f"description is {len(desc)} chars; the skill index clips at {DESC_LIMIT}. Cut {len(desc) - DESC_LIMIT}.")
        if not desc.endswith("."):
            warnings.append("description should end with a period.")
        low = desc.lower()
        for word in BANNED_WORDS:
            if word in low:
                warnings.append(f"description contains marketing word '{word}'.")
        if name and name.replace("-", " ") in low:
            warnings.append("description repeats the skill name.")

    if not body.strip():
        errors.append("SKILL.md has no body after the frontmatter.")
    slug = name.replace("_", "-")
    if name and slug != name and f"/{name}" in body:
        warnings.append(f"slash commands are slugified: write /{slug}, not /{name}.")
    if len(body) > MAX_BODY_CHARS:
        errors.append(f"body is {len(body):,} chars (limit {MAX_BODY_CHARS:,}); move detail into references/.")
    if body.strip() and not re.search(r"(?m)^# \S", body):
        warnings.append("body has no '# Title' heading.")
    for section in REQUIRED_SECTIONS:
        if section not in body:
            warnings.append(f"missing section '{section}'.")

    referenced, present = set(), set()
    for root in SUPPORT_DIRS:
        base = skill_dir / root
        if base.is_dir():
            present.update(str(p.relative_to(skill_dir)) for p in base.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    for match in SUPPORT_REF_RE.finditer(body):
        referenced.add(match.group(1))
    for ref in sorted(referenced):
        if ref not in present:
            errors.append(f"body references '{ref}' but the file does not exist.")
    for extra in sorted(present - referenced):
        warnings.append(f"support file '{extra}' is never referenced from SKILL.md.")

    for path in [skill_md] + [skill_dir / p for p in sorted(present)]:
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for lineno, line in enumerate(content.splitlines(), 1):
            hit = SECRET_RE.search(line)
            if hit:
                errors.append(f"possible secret in {path.relative_to(skill_dir)}:{lineno} ({hit.group(1)[:4]}...redacted)")

    for message in errors:
        print(f"ERROR {message}")
    for message in warnings:
        print(f"WARN  {message}")
    if errors:
        print(f"FAIL  {skill_dir} ({len(errors)} errors, {len(warnings)} warnings)")
        return 1
    print(f"OK    {skill_dir} ({len(warnings)} warnings)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
