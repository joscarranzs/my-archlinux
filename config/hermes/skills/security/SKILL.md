---
name: security
description: "Use when protecting a system: threats, controls, incidents."
version: 1.0.0
author: joscarranzs
license: MIT
metadata:
  hermes:
    tags: [security, ciberseguridad, cia-triad, threat-modeling, controls, nist-csf, owasp, incidents]
    category: software-development
    related_skills: [security-tests, code-review, project-architecture]
---

# Security

Security protects the **confidentiality, integrity and availability** of information — the CIA
triad that ISO/IEC 27001 and NIST both build on — against unauthorised access, tampering,
attack and failure. It is a property of the whole system: code, configuration, dependencies,
infrastructure, and the person operating it at 3am.

Two shapes of failure to avoid:

- **Security as a final review** — by then the design has already decided the outcome.
- **Security as fear** — a list of prohibitions with no model of what is being protected and
  from whom, which produces theatre and a false sense of safety.

## When to Use

- Designing anything that stores data, authenticates someone, or exposes an interface.
- Before shipping a change that touches auth, permissions, secrets, uploads or payments.
- When a new dependency, service or integration enters the system.
- When an incident happens, and when writing what should have prevented it.
- When deciding how much security this particular project deserves — which is a real question
  with a real answer, not a uniform one.

## The five questions

1. **What am I protecting?** Assets, in business terms: money, identity, personal data, uptime,
   reputation, code integrity.
2. **From whom?** Opportunistic scanners, a curious user, a malicious insider, a targeted
   attacker. The answer changes every control.
3. **Where are the trust boundaries?** Every place data crosses from less-trusted to
   more-trusted. Controls live there, not scattered evenly.
4. **What is the impact if it fails?** Confidentiality, integrity or availability — one of the
   three usually dominates, and that ordering sets the priority.
5. **What will tell me it is failing?** Detection is part of security; a breach nobody notices
   is the worst outcome, not a neutral one.

## Route

| Question | Reference |
| --- | --- |
| CIA, risk framing, NIST CSF 2.0 functions | `references/foundations.md` |
| Threat modelling, trust boundaries, secure defaults, ASVS | `references/secure-design.md` |
| Authentication, authorisation, crypto, secrets, dependencies, logging | `references/controls.md` |
| Proving the controls actually hold | `security-tests` |
| Where these claims come from | `references/sources.md` |

## Rules

- **Authorise per object, on the server.** "Is there a session" is authentication; "may this
  subject do this to this object" is authorisation. Half of web breaches are the second one
  missing.
- **Fail closed on access, fail open only on public data.** A broken authorisation check must
  deny, not permit.
- **Least privilege, everywhere**: tokens, processes, database users, CI secrets.
- **Secrets never in code, logs, errors or fixtures**; env or a secret manager, with a scanner in
  CI that fails on a match.
- **Validate input at the boundary, encode at the sink.** One rule per sink (SQL, shell, HTML,
  URL); a single universal sanitizer is a fantasy.
- **Dependencies are code you ship**: pinned, scanned, and a critical advisory is an incident.
- **Log security events with actor and object**, alert on anomalies, and keep secrets out of logs.
- **Backups encrypted and restores rehearsed.** Ransomware and fat fingers are both threats.
- **Every control has an owner and a test.** An unverified control is a belief.
- **Say what you are not defending against.** Explicit gaps are managed risk; unstated ones are
  surprises.

## Proportionality

| Project | Baseline |
| --- | --- |
| Local tool, no data | Keep secrets out of the repo; don't run untrusted input as code |
| Personal service with accounts | Auth + per-object authorisation, TLS, hashed passwords, patched deps, backups |
| Anything with other people's data | Threat model, ASVS L2 as requirements, logging and alerting, incident plan, retention/deletion |
| Money, health or regulated data | ASVS L3, independent review, formal incident response, audit trail |

## Anti-patterns

| Symptom | Real problem |
| --- | --- |
| "We'll add security at the end" | Controls retrofitted cost ten times more and miss the design |
| Permissions checked in the UI only | The API is the boundary; the UI is a suggestion |
| A secret in a config file "just for now" | It is in history forever; rotate it, don't delete it |
| Custom crypto or password hashing | Use the standard KDF; novelty here is a vulnerability |
| No logs of auth failures | Breaches become visible only from outside |
| Scanning without triage | Alert fatigue; real findings drown |
| Every risk "accepted" by nobody | No owner, no decision |

## Checklist

- [ ] Assets, adversaries and the dominant CIA property are written down.
- [ ] Trust boundaries identified; controls placed at them.
- [ ] Every object access has a server-side authorisation check and a test.
- [ ] Secrets out of the repo, out of logs, rotatable.
- [ ] Dependencies pinned and scanned; a response path for critical advisories.
- [ ] Security events logged and alerted; a way to notice a breach.
- [ ] Backups encrypted, restore rehearsed, deletion path defined.
- [ ] Gaps and accepted risks named, with an owner and a date.
