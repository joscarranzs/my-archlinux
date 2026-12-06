# Controls

Controls are the mechanisms, not the policy. Each one here earns its place by removing a class
of failure rather than a single instance.

## Authentication

- **MFA** on anything that holds real data; it removes most credential attacks in one move.
- **Password hashing with a memory-hard KDF** (argon2, bcrypt, scrypt). Never a general hash,
  never a reversible store, never home-made.
- **Sessions**: random, server-validated, rotated on privilege change, expiring; `HttpOnly`,
  `Secure`, `SameSite` cookies; no tokens in URLs.
- **Rate limit** login, registration, password reset and any endpoint that sends messages.
- **Uniform error messages** on login ("invalid credentials", not "no such user") to avoid
  enumeration.
- **Password reset** by single-use, time-limited token; invalidate all sessions on reset.

## Authorisation

- Enforce **per object, server-side, after authentication**: `may(subject, action, object)`.
  Every read, write and delete by id needs it.
- Centralise the check; duplicating it in handlers is how one endpoint ends up missing it.
- Deny by default: an unlisted action is denied, not permitted.
- Test it: authenticate as A, request B's object, expect 403/404. Automate for every object
  endpoint; this single test class catches the most common serious flaw.

## Cryptography

- **TLS everywhere**, HSTS on, modern ciphers; no self-signed in production.
- **Encryption at rest** for sensitive stores; key in a secret manager, rotatable, separate from
  the data.
- **Authenticated encryption** (AES-GCM, ChaCha20-Poly1305) rather than raw modes.
- **Don't invent**: use the platform's vetted library; a custom scheme is a vulnerability with
  documentation.
- **Signatures and hashes** for integrity of artefacts (releases, webhook payloads).

## Secrets

- Out of the repo, out of history, out of logs, out of error messages.
- Environment variables or a secret manager; separate values per environment.
- A scanner in CI that fails on a match, plus rotation of anything that was ever committed —
  deleting the line does not delete the clone.
- Document how to rotate each one; an unrotatable secret is technical debt with a blast radius.

## Input handling

- **Validate shape at the boundary** (type, length, range, allow-list), then trust it inside.
- **Encode at the sink**: SQL parameters, shell argument arrays, HTML escaping, URL encoding.
  One rule per sink; a global sanitizer is a fantasy.
- **File uploads**: size limit, type allow-list, store outside the web root, never execute,
  random names, scan if the content is shared.
- **Outbound requests**: allow-list destinations, no redirects to internal addresses (SSRF),
  timeouts.

## Dependencies and supply chain

- Pin versions, commit the lockfile, update on a cadence in small batches.
- Scan for known advisories; a critical one is an incident with a deadline, not a backlog item.
- Prefer maintained packages; check licence; avoid abandoned transitive dependencies.
- Treat CI as a trust boundary: secrets scoped per environment, third-party actions pinned by
  commit sha, build artefacts immutable.

## Logging, monitoring and detection

- Log: authentication success/failure, permission denials, admin actions, and changes to
  security-relevant configuration — with actor, object, timestamp and result.
- Never log: passwords, tokens, full card numbers, personal data.
- Alert on: spikes in auth failures, new admin accounts, unexpected outbound traffic, errors on
  security endpoints.
- Keep logs long enough to investigate; if they rotate in an hour, you have no history.

## Availability and recovery

- Encrypted backups, off the primary host, with a rehearsed restore and a date.
- Health checks and an alert when the service is down — being down should not depend on a user
  telling you.
- Timeouts, circuit breakers and bounded queues: most "attacks" on small systems are a dependency
  slowing down.

## Checklist

- [ ] MFA where data matters; passwords hashed with a standard KDF.
- [ ] Sessions server-validated, rotated, expiring, cookie flags set.
- [ ] Authorisation per object, centralised, with an automated negative test per endpoint.
- [ ] TLS on, encryption at rest for sensitive data, keys rotatable.
- [ ] Secrets out of repo/logs/errors, with a CI scanner and a rotation path.
- [ ] Input validated at the boundary; encoding at every sink.
- [ ] Dependencies pinned, scanned, with a response deadline for criticals.
- [ ] Security events logged and alerted; backups encrypted and restored at least once.
