---
name: auth_and_access_control
description: Use when building authentication and authorization.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: security
    tags: [Security, Authentication, Authorization, Sessions, MFA]
    related_skills: [secure_coding_and_appsec, threat_modeling_and_hardening]
---

# Auth and access control

Implements authentication that resists takeover (password storage, sessions, tokens, MFA) and authorization checked on every route and every resource, least privilege by default. Injection, XSS and headers live in `secure_coding_and_appsec`; build and dependency security in `supply_chain_and_secrets_security`.

## When to Use

- "add login", "store passwords", "session cookies", "JWT", "refresh tokens", "MFA"
- "role-based access", "permissions", "IDOR", "who can see this resource"
- Reviewing a route or object access for missing checks.

Don't use for: input validation, CSRF tokens, CSP (`secure_coding_and_appsec`); secret storage in repos or CI (`supply_chain_and_secrets_security`).

## Prerequisites

Python 3 stdlib for `scripts/auth_scan.py`; a test user matrix (anonymous, user A, user B, admin) and a route inventory for the authorization checks.

## How to Run

```
python3 scripts/auth_scan.py src
```

Fill the route matrix from `templates/auth-patterns.md` before shipping any auth change.

## Quick Reference

| Topic | Covers | File |
| --- | --- | --- |
| Passwords, sessions, tokens, MFA | Argon2id parameters, cookie flags, JWT validation, refresh rotation, TOTP/WebAuthn | `references/passwords-sessions-tokens.md` |
| Authorization | deny by default, route and object checks, RBAC/ABAC, IDOR, matrix tests | `references/authorization-and-routes.md` |
| Patterns | cookie header, Argon2, JWT verify, FastAPI/Express guards, matrix template | `templates/auth-patterns.md` |
| Static scan | alg none, unverified JWT, weak hashes, storage, cookie flags, unguarded routes | `scripts/auth_scan.py` |

## Procedure

1. Inventory auth flows (login, logout, signup, reset, MFA enrolment, refresh) and authorization points (routes, handlers, object fetches, jobs, websocket messages). Done when every route and queue consumer has a named policy.
2. Store passwords with Argon2id (minimum 19 MiB, t=2, p=1), bcrypt cost >= 10, or PBKDF2-HMAC-SHA256 at 600,000 iterations for FIPS; unique salt, optional pepper; accept passphrases of 64+ characters and Unicode; allow paste and managers; block breached passwords; no composition rules or forced rotation (NIST SP 800-63B-4). Per `references/passwords-sessions-tokens.md`.
3. Sessions: opaque id from a CSPRNG with >= 64 bits entropy, regenerated on login and privilege change, invalidated server-side on logout, idle plus absolute timeout, cookie `Secure; HttpOnly; SameSite=Lax` with `__Host-` prefix. Per `references/passwords-sessions-tokens.md`.
4. Tokens: short-lived access tokens (5-15 min), refresh rotation with reuse detection, strict algorithm allowlist, verify signature plus iss/aud/exp/nbf, no PII in payload, store in HttpOnly cookie or memory, and a revocation plan.
5. MFA: TOTP or WebAuthn/passkeys (preferred, phishing-resistant); hashed single-use recovery codes; rate limits on verification; never SMS as the only second factor.
6. Authorization: deny by default; authenticate then authorize on every route and every object fetch (ownership and tenant check); centralize policy; roles for coarse access, attributes or relationships when ownership matters. Per `references/authorization-and-routes.md`.
7. Write the matrix test: every route x anonymous/user/admin/other-tenant, expecting 401/403/404, including object-id substitution (IDOR) and method override. Per `references/authorization-and-routes.md`.
8. Run `scripts/auth_scan.py src` and the matrix; confirm errors and timings do not enumerate users.

## Pitfalls

- Hiding UI controls is not authorization; every request is authorized server-side.
- Checking only the role is not enough; verify the resource belongs to the subject or tenant, because IDOR is the top web risk.
- Fast hashes (MD5, SHA-1, plain SHA-256) for passwords are a breach waiting to happen; use Argon2id.
- bcrypt truncates at 72 bytes; enforce a limit or pre-hash deliberately, and never lower the cost below 10.
- A JWT payload is base64, not encrypted; no secrets or PII in claims.
- Accepting `alg: none` or trusting `kid`/`jku` from the header enables signature bypass and key injection.
- `verify_signature: False` turns a JWT into untrusted JSON.
- Refresh tokens without rotation and reuse detection survive theft silently.
- Login and reset must return generic errors with similar timing to avoid user enumeration.
- MFA bypassed by password reset or a never-expiring "remember this device" is theater.
- Session ids in `localStorage` are readable by any XSS; keep them in HttpOnly cookies.
- CSRF protection still applies to cookie-authenticated mutations.
- Service accounts and database users with full rights break least privilege faster than app bugs.

## Verification

`scripts/auth_scan.py src` exits 0; the matrix test shows every route rejecting anonymous, wrong-role and wrong-tenant requests with the expected status; stored hashes start with `$argon2id$` or `$2`; cookies show Secure, HttpOnly and SameSite.
