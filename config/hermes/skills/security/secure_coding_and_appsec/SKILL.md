---
name: secure_coding_and_appsec
description: Use when hardening app code against injection and XSS.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: security
    tags: [Security, OWASP, Injection, XSS, Headers]
    related_skills: [auth_and_access_control, supply_chain_and_secrets_security, threat_modeling_and_hardening, domain_boundaries_and_contracts]
---

# Secure coding and appsec

Hardens application code against the classic failure classes: injection, XSS, CSRF, SSRF and unsafe file handling, plus secure-by-default headers and configuration. Identity, sessions and permissions belong to `auth_and_access_control`.

## When to Use

- "sanitize input", "prevent SQL injection", "fix XSS", "CSRF protection"
- "SSRF", "safe file upload", "security headers", "Content Security Policy"
- Reviewing a feature or endpoint for OWASP Top 10 style flaws.

Don't use for: authentication, MFA, sessions or authorization models (`auth_and_access_control`); dependency, CI or secret scanning (`supply_chain_and_secrets_security`).

## Prerequisites

None beyond source access; Python 3 stdlib for `scripts/appsec_scan.py`, and a test client or running instance for the manual payload checks.

## How to Run

```
python3 scripts/appsec_scan.py src
```

Apply `templates/headers-and-checklist.md`, then work through the payload list in `references/input-and-injection.md`.

## Quick Reference

| Topic | Covers | File |
| --- | --- | --- |
| Input and injection | allowlist schemas, parameterization, output encoding, XSS contexts | `references/input-and-injection.md` |
| CSRF, SSRF, uploads | tokens, Fetch Metadata, URL allowlists, file rules | `references/csrf-ssrf-and-files.md` |
| Headers and defaults | CSP, HSTS, cookies, CORS, TLS, error pages | `references/headers-and-defaults.md` |
| Config snippets | nginx, Express, Django, cookie header, manual checklist | `templates/headers-and-checklist.md` |
| Static scan | SQL concat, shell, eval, TLS off, debug, weak hashes | `scripts/appsec_scan.py` |

## Procedure

1. Map every entry point (routes, forms, JSON, uploads, webhooks, headers, cookies) and flag the unauthenticated ones. Done when the list matches the router table.
2. Validate all input server-side with allowlist schemas, length limits and canonicalization; client validation is only UX. Rules in `references/input-and-injection.md`.
3. Build queries and OS calls with parameterization or argument arrays, never string concatenation; render user content only through autoescaping engines. Done when the scan reports no sql-concat, shell-injection or dynamic-code findings.
4. Encode on output per context (HTML body, attribute, JS, URL, CSS); sanitize rich text with an allowlist library; deploy a strict CSP with nonces or hashes as a second layer. Per `references/headers-and-defaults.md`.
5. Protect state-changing requests with SameSite cookies plus CSRF tokens or Fetch Metadata checks; reject GET mutations. Per `references/csrf-ssrf-and-files.md`.
6. Constrain outbound requests (scheme and host allowlist, DNS resolution checked against private, loopback, link-local and metadata ranges, no redirects, timeouts) and uploads (extension allowlist, magic bytes, generated names, size limit, storage outside webroot, no execution).
7. Ship secure defaults: HSTS, `X-Content-Type-Options: nosniff`, Referrer-Policy, Permissions-Policy, COOP/CORP, CORS allowlist, Secure/HttpOnly/SameSite cookies, debug off, generic error pages. Copy `templates/headers-and-checklist.md`.
8. Run the manual payload list and the scan before merging, and keep the scan in CI.

## Pitfalls

- Parameterized queries protect values, not identifiers; table and column names must come from a fixed map.
- HTML escaping does not protect inside JavaScript, attributes, CSS or URLs; each context has its own encoder.
- `innerHTML`, `dangerouslySetInnerHTML` and `eval` re-open XSS even under CSP; prefer DOM APIs and a nonce-based CSP.
- SameSite cookies reduce but never replace CSRF tokens on cross-site or legacy flows.
- XSS defeats every CSRF mitigation, so fix XSS first.
- DNS rebinding bypasses a hostname allowlist checked before resolution; validate every resolved IP and the connected socket.
- Blocking 169.254.169.254 by name is not enough; also block IPv6 link-local and redirects.
- Extensions and Content-Type are client-controlled; validate parsed bytes and re-encode images.
- Trusting X-Forwarded-For or Host without a trusted-proxy allowlist enables spoofing.
- CORS wildcard with credentials is invalid in browsers; an allowlist with credentials that echoes any Origin is worse.

## Verification

`scripts/appsec_scan.py src` exits 0, the manual payloads fail safely (validation error, no stack trace), and response headers show CSP, HSTS, nosniff, Referrer-Policy and cookie flags on every route.
