# Review kinds

Same discipline, different lens. Pick the lens before reading, or the review turns into a slow
scroll.

## Self-review (pre-push)

- Diff against the base branch; read it as if a stranger wrote it.
- Four questions: matches the description; anything unrelated; what is uncovered by tests; would
  I approve this for someone else.
- Cheapest review that exists. Skip it and the next reviewer pays for it.

## Peer review (human)

- Size and time limits apply (200–400 LOC, 60–90 minutes).
- Write for the author's next ten minutes: what/why/what-to-do, one issue per comment.
- Approve when health improves. Perfection is not a merge criterion.

## Reviewing an agent's output

Different risk profile: fluent, complete-looking, and confident about things that do not exist.

- **Verify claims, don't read them.** If the summary says "tests pass", run them. If it says a
  function exists, open it.
- **Look for invented APIs**: calls to methods, flags or config keys that do not exist in the
  dependency at that version.
- **Look for scope creep**: files touched that the task never mentioned.
- **Look for silent deletions**: removed tests, removed guards, checks turned into comments.
- **Look for the plausible-but-wrong**: a validation that validates nothing, an error handler
  that swallows, a retry without idempotency.
- The diff is the evidence; the summary is a claim.

## Security-focused review

Triggered by: auth, sessions, permissions, payments, uploads, anything parsing untrusted input,
anything crossing a trust boundary.

- Authorisation per object, server-side, after authentication.
- Input validated on shape and allow-list, not escaped everywhere as a substitute.
- No secrets in the diff, in fixtures, or in error paths.
- Fail closed on authorisation; fail open only for public, non-sensitive data.
- New dependency: maintained, pinned, no critical advisory, licence acceptable.
- Logging: security events recorded with actor and object; no credentials, no tokens.

For the systematic version, use `security-tests`; this is the review-time subset.

## Architecture review

Triggered by: new module, new dependency, new boundary, new process, schema change.

- Does the boundary hold: one writer per fact, dependency direction respected?
- Is the smallest structure that satisfies the quality goals still the one chosen?
- Is the decision recorded as an ADR, with costs?
- Does it weaken a quality the system promises (latency, availability, security)?
- Blast radius: what breaks if this is wrong, and how is it detected?

## Test review

- Does each test state one behaviour and one reason to fail?
- Are assertions on behaviour, not private calls or log strings?
- Would it fail on a plausible wrong implementation? Read the assertion and imagine the bug.
- Is the distribution sane (mostly unit, few end-to-end) or an ice-cream cone?
- Anything time-dependent, order-dependent or network-dependent that will flake?

See `software-testing` for the full strategy.

## Reviewing a revert or a hotfix

- Hotfixes get the same rules, minus polish; mark what was skipped and when it lands.
- A revert is reviewed for what it undoes and what stays (data written, migrations applied).
- After the incident, the postmortem decides what the fix should have been.

## Choosing the lens

| Change touches | Lens |
| --- | --- |
| Logic in one module | Standard pass |
| Tests only | Test review |
| Auth, payments, parsing, uploads | Security-focused |
| New module, dependency, schema, process | Architecture |
| Agent output | Standard + claim verification |
| Revert, hotfix, config | Standard, reduced polish, explicit skips |
