---
name: code-review
description: "Use when reviewing a diff before it lands."
version: 1.0.0
author: joscarranzs
license: MIT
metadata:
  hermes:
    tags: [code-review, quality, standards, security, knowledge-sharing, pull-request]
    category: software-development
    related_skills: [clean-code, software-testing, project-engineering]
---

# Code review

Review exists to catch defects early, keep the codebase's health moving in the right
direction, and spread knowledge before a change becomes permanent. It is the cheapest defect
detection available — an order of magnitude cheaper than finding the same bug in production —
and the only one that also teaches.

The failure modes are symmetrical: a reviewer who demands perfection blocks delivery and
teaches people to avoid review; a reviewer who rubber-stamps is a signature, not a control.

## When to Use

- Before merging anything into a shared branch.
- Before pushing your own work, if nobody else will read it (self-review is a real review).
- When reviewing code an agent produced — especially then, because it is fluent, confident and
  occasionally wrong.
- When a change touches auth, data, money or an interface others depend on: that review is
  mandatory even if the diff is small.

## The standard

Google's engineering practices state it exactly: **approve once the change definitely improves
the overall code health of the system, even if it is not perfect.** There is no perfect code,
only better code. Remarks that are optional get prefixed `Nit:` and never gate the merge.

Technical facts beat opinions. On pure style, the formatter and the style guide are the
authority; on design, argue from principles, not taste.

## What to look at, in order

1. **Design** — does this belong here, does it integrate, is now the right time?
2. **Functionality** — does it do what was intended, and is that good for its users?
3. **Complexity** — could it be simpler; is it over-engineered for a future nobody ordered?
4. **Tests** — correct, well-designed, and present in the same change as the code.
5. **Security and data** — trust boundaries, authorisation, secrets, irreversible operations.
6. **Naming, comments, style, documentation** — last, and mostly automatable.

Code-level craft rules (naming, function shape, duplication) live in `clean-code`; use them as
the reference when you point at a problem, so the comment is a rule and not a preference.

## Size and time, the numbers

The SmartBear/Cisco study found defect detection peaks at roughly **200–400 lines of code per
review**, in under **60–90 minutes**, and falls off sharply beyond 400. Consequences:

- A 2,000-line diff is not reviewed, it is approved. Split it.
- Review in more than one sitting for a large change, or split the change.
- Reviewing a generated diff (dependency bump, reformat) means reading the generator's output
  pattern, not every line — say so explicitly instead of pretending.

## How to write the comment

- **Quote the line**, state the defect, the consequence, and the concrete change.
- One issue per comment. Grouping three problems in one paragraph guarantees two are ignored.
- Say what to do, not how bad it is: "this returns null on a missing row and the caller indexes
  it; return an error or make the type optional".
- Mark severity: blocking, question, nit. Ambiguity about severity is what makes reviews slow.
- Comment the code, never the author. No "you always", no praise padding.
- If you cannot understand the change, say that and stop: a reviewer who cannot follow it is
  evidence the next reader will not either.

## Reviewing your own change

- Read the diff **after** a break, in the order of risk, not alphabetically.
- Ask the four questions: does it do what the description says; is there anything unrelated in
  it; does it break anything not covered by tests; would I approve this if a stranger wrote it.
- Anything you would comment on in someone else's diff is a fix in yours.

## Route

| Question | Reference |
| --- | --- |
| The full process, before, during and after | `references/process.md` |
| The checklist, by axis | `references/checklist.md` |
| Reviewing security, architecture, tests, agent output | `references/kinds.md` |
| The output format to hand back | `templates/review-output.md` |
| Where these claims come from | `references/sources.md` |

## Rules

- **Small changes, reviewed fast.** A review that waits three days costs more than the defect it
  would have caught.
- **Tests travel with the code**, in the same change, except in an emergency (and then they
  follow immediately).
- **Don't accept changes that degrade health.** Most systems rot through small accepted
  degradations, not big ones.
- **Blocking means blocking**: if it must be fixed before merge, say why in terms of harm, not
  preference.
- **The reviewer is not the author's editor.** Rewriting the change yourself is a last resort,
  and it discards the context that produced it.

## Anti-patterns

| Symptom | What it causes |
| --- | --- |
| Approving without reading (LGTM in 30 seconds) | False assurance; review becomes ritual |
| Endless nit cycles | Author stops sending changes for review |
| Reviewing 2,000 lines at once | Nothing found past line 400 |
| Comments about style only | The design problem ships |
| "Rewrite it like this" without a reason | Knowledge transfer inverted |
| Reviewer gatekeeping on taste | Team routes around the process |

## Checklist

- [ ] The change was read, in order of risk, within the size where review works.
- [ ] Design, functionality, complexity and tests were considered before style.
- [ ] Security and data boundaries were checked where they exist.
- [ ] Every comment names a defect, a consequence and a fix; severity is explicit.
- [ ] Optional remarks are prefixed `Nit:` and do not block.
- [ ] Unrelated changes were sent back to their own commit.
