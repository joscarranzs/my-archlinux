# Secure design

Security is decided in the design, verified in the tests. This file is the design half.

## Threat modelling, the 30-minute version

For every data flow that crosses a trust boundary:

1. **Draw it** — components, data stores, and the line where trust changes.
2. **Ask what can go wrong**, with STRIDE as the prompt list:

| Letter | Threat | Question |
| --- | --- | --- |
| S | Spoofing | Can someone pretend to be another identity? |
| T | Tampering | Can data be modified in transit or at rest? |
| R | Repudiation | Can an action be denied because nothing was recorded? |
| I | Information disclosure | Can data leak through an error, a log, a backup, an id? |
| D | Denial of service | What breaks under volume or a slow dependency? |
| E | Elevation of privilege | Can a user reach an action they should not? |

3. **Decide** — one mitigation per credible threat, or an explicit acceptance with a reason and
   an owner.
4. **Verify** — each mitigation has a test that would fail if the control disappeared.

For a personal project the top three threats are nearly always: a leaked secret, an endpoint
without object-level authorisation, and an outdated dependency.

## Requirements: ASVS instead of adjectives

The OWASP Application Security Verification Standard is a numbered list of verifiable security
requirements for web applications, which makes it usable as a specification rather than a
sentiment. Levels exist so that "secure enough" becomes a decision: Level 1 for a baseline of
low-sensitivity applications, Level 2 for applications handling real user data, Level 3 for
high-value or high-assurance systems.

Use it as: pick a level, copy the relevant requirements into your acceptance criteria, and test
them. Do not attempt a full implementation for a hobby tool; do not claim "secure" without a
level.

## Secure defaults

- **Deny by default**: allow-lists over block-lists, closed permissions, closed ports.
- **Fail closed** on authorisation and integrity; fail open only for public, non-sensitive reads.
- **Short-lived credentials**, rotated; long-lived tokens are a permanent liability.
- **Least privilege**: one database user per service with the rights it needs; no admin keys in
  clients.
- **No implicit trust by network position**: being behind the firewall is not authentication
  (zero-trust principle).
- **Debug, verbose errors and stack traces off in production**, on in development, never leaking
  paths, versions or queries.

## Attack surface

Count and justify every entry point: HTTP routes, upload handlers, webhooks, cron endpoints,
admin panels, CLI flags that accept paths, deserialisers. For each: who can call it, what it
can reach, what it does on malformed input.

Reduction moves:

- Delete unused endpoints and admin surfaces rather than "protecting" them.
- One authentication mechanism, not three half-configured ones.
- No user-controlled URLs fetched server-side without an allow-list (SSRF).
- No dynamic evaluation of user input (template injection, `eval`, dynamic SQL).

## Privacy as a design constraint

- **Minimise**: collect what the purpose requires, nothing "for later".
- **State the purpose** and keep the data only while it holds.
- **Make deletion possible**: know every place a user's data lives, including logs, caches and
  backups — and have a path for each.
- **Keep personal data out of logs**; if it must be there, tokenise it.
- If the project has users in a regulated jurisdiction, that is a requirement, not a detail
  (see `project-analysis`, feasibility).

## Architecture-level decisions worth recording

- Where authentication terminates and how sessions are validated downstream.
- Where authorisation is enforced (one place, server-side, per object).
- What is encrypted, with which key, and who can decrypt.
- What crosses which boundary, in which direction.
- What the system does when the identity provider, the secret store or the database is down.

Each of these is an ADR: expensive to reverse, invisible in the code, and exactly what a future
reader needs (see `project-architecture`, ADR template).

## Checklist

- [ ] Data flows and trust boundaries drawn.
- [ ] STRIDE applied to each boundary; threats accepted or mitigated with owners.
- [ ] ASVS level chosen and its requirements turned into acceptance criteria.
- [ ] Defaults deny, credentials are short-lived, privileges minimal.
- [ ] Every entry point counted, and the unused ones deleted.
- [ ] Personal data minimised, with a deletion path that covers logs and backups.
- [ ] Security decisions recorded as ADRs.
