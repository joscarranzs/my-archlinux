# Threat modeling process

A repeatable way to find what can go wrong before code ships. Sources: OWASP Threat Modeling community page and Threat Modeling Manifesto; Microsoft STRIDE; NIST SP 800-30 style risk framing.

## Four questions

1. What are we working on? (scope, diagram, assets, trust boundaries)
2. What can go wrong? (threats per element and boundary)
3. What are we going to do about it? (mitigations, owners, tests)
4. Did we do a good job? (verification, residual risk, review date)

## Step 1: diagram the system

Data-flow diagram elements:

| Element | Symbol | Examples |
| --- | --- | --- |
| External entity | rectangle | user, browser, partner API, admin, attacker |
| Process | circle | API service, worker, SPA, lambda |
| Data store | open rectangle | database, S3 bucket, queue, cache, secrets store |
| Data flow | arrow | HTTPS request, SQL query, event, backup copy |
| Trust boundary | dashed line | internet to DMZ, DMZ to app, app to DB, CI to prod, admin to prod |

Rules: every arrow crosses a boundary or stays inside one; label protocols and data sensitivity; include CI/CD, backups, logging and third-party SaaS, because that is where real breaches hide. Draw it in OWASP Threat Dragon, draw.io or a text sketch committed with the model.

## Step 2: enumerate attack surface

- Public HTTP routes, auth endpoints (login, reset, MFA, token refresh), file uploads, webhooks and callbacks.
- Admin and internal panels, debug endpoints, metrics, health checks, GraphQL introspection.
- Queues, scheduled jobs, event consumers, websockets.
- DNS, TLS certificates, subdomains, cloud storage buckets, IAM roles, metadata service.
- CI/CD pipelines, build runners, package registries, deployment credentials.
- Third-party integrations and the data each one receives.

Confirm with `ss -tulpn`, `nmap -sT`, cloud inventory and the router table. Anything reachable that nobody listed is a finding by itself.

## Step 3: STRIDE per element

| Threat | Property violated | Prompt | Typical mitigations |
| --- | --- | --- | --- |
| Spoofing | Authentication | Can someone claim another identity? | MFA, signed requests, mTLS, secure sessions |
| Tampering | Integrity | Can data or code be modified in transit, at rest or in the build? | TLS, signatures, checksums, input validation, signed artifacts |
| Repudiation | Non-repudiation | Can an actor deny an action? | Audit logs with identity, tamper-evident log storage |
| Information disclosure | Confidentiality | Can data leak to the wrong party? | Encryption, least privilege, redaction, no PII in logs |
| Denial of service | Availability | Can a cheap request exhaust a resource? | Rate limits, quotas, timeouts, body size caps, autoscaling |
| Elevation of privilege | Authorization | Can a user reach admin or another tenant? | Deny-by-default authz, object checks, least privilege |

Also run LINDDUN prompts when personal data is in scope, and attack trees for high-value paths (account takeover, payment fraud, admin access).

## Step 4: rate and decide

- Score each threat as likelihood (low/medium/high) x impact (low/medium/high) with a one-line justification; avoid pseudo-precise numbers without evidence.
- For each risk pick a response: mitigate, transfer (insurance/contract), accept (owner + review date), eliminate (remove feature/endpoint).
- Each mitigation gets a concrete control (which skill or config), an owner and a verification test.
- Track residual risk after mitigations; the model is done when every high risk has a decision.

## Step 5: verify and keep alive

- Test mitigations: authz matrix, SSRF/upload payloads, dependency scans, firewall rules, alert firing.
- Re-run the model when a new feature ships, an incident happens, or the architecture or infrastructure changes.
- Keep the document in the repo next to ADRs so diffs are reviewable.
- Review accepted risks on their review date; expired acceptances become findings again.

## Methods quick map

| Method | Focus | Use when |
| --- | --- | --- |
| STRIDE | Threats per element | Default for software systems |
| Attack trees | Paths to one goal | High-value target (admin, payments) |
| PASTA | Risk-centric, seven stages | Larger programs with business context |
| LINDDUN | Privacy threats | Personal data processing |
| Kill chains / ATT&CK | Adversary phases and TTPs | Detection mapping and red team |

## Sources

- OWASP Threat Modeling: https://owasp.org/www-community/Threat_Modeling
- Threat Modeling Manifesto: https://www.threatmodelingmanifesto.org/
- OWASP Threat Dragon: https://owasp.org/www-project-threat-dragon/
- Microsoft STRIDE: https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats
