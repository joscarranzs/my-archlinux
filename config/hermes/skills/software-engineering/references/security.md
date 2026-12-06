# Security

SWEBOK v4 KA13, added in v4. Security is a product property (ISO/IEC 25010:2023) and an
engineering activity: threat model at design time, safe defaults at construction time,
verification before release.

## OWASP Top 10:2021 — the working checklist

A broad consensus list of the most critical risks to web applications (`top10.owasp.org`):

| Id | Category | Typical defect |
| --- | --- | --- |
| A01 | Broken Access Control | Any authenticated user can reach another's object by changing an id |
| A02 | Cryptographic Failures | Secrets or personal data in plaintext, weak hashing, no TLS |
| A03 | Injection | SQL/shell/template built by string concatenation |
| A04 | Insecure Design | No threat model; a flow that is unsafe by construction |
| A05 | Security Misconfiguration | Default credentials, verbose errors, open storage, debug on |
| A06 | Vulnerable and Outdated Components | Unpatched dependency with a known advisory |
| A07 | Identification and Authentication Failures | Weak session handling, no rate limit, predictable tokens |
| A08 | Software and Data Integrity Failures | Unsigned artefacts, deserialisation of untrusted data, CI trust |
| A09 | Security Logging and Monitoring Failures | Breach invisible because nobody logs or alerts |
| A10 | Server-Side Request Forgery | Server fetches a URL the user supplied |

Use it as a review lens per endpoint and per data flow, not as a certification.

## Threat modelling, 30 minutes

Before building a data flow that crosses trust boundaries:

1. **What are we building** — a sketch of components and data stores.
2. **What can go wrong** — STRIDE as prompts: Spoofing, Tampering, Repudiation,
   Information disclosure, Denial of service, Elevation of privilege.
3. **What are we going to do** — one mitigation per credible threat, or an explicit
   acceptance with a reason.
4. **Did we do a good job** — check the mitigations against the tests that prove them.

For a personal project, the top three threats are almost always: secrets leaking through the
repo, access control missing on an endpoint that takes an id, and a dependency with a known
vulnerability.

## Rules that remove whole classes of bugs

- **Authenticate, then authorise, on the server, per object.** The check is "may this subject
  do this to this object", never "is there a session".
- **Parameterise every query.** No string-built SQL, shell or template; allow-list input
  shapes rather than escaping.
- **Least privilege for tokens and processes**: scopes, separate credentials per environment,
  no admin key in a client.
- **Secrets never in the repo, never in logs, never in error messages.** Env or a secret
  manager, and a scanner in CI that fails on a match.
- **Hash passwords with a memory-hard KDF** (argon2/bcrypt/scrypt), never a general hash;
  store nothing reversible you do not need.
- **Validate at the boundary, encode at the sink** (HTML, SQL, shell, URL) — one rule per
  sink, not one sanitizer for everything.
- **Fail closed on authorisation**, fail open on availability only when the data is public.
- **Log security events** (auth success/failure, permission denials, admin actions) with the
  actor and the object, and alert on anomalies.
- **Dependencies are code you ship**: pin, update on a schedule, and treat a critical
  advisory as an incident.
- **Backups encrypted, restores tested.** Ransomware and fat fingers both count as threats.

## Verification before release

| Check | Evidence |
| --- | --- |
| Access control on every object endpoint | A test that logs in as A and requests B's id, expecting 403/404 |
| Injection | Queries parameterised; a test with `'; --` in every string field |
| Secrets | Scanner clean on the diff and in history |
| Dependencies | No known critical advisory in the lockfile |
| Error handling | No stack traces or internal paths in user-facing responses |
| Transport and headers | TLS enforced, HSTS, sane CORS |

## Privacy as a constraint

Collect the minimum, state the purpose, keep it only as long as needed, and make deletion
possible. Personal data in logs is a breach waiting for a log aggregator. If the project has
users in a regulated jurisdiction, that constraint is a requirement (`requirements.md`) and
an architectural input, not a deployment detail.

## Checklist

- [ ] Is there a threat model, even a one-pager, for each trust boundary?
- [ ] Does every object-level access have a server-side authorisation test?
- [ ] Are secrets out of the repo and out of the logs?
- [ ] Are dependencies pinned and scanned?
- [ ] Do errors say enough for the operator and nothing for the attacker?
- [ ] Are security events logged and alerted?
- [ ] Is there a documented way to rotate every credential?
