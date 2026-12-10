---
name: auth_and_session_architecture_audit
description: Use when reviewing auth, tokens or session design.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Authentication, JWT, OAuth2, Sessions, RBAC]
    category: security
    requires_toolsets: [terminal, file]
---

# Auth and session architecture audit

Checks the identity layer as a design, not a checklist: how tokens are issued and verified,
where authorization is decided, how sessions live and die. Produces findings with `file:line`
and the exploit path, not a list of best practices.

## When to Use

- "revisa el login", "es seguro este JWT", "cómo manejamos sesiones", "RBAC"
- Before exposing an API to third parties or a new tenant.
- A token format, claim set, or session store changed.
- Any "admin" surface, impersonation feature, or password reset flow.

## Prerequisites

- The token/auth code and the client code that stores tokens.
- Local decode without verification: `python3 -c "import base64,json,sys; p=sys.stdin.read().split('.')[1]; print(json.loads(base64.urlsafe_b64decode(p+'=='*3)))"`.

## How to Run

```text
/auth-and-session-architecture-audit review the JWT + refresh flow before launch
```

## Quick Reference

| Check | Failure that matters |
|---|---|
| Signature verified | `jwt.decode(..., verify=False)`, `algorithms=["none"]`, key from `kid` |
| Algorithm pinned | HS256 with the public key as secret (algorithm confusion) |
| Claims enforced | `exp`, `aud`, `iss`, `nbf` decoded but never checked |
| Revocation | No way to kill a token before `exp` |
| Refresh rotation | Long-lived refresh token reused forever, no rotation/reuse detection |
| Cookie flags | Missing `HttpOnly`, `Secure`, `SameSite`; `SameSite=None` without `Secure` |
| Session fixation | Session id not rotated on login |
| Logout | Server keeps the session valid; only the client cookie is dropped |
| Object authz | Role checked, ownership not checked (BOLA) |
| OAuth2 | `state` missing, PKCE absent on public clients, loose `redirect_uri` |

## Procedure

1. **Follow one identity end to end**: login → token/session issued → stored where → sent how
   → verified where → expired how. Write the five steps; gaps become findings.
2. **Decode a real token** (base64 only, never verify by eye) and list the claims. Then grep
   the code for each claim name: a claim nobody reads is a claim nobody enforces.
3. **Check verification settings in code, not in docs**: `search_files` for `jwt.decode`,
   `verify=False`, `algorithms=`, `jwt.verify`, `parseClaimsJws`, `allow_insecure`.
4. **Test the algorithm and key paths**: `alg: none`, HS/RS confusion, `kid` path traversal
   (`../../dev/null`) when the key is loaded from a file.
5. **Check where authorization is decided.** One middleware for authentication is normal;
   authorization for a specific object must be at the handler, using the session's identity,
   never an id from the request body.
6. **Inspect the session lifecycle**: rotation on login and privilege change, invalidation on
   logout, password change and admin revocation, idle vs absolute timeout, concurrent sessions.
7. **OAuth2/OIDC**: exact `redirect_uri` match (no prefix, no wildcard), `state` verified,
   PKCE `S256` for public clients, `id_token` signature and `nonce` checked, tokens never in
   the URL fragment that lands in logs.
8. **Check the client side**: token in `localStorage` (XSS-readable), in a URL query, or in a
   cookie without `HttpOnly`. Those are design decisions with consequences — say which.
9. **Write findings with the exploit line**: "with a stolen refresh token, `POST /refresh`
   issues a new access token and does not rotate the old one (auth.py:88)".

## Pitfalls

- **Decoding is not verifying.** Reading claims proves nothing about the signature check.
- **`verify=False` hidden behind a helper** (`decode_unverified`) used in a real path.
- **Role checks in the UI only.** Any API call bypasses the hidden button.
- **BOLA**: `/invoices/<id>` with a valid user token but no ownership check — the most common
  real-world API bug.
- **JWT `exp` in seconds vs milliseconds**: a token that lives 1000× longer than intended.
- **Logout that only clears the cookie**; the token stays valid until expiry.
- **Password reset tokens** with no expiry, single use, or bound user.
- **Timing-safe comparison** for tokens (`hmac.compare_digest`), not `==`.
- **Testing with a token you minted**: a self-signed token proves nothing if production uses
  a different key path.

## Verification

```text
search_files 'jwt\.decode|verify=False|algorithms=' <repo>
python3 scripts/claims_check.py --token <a-real-token>
```

Every claim in the token appears in the code that enforces it (or is reported as unenforced),
and the logout/rotate paths are demonstrated to invalidate server-side state.
