# Review process

The review has three phases and most bad reviews skip two of them.

## Before: make the change reviewable

- **Size**: target 200–400 lines. Beyond 400, defect detection collapses (SmartBear/Cisco).
  Split by concern, not by file count.
- **Self-contained**: one change, one purpose. A refactor and a behaviour change in the same
  diff makes both unreviewable and `git blame` useless.
- **Description**: what changes, why, how it was verified, and what the reviewer should worry
  about. A description that says "fixes stuff" costs the reviewer ten minutes of archaeology.
- **Green before review**: build, tests, formatter, linter. Reviewing a red branch wastes the
  reviewer's time on things a machine already knows.

## During: the pass

1. **Intent** — does it do what the title says, and only that?
2. **Shape** — where does the change live; does it respect the boundaries; is the design the
   smallest one that solves the problem?
3. **Correctness** — read the logic for the failure paths: empty, missing, duplicate, concurrent,
   partial failure, retry, timeout. These are where the bugs live.
4. **Tests** — do they assert behaviour, and would they fail if the code were wrong?
5. **Debris** — dead code, debug output, commented blocks, TODOs without conditions, unused
   exports.
6. **Style and naming** — last, and mostly the formatter's job.

Timebox: if a review passes 60–90 minutes or 400 lines, stop and ask for a split. Continuing
produces approval, not review.

## Commenting

| Severity | Prefix | Means |
| --- | --- | --- |
| Blocking | *(none)* | Must be fixed before merge: defect, security, data loss, broken contract |
| Question | `Question:` | Intent unclear or possibly valid; answer needed, not necessarily a change |
| Optional | `Nit:` | Polish; author may ignore without discussion |
| Knowledge | `FYI:` | Teaching, no action required |

Anatomy of a useful blocking comment:

```
This drops the webhook when the queue is full (src/dispatch.ts:88).
The provider retries for 24h, but we return 200, so they stop. Silent data loss.
Return 503 so the provider retries, or write to the dead-letter table first.
```

Three parts: what happens, why it matters, what to do. No adjectives required.

## After: closing the loop

- **Approve and move on.** Requiring the last 5% teaches the author to avoid review.
- **Never "fix it yourself" silently** on someone else's change; either comment or pair.
- **Track the recurring comment.** If you have written the same remark three times, it is a
  missing lint rule or a missing line in the style guide — automate it.
- **Verify, don't trust**: for anything touching auth, money or a migration, check that the
  tests actually run and fail the right way. A test that passes with the bug present is worse
  than no test.

## Reviewing when you are the only reviewer

Self-review is legitimate and cheap:

- Diff against the base branch and read it as if a stranger wrote it.
- Ask the four questions: does it match the description; is anything unrelated in it; what
  could break that is not covered; would I approve this for someone else.
- Anything you would comment on in another's diff is a fix in yours before you merge.

## When to escalate

Reject or escalate instead of approving when: the design contradicts a recorded decision (ADR);
the change degrades a quality the architecture promises; the author cannot explain how it is
verified; or the change cannot be understood after a genuine attempt.

## Checklist

- [ ] Change is one purpose, reviewable in size, green, with a real description.
- [ ] Read in order of risk; failure paths inspected.
- [ ] Tests checked for whether they would fail on a wrong implementation.
- [ ] Comments name what/why/what-to-do, with explicit severity.
- [ ] Approval given when health improves, not when perfection is reached.
- [ ] Recurring comments converted into an automated rule.
