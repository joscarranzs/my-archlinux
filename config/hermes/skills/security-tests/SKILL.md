---
name: security-tests
description: "Use when hunting vulnerabilities before attackers do."
version: 1.0.0
author: joscarranzs
license: MIT
metadata:
  hermes:
    tags: [security-testing, sast, dast, sca, pentest, owasp, wstg, ptes, vulnerability]
    category: software-development
    related_skills: [security, software-testing, code-review]
---

# Security testing

Security testing is the evidence half of security: **prove that the controls hold**, before
someone else proves they don't. It is not a scan report — it is a set of methods, each able to
see something the others cannot, applied at the point in the life cycle where they are cheap.

The failure mode is the turned-in report: 400 findings, three real, nobody with time to triage
them. A security test that does not end in prioritised, owned, verified fixes is a ritual.

## When to Use

- Before a release that touches auth, permissions, uploads, payments or personal data.
- When adding a dependency, an endpoint, an integration or a new trust boundary.
- On a schedule, for anything exposed to the internet.
- When something was found in production and the question is "how much else is like this".
- Before an incident review that asks why it was not caught.

## The five methods and what each can see

| Method | Sees | Cannot see | Stage |
| --- | --- | --- | --- |
| **SAST** (static) | Code-level flaws: injection patterns, unsafe crypto, hard-coded secrets, some authz mistakes | Whether the path is reachable; deployment context | IDE, commit, build |
| **SCA** (composition) | Known-vulnerable dependencies, licences, supply chain | Your own code; exploitability in your context | Commit, build, deploy, ongoing |
| **DAST** (dynamic) | Externally reachable behaviour: auth, headers, input handling, config | Internal code paths not exercised; business logic | Test, staging |
| **IAST** (instrumented) | Request-to-code paths observed during tests | Untested paths; needs an agent | Test, QA |
| **Pentest** (human) | Chains, business logic, authorisation design, what tools miss | Coverage of the whole codebase | Milestones, pre-release |

The right question is never "which one wins" but **which combination gives the required evidence
without unmanageable noise**.

## The order that finds the real things

1. **As a spec**: choose an ASVS level and turn its requirements into tests (`security`).
2. **Cheap and continuous**: SCA on every build, SAST on the diff, secret scanning on the commit.
3. **Targeted abuse tests**: object-level authorisation, injection, SSRF, upload, auth flows —
   written as normal automated tests, run in CI.
4. **DAST against a real deployment**, authenticated, with test data.
5. **Human engagement** when the value justifies it: threat-model-driven, scoped in writing.
6. **Re-test the fixes.** An unfixed finding is a report, not a security improvement.

## Route

| Question | Reference |
| --- | --- |
| Which tool for which evidence, and how to wire it into CI | `references/methods.md` |
| What to actually test in a web app or API | `references/web-testing.md` |
| Scoping, rules of engagement, report shape | `references/engagements.md` |
| Triage, severity, SLAs, avoiding alert fatigue | `references/program.md` |
| Where these claims come from | `references/sources.md` |
| The controls being verified | `security` |

## Rules

- **Authorisation in writing, always.** No test against a system you do not own or have explicit
  permission to test. Scope, window, out-of-scope list, contact, in writing.
- **Proof, not speculation.** A finding needs a reproducible request and observed evidence. "This
  might be vulnerable" wastes the team's time and your credibility.
- **Respect the data you find.** No exfiltration beyond the minimum needed to prove impact; no
  third-party data; report, then delete.
- **Triage before reporting.** Deduplicate, remove false positives, rank by exploitability in
  this context.
- **Every real finding gets a regression test**, so it cannot come back silently.
- **Scanning is not testing.** A scanner with no triage and no fix path produces noise and
  complacency.
- **Absence of findings is not absence of vulnerabilities.** Say what was tested, how, and what
  was out of scope.

## Anti-patterns

| Symptom | Real problem |
| --- | --- |
| "We ran a scanner, we're secure" | Coverage confused with assurance |
| 400 findings, none triaged | No programme, just tools |
| Pentest with no written scope | Legal exposure and useless results |
| Testing only the login page | The authorisation behind it is where the data leaks |
| Reporting without reproduction steps | Unactionable by construction |
| Fixing the symptom (blocking one payload) | The class of bug remains |
| Findings fixed but never re-tested | Unknown state, false closure |

## Checklist

- [ ] Written authorisation and scope for anything not your own system.
- [ ] An ASVS level chosen as the requirement baseline.
- [ ] SCA, SAST and secret scanning running continuously.
- [ ] Abuse tests automated: per-object authorisation, injection, SSRF, upload, auth flows.
- [ ] DAST run authenticated against a realistic deployment.
- [ ] Findings deduplicated, ranked, owned, with dates.
- [ ] Fixes verified, with a regression test for each.
- [ ] Coverage and out-of-scope stated in the report.
