#!/usr/bin/env python3
"""Static accessibility scan for HTML forms and names.

Usage:
    python3 form_audit.py page.html [more.html ...]

Checks (stdlib html.parser; attributes and nesting only, not rendering):

  html-lang          <html> has no lang attribute
  img-alt            <img> without an alt attribute (alt="" is fine)
  label-missing      form control without label[for], wrapping label, aria-label or aria-labelledby
  autocomplete       personal field (email, name, tel, password, address, postcode, bday)
                     without a matching autocomplete token, or with autocomplete="off"
  button-name        <button> with no text, aria-label, aria-labelledby or title
  link-name          <a> with no text, aria-label, aria-labelledby or title
  aria-hidden-focus  focusable control inside aria-hidden="true"
  positive-tabindex  tabindex greater than 0

Exit code 1 when findings exist, 0 when clean, 2 on usage/IO errors.
"""
from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

VOID = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}
CONTROLS = {"input", "select", "textarea"}
NON_TEXT_INPUTS = {"hidden", "submit", "button", "reset", "image"}
FOCUSABLE = {"a", "button", "input", "select", "textarea", "summary"}

AUTOCOMPLETE_RULES = [
    (re.compile(r"e-?mail", re.I), {"email"}, "email"),
    (
        re.compile(r"(?:^|[_-])(?:first|last|full|given|family)?name$|^(?:first|last|full|given|family)name$", re.I),
        {"name", "given-name", "family-name"},
        "name",
    ),
    (re.compile(r"phone|tel", re.I), {"tel", "tel-national"}, "tel"),
    (re.compile(r"pass(?:word)?|pwd", re.I), {"current-password", "new-password", "one-time-code"}, "password"),
    (re.compile(r"street|address", re.I), {"street-address", "address-line1", "address-line2"}, "address"),
    (re.compile(r"city|town", re.I), {"address-level2"}, "city"),
    (re.compile(r"zip|postal|postcode", re.I), {"postal-code"}, "postal-code"),
    (re.compile(r"birth|bday|dob", re.I), {"bday", "bday-day", "bday-month", "bday-year"}, "bday"),
]


def has_name(attrs: dict) -> bool:
    return any(attrs.get(key) for key in ("aria-label", "aria-labelledby", "title"))


class Auditor(HTMLParser):
    def __init__(self, path: Path):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.findings: list[str] = []
        self.stack: list[dict] = []
        self.labels_for: set[str] = set()
        self.controls: list[dict] = []

    def add(self, rule: str, message: str) -> None:
        line, _ = self.getpos()
        self.findings.append(f"{self.path}:{line}: {rule}: {message}")

    def handle_starttag(self, tag: str, attrs_list) -> None:
        attrs = {k.lower(): (v or "") for k, v in attrs_list}
        attrs["_line"] = str(self.getpos()[0])
        if tag == "html" and not attrs.get("lang"):
            self.add("html-lang", "<html> lacks lang")
        if tag == "img" and "alt" not in attrs:
            self.add("img-alt", f"<img src={attrs.get('src', '?')!r}> has no alt attribute")
        if tag == "label" and attrs.get("for"):
            self.labels_for.add(attrs["for"])
        if tag in CONTROLS:
            self.controls.append(
                {
                    "tag": tag,
                    "attrs": attrs,
                    "in_label": any(node["tag"] == "label" for node in self.stack),
                }
            )
        hidden = attrs.get("aria-hidden") == "true" or any(
            node["attrs"].get("aria-hidden") == "true" for node in self.stack
        )
        if hidden and tag in FOCUSABLE:
            self.add("aria-hidden-focus", f"focusable <{tag}> inside aria-hidden=true")
        tabindex = attrs.get("tabindex")
        if tabindex and re.fullmatch(r"[1-9]\d*", tabindex.strip()):
            self.add("positive-tabindex", f"<{tag} tabindex={tabindex!r}> breaks natural focus order")
        if tag not in VOID:
            self.stack.append(
                {"tag": tag, "attrs": attrs, "text": "", "line": self.getpos()[0], "named": has_name(attrs)}
            )

    def handle_data(self, data: str) -> None:
        for node in self.stack:
            node["text"] += data

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID:
            return
        for idx in range(len(self.stack) - 1, -1, -1):
            if self.stack[idx]["tag"] == tag:
                node = self.stack.pop(idx)
                if tag in ("button", "a") and not node["named"] and not node["text"].strip():
                    rule = "button-name" if tag == "button" else "link-name"
                    self.findings.append(
                        f"{self.path}:{node['line']}: {rule}: <{tag}> has no text and no accessible name"
                    )
                break

    def finish(self) -> None:
        for entry in self.controls:
            attrs = entry["attrs"]
            tag = entry["tag"]
            input_type = (attrs.get("type") or "text").lower()
            if tag == "input" and input_type in NON_TEXT_INPUTS:
                continue
            cid = attrs.get("id")
            named = bool(cid and cid in self.labels_for) or entry["in_label"] or has_name(attrs)
            label = attrs.get("name") or attrs.get("id") or input_type
            line = attrs.get("_line", "?")
            if not named:
                hint = " (placeholder is not a label)" if attrs.get("placeholder") else ""
                self.findings.append(
                    f"{self.path}:{line}: label-missing: <{tag} name={label!r}> has no associated label{hint}"
                )
            if tag == "input":
                autocomplete = attrs.get("autocomplete")
                haystacks = [
                    value for value in (attrs.get("name"), attrs.get("id"), attrs.get("type")) if value
                ]
                match = next(
                    (
                        rule
                        for haystack in haystacks
                        for rule in AUTOCOMPLETE_RULES
                        if rule[0].search(haystack)
                    ),
                    None,
                )
                if match is not None:
                    pattern, allowed, concept = match
                    tokens = {part.strip().lower() for part in autocomplete.split()} if autocomplete else set()
                    if not autocomplete or not (tokens & allowed):
                        bad = f"autocomplete={autocomplete!r}" if autocomplete else "missing autocomplete"
                        self.findings.append(
                            f"{self.path}:{line}: autocomplete: field {label!r} ({concept}) has {bad}; "
                            f"expected one of {sorted(allowed)}"
                        )


def audit(path: Path) -> list[str]:
    parser = Auditor(path)
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    parser.close()
    parser.finish()
    return parser.findings


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("Usage: python3 form_audit.py page.html [more.html ...]", file=sys.stderr)
        return 2
    total = 0
    files = 0
    for raw in argv[1:]:
        path = Path(raw)
        if not path.is_file():
            print(f"not a file: {raw}", file=sys.stderr)
            return 2
        files += 1
        findings = audit(path)
        total += len(findings)
        for line in findings:
            print(line)
    print(f"\n{files} file(s) scanned, {total} finding(s)")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
