---
name: ux_flows_and_accessibility_qa
description: Use when auditing UX flows, forms and WCAG compliance.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: design
    tags: [Design, UX, Accessibility, WCAG, QA]
    related_skills: [design_foundations_and_tokens, layout_and_component_craft]
---

# UX flows and accessibility QA

Audits an interface before delivery: flow clarity, form validation, Nielsen heuristics and a WCAG 2.2 AA pass over contrast, keyboard, semantics, zoom and motion. It reports findings with criteria and fixes; token and component surgery belongs to the sibling skills.

## When to Use

- "audit this UI", "check WCAG", "review this form", "is this flow clear"
- Before shipping a screen, prototype or redesign.
- A user cannot finish a form or keyboard navigation fails.

Don't use for: defining palettes or scales (`design_foundations_and_tokens`); building component states (`layout_and_component_craft`).

## Prerequisites

Source files or a live URL. Optional: axe-core CLI, Lighthouse, Playwright, and a real screen reader (NVDA, VoiceOver, Orca). Python 3 stdlib for `scripts/form_audit.py`.

## How to Run

```
python3 scripts/form_audit.py path/to/page.html
```

Walk `references/wcag-2.2-aa-checklist.md` top to bottom, use `references/forms-and-flows.md` for form findings, and write the result with `templates/audit-report.md`.

## Quick Reference

| Area | File |
| --- | --- |
| WCAG 2.2 AA criteria and test methods | `references/wcag-2.2-aa-checklist.md` |
| Forms, validation, error handling, auth | `references/forms-and-flows.md` |
| Keyboard, screen reader, heuristics, audit steps | `references/heuristics-and-audit.md` |
| Static HTML form/name scan | `scripts/form_audit.py` |
| Report skeleton | `templates/audit-report.md` |

## Procedure

1. Scope the audit: screens, flows, breakpoints, themes, locales. Done when the report header lists each URL or file plus tool versions.
2. Run `scripts/form_audit.py` plus axe-core or Lighthouse on every scoped page and record raw output. Done when tool findings are triaged into real issues and false positives.
3. Keyboard pass: Tab through the whole flow, check focus visibility, order, traps, Esc and focus return after dialogs. Done when every control is reachable and operable with no pointer.
4. Semantic pass: landmarks, heading order, accessible names, labels, ARIA state changes, live regions for status. Done when every control reports name, role and state correctly.
5. Zoom and reflow pass: 200% text, 400% at 1280px (320 CSS px), text-spacing overrides, both themes. Done when nothing clips or scrolls horizontally except allowed media.
6. Contrast pass: text 4.5:1, large and non-text 3:1, focus ring 3:1, in light and dark. Use `design_foundations_and_tokens` audit script on tokens and spot-check text over images.
7. Form and flow pass: labels, autocomplete tokens, validation timing, error summary, error prevention, no redundant entry, paste allowed, accessible authentication. Checks per `references/forms-and-flows.md`.
8. Motion pass: `prefers-reduced-motion`, autoplay limits, flashing, parallax and animation from interactions. Done when the reduced branch removes transforms and autoplay.
9. Heuristic sweep: all ten Nielsen heuristics from `references/heuristics-and-audit.md`, noting evidence per finding.
10. Report and re-test: severity, SC reference, evidence, fix, owner; re-run the failing checks after fixes. Done when every blocker and major has a verified retest.

## Pitfalls

- Automated tools catch a minority of issues; a Lighthouse 100 is not conformance.
- WCAG 2.2 removed 4.1.1 Parsing; do not cite it.
- 2.5.8 Target Size allows a spacing exception; 2.4.13 is AAA and must not fail an AA audit.
- Contrast ratios are never rounded before comparison; 4.499:1 fails.
- Hover-only content fails 1.4.13 even when it works fine with a mouse.
- Static ARIA lies: `aria-expanded` and `aria-controls` must track state, not be hard-coded.
- Testing a headless accessibility tree is a smoke test, not screen-reader testing.
- Password managers and paste must be allowed in auth fields (3.3.8); blocking paste on OTP or password is a finding.

## Verification

`scripts/form_audit.py` exits 0 on shipped pages, and `templates/audit-report.md` lists every scoped criterion with its test method, result and evidence; all blockers have a retest note.
