# Foundations

## The CIA triad

ISO/IEC 27001 states the three principles the whole discipline is organised around:

| Property | Means | Typical failure |
| --- | --- | --- |
| **Confidentiality** | Only the right people can access the information | Credentials leaked and sold; an endpoint returning another tenant's rows |
| **Integrity** | Data is reliably stored, not altered or destroyed improperly | Accidental deletion; tampering; a silent overwrite |
| **Availability** | The organisation and its users can access it when needed | Database offline; no backup; a dependency outage |

Decide which of the three dominates for each asset. It changes the design: a public read-only
catalogue optimises availability; a payment ledger optimises integrity; a private message store
optimises confidentiality. Trying to maximise all three uniformly is how budgets explode.

Beyond CIA, two properties keep appearing in modern practice: **authenticity** (this is who it
claims to be) and **non-repudiation** (this action happened and cannot be denied). Both are
integrity concerns with a time dimension.

## Risk framing

Security spending is a risk decision: **likelihood × impact**, compared against what the asset is
worth. ISO 31000's process applies unchanged (see `project-analysis`, risk register). What
changes is the adversary: likelihood is not weather, it is intent.

- Threat: who would attack this, and why.
- Vulnerability: what weakness would they use.
- Exposure: whether that weakness is reachable.
- Impact: what it costs if it succeeds.

A vulnerability that is not reachable is not a priority, however impressive it sounds. A small
weakness on the internet-facing login is.

## NIST Cybersecurity Framework 2.0

The most useful organising model for a security programme, and small enough to hold in one
page. Six functions, concurrent and continuous:

| Function | Outcome |
| --- | --- |
| **Govern** | Strategy, expectations, policy, roles, risk tolerance established and monitored |
| **Identify** | Current risks understood: assets, business processes, dependencies |
| **Protect** | Safeguards in place: access management, training, data security, backups |
| **Detect** | Attacks and compromises found and analysed: monitoring, log collection, impact analysis |
| **Respond** | Actions taken on a detected incident: plan executed, contained, communicated |
| **Recover** | Assets and operations restored, integrity of backups verified |

Use it as a self-audit: for each function, what exists, what is missing, what is the next single
improvement. The Govern function is what most hobby projects skip and most failures trace back
to — nobody owns it.

## Defence in depth

One control per threat is a single point of failure. Layer them so that a failure in one is
survivable:

- perimeter (network, TLS, WAF) → identity (MFA, sessions) → authorisation (per object) →
  input handling → data protection (encryption at rest) → detection (logs, alerts) →
  recovery (backups, runbooks).

For a small system, three layers are usually enough: authorisation per object, parameterised
queries, and encrypted backups with a rehearsed restore.

## Threat landscape, in plain terms

The attacks that actually find small systems, in order of frequency:

1. **Credential attacks**: reused passwords, leaked tokens, no rate limit, no MFA.
2. **Missing authorisation**: an endpoint that trusts the client's id.
3. **Vulnerable dependencies**: an old library with a public exploit.
4. **Misconfiguration**: default credentials, open storage bucket, debug mode in production.
5. **Injection**: string-built queries and shell commands.
6. **Phishing and social engineering**: the human layer, which no scanner covers.

Design against that list before imagining advanced adversaries.

## Where security sits in the life cycle

| Phase | Activity | Artefact |
| --- | --- | --- |
| Analysis | Classify assets; identify legal constraints | Asset list, data map |
| Architecture | Threat model; trust boundaries; quality scenario for security | Threat model, ADR |
| Construction | Secure defaults; review lens; dependency policy | Code, review comments |
| Testing | SAST/DAST/SCA; targeted abuse tests | Findings, regression tests |
| Operation | Patching, monitoring, alerting, incident response | Logs, runbooks, postmortems |

Skipping a phase does not remove the work; it moves it to the incident.

## Checklist

- [ ] Assets listed with the dominant CIA property each.
- [ ] Threat, vulnerability, exposure and impact distinguished for the top risks.
- [ ] NIST CSF functions each have at least one existing activity or a named gap.
- [ ] At least three defensive layers on the paths that matter.
- [ ] The six common attack classes were considered explicitly.
- [ ] Security activities assigned to each life-cycle phase.
