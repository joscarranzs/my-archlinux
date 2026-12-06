# Web testing

The OWASP Web Security Testing Guide (WSTG) is the catalogue; this file is the order in which it
gets you the most for the least effort.

## Order of work

1. **Map**: endpoints, parameters, roles, data flows, entry points. Half the findings come from
   noticing an endpoint nobody remembered.
2. **Identity**: registration, login, logout, reset, session lifecycle.
3. **Authorisation**: per object, per role, per tenant. The highest-yield category in web
   applications.
4. **Input**: injection, XSS, SSRF, deserialisation, file upload.
5. **Business logic**: sequencing, replay, negative quantities, race conditions.
6. **Configuration and disclosure**: headers, errors, debug endpoints, version banners.

## Identity and session

- [ ] Login rate-limited; lockout or backoff after repeated failures?
- [ ] Error messages uniform (no user enumeration)?
- [ ] Password reset: single-use token, expires, invalidates sessions?
- [ ] Session id random, rotated at login and privilege change, invalidated at logout?
- [ ] Cookie flags: `HttpOnly`, `Secure`, `SameSite`?
- [ ] MFA cannot be bypassed by a direct call to the post-login endpoint?

## Authorisation, the one that leaks data

For **every** endpoint that takes an object id:

- [ ] Authenticate as user A, request B's object → 403/404.
- [ ] Authenticate as A, request B's object with a *write* → denied, and nothing written.
- [ ] Anonymous request → 401, not 200 with data.
- [ ] Role escalation: ordinary user calling an admin action.
- [ ] Tenant isolation: cross-tenant id and cross-tenant search.
- [ ] Direct object reference in a *link, export or thumbnail* — not just the API.

This is best written as an automated test per endpoint, run in CI. Manual spot checks miss the
endpoint added last month.

## Injection

- [ ] SQL/NoSQL: parameterised everywhere? Test `' OR 1=1--`, `{"$ne":null}`, and a union
      attempt on every string field that reaches a query.
- [ ] Command: no shell interpolation of user input; if unavoidable, argument arrays.
- [ ] Template: user input never rendered as a template (SSTI).
- [ ] LDAP/XPath/headers: same question — is user input treated as syntax anywhere?
- [ ] Deserialisation: untrusted data never deserialised into objects with behaviour.

## Server-side request forgery

- [ ] Any parameter that becomes a URL fetched by the server: allow-list the hosts.
- [ ] Test `http://169.254.169.254/`, `http://localhost:PORT/`, redirect chains to internal
      addresses, and DNS rebinding style names.
- [ ] Webhooks: signature verified, destination restricted, response size bounded.

## Uploads and files

- [ ] Size limit, type allow-list by content (not extension), random stored names.
- [ ] Stored outside the web root, never executed, never served inline with the user's content
      type.
- [ ] Path traversal: `../../etc/passwd` in every filename parameter.
- [ ] If files are shared: antivirus or sandboxing, and a retention rule.

## Business logic

- [ ] Negative quantities, zero, huge values in carts, transfers, quotas.
- [ ] Replay of a valid request (double submit, replayed webhook, reused coupon).
- [ ] Race conditions: two concurrent requests spending the same balance.
- [ ] State transitions: skipping a step, jumping ahead, cancelling twice.
- [ ] Price and role parameters: can the client set them?

## Configuration and disclosure

- [ ] Security headers: HSTS, CSP, `X-Content-Type-Options`, frame ancestors.
- [ ] Errors return no stack traces, paths, versions or queries.
- [ ] Debug/admin endpoints absent in production; default credentials changed.
- [ ] Directory listing off; source maps and backups not served.
- [ ] CORS restricted to known origins, not `*` with credentials.

## API-specific

- [ ] Every endpoint authenticated unless explicitly public.
- [ ] Rate limits per identity and per IP.
- [ ] Mass assignment: only declared fields writable (`role`, `is_admin` not settable).
- [ ] Pagination and filtering bounded (no unbounded `limit`).
- [ ] GraphQL: introspection off in production, depth and complexity limits, per-field
      authorisation.
- [ ] Versioning: old versions do not bypass new controls.

## Reporting a finding

Reproduction **as a sequence of requests** (curl or equivalent), observed evidence, impact in
business terms, and the fix. Without the sequence it is an opinion.

## Checklist

- [ ] Endpoints and roles mapped before testing.
- [ ] Authorisation tested per object, automated, including cross-tenant.
- [ ] Injection and SSRF checked on every sink and every URL parameter.
- [ ] Uploads and file handling tested for traversal and execution.
- [ ] Business logic abused, not just the happy path.
- [ ] Configuration and disclosure checked on the production-like deployment.
