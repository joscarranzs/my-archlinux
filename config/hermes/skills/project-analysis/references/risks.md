# Risks

A risk is something that **might** happen and would hurt if it did. Something that already
happened is an issue; something on a calendar is a deadline. Mixing the three is how risk
registers become decoration.

## The process (ISO 31000 shape)

1. **Establish context** — scope, objectives, risk appetite: what level of risk is acceptable
   here.
2. **Identify** — what might happen, with cause and effect, not just a label.
3. **Analyse** — likelihood × impact, existing controls, residual level.
4. **Evaluate** — compare against appetite; decide what needs treatment.
5. **Treat** — one of the four T's, with an owner and a date.
6. **Communicate, monitor, record** — the part everyone skips, which is why the register goes
   stale.

## The register, minimum viable

| Field | Why it exists |
| --- | --- |
| Id and statement | `R3: provider rate-limits at 10 rps, bulk import fails` |
| Cause → event → impact | Forces a mechanism instead of a mood |
| Likelihood and impact (inherent) | Scored before controls, so the raw exposure is visible |
| Controls in place | What already reduces it |
| Residual score | The number you actually manage |
| Owner | A named person, not a department |
| Treatment (T) | Treat / tolerate / terminate / transfer, with the action |
| Review date | The cadence that keeps it honest |

Scores may be H/M/L or 1–5; finer scales fool everyone into false precision. What matters
is the ordering and the owner.

## The four T's

- **Treat** — reduce likelihood or impact with a concrete action (an allow-list, a retry with
  backoff, a limit).
- **Tolerate** — accept it, in writing, with the reason and the ceiling.
- **Terminate** — remove the activity that carries it. Underused.
- **Transfer** — insurance, contract, someone else's SLA. Note that transfer moves the
  financial impact, not the user impact.

## Risk categories that actually bite software projects

| Category | Typical shape |
| --- | --- |
| Scope | "While we're here" additions with no re-estimate |
| Technical | An integration or performance assumption nobody tested |
| Dependency | Third party changes API, pricing or licence |
| People | One person holds the knowledge; capacity already committed |
| Data | Quality, volume, migration irreversibility |
| Security and privacy | A trust boundary crossed without a control |
| Operational | Nobody can run it at 3am; no restore rehearsal |
| Schedule | Date fixed inside the cone of uncertainty |

## What good treatment looks like

- **Testable**: "add a spike on provider limits by Friday" beats "monitor closely".
- **Owned**: one name, one date. Shared ownership is no ownership.
- **Proportionate**: treatment cost should be less than the expected loss it prevents, or
  the decision to treat is itself a cost to justify.
- **Tracked in the same backlog** as the work, or it will never happen.

## Early-warning indicators

For each top risk, name the signal that says it is materialising: the error rate, the
slipping task, the vendor announcement, the review comment repeated three times. A risk
without a signal is discovered only when it has already happened.

## Checklist

- [ ] Every entry is a risk, not an issue or a task in disguise.
- [ ] Cause, event and impact are all written.
- [ ] Likelihood and impact scored both raw and after controls.
- [ ] Every risk has one named owner and a review date.
- [ ] Each top risk has a treatment action with a date, or a written tolerance.
- [ ] Each top risk has an early-warning signal.
- [ ] The register is reviewed on a cadence, and closed risks are closed.
