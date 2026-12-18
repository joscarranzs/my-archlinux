# Passwords, sessions, tokens and MFA

Credential handling that survives breaches. Sources: OWASP Password Storage, Session Management and Authentication cheat sheets; NIST SP 800-63B-4 (July 2025); OWASP Top 10:2025 A07 Authentication Failures.

## Password storage

| Algorithm | Minimum parameters (OWASP) | Notes |
| --- | --- | --- |
| Argon2id | 19 MiB memory, 2 iterations, 1 degree of parallelism | First choice; tune to ~0.5s on hardware |
| scrypt | N=2^17, r=8, p=1 | When Argon2id is unavailable |
| bcrypt | work factor 10+ | 72-byte input limit; truncate or pre-hash deliberately |
| PBKDF2-HMAC-SHA256 | 600,000 iterations | Only for FIPS-140 requirements |

- Unique random salt per password (libraries do it); pepper in a separate store (env/KMS) optional and never stored with the hash.
- Store the algorithm and parameters with the hash (PHC string like `$argon2id$v=19$m=19456,t=2,p=1$...`) so parameters can be upgraded at login.
- Rehash transparently on successful login when parameters change; support mixed algorithms during migration.
- Never use MD5/SHA-1/SHA-256 or any fast hash for passwords; never encrypt passwords reversibly.
- Accept Unicode and emoji, do not truncate or lowercase, allow paste and password managers.

## Password policy (NIST SP 800-63B-4)

- Minimum 8 characters, maximum at least 64; allow all printable characters and spaces.
- No composition rules (no forced upper/digit/symbol); no security questions; no password hints.
- Check new passwords against a breach list (HIBP k-anonymity API or local blocklist) and reject top weak candidates.
- Do not force periodic rotation; rotate on evidence of compromise only.
- Rate limit login attempts per account and per IP; use progressive delays, not hard lockouts that enable denial of service.
- Respond to login, reset and signup with generic messages and similar timing to prevent user enumeration.

## Password reset and recovery

- Token from a CSPRNG, >= 128 bits, single use, stored hashed, expiry <= 1 hour, bound to the user and purpose.
- Invalidate sessions after a reset (or all other sessions), notify the user by email, do not reveal whether the address exists.
- Recovery codes for MFA: single use, stored hashed, shown once, regenerate on use of any code.

## Sessions

- Session id: CSPRNG, >= 64 bits entropy (128 bits is cheap), opaque, never derived from user data.
- Regenerate the id on login, on privilege change and on logout; invalidate the old one server-side.
- Cookie attributes: `Secure; HttpOnly; SameSite=Lax` (or `Strict`), `Path=/`, no `Domain`, `__Host-` prefix.
- Timeouts: idle timeout (shorter for admin/high-risk, e.g. 15-30 min) and absolute timeout (e.g. 8-12 h); enforce server-side.
- Store sessions server-side (or signed, encrypted cookies with integrity); allow the user to list and revoke active sessions.
- Bind nothing to client IP or User-Agent for enforcement (they change); use them only as risk signals.
- Logout clears cookie and server record; clear session on password change.

## Tokens and JWT

- Access tokens short-lived (5-15 min); refresh tokens long-lived, rotated on every use, with reuse detection that revokes the family.
- Validate strictly: signature, allowed algorithm list (`RS256`, `ES256`, never `none` or `HS256` with a public key), `iss`, `aud`, `exp`, `nbf`, and `kid` against your own key set.
- Fetch keys only from a trusted JWKS URL; never from the token header (`jku`, `x5u`).
- No secrets, PII or authorization decisions you cannot revoke in the payload; claims are readable by anyone.
- Store tokens in HttpOnly, Secure cookies or in memory; not in `localStorage`/`sessionStorage` where XSS reads them.
- Revocation: keep a denylist by `jti` for logout/high-risk events, or keep sessions server-side and issue short tokens.
- OIDC/OAuth: use Authorization Code + PKCE for public clients; never implicit flow; validate state and nonce.

## MFA

| Factor | Phishing resistance | Notes |
| --- | --- | --- |
| Passkeys / WebAuthn | High | Preferred; bound to origin; AAL2/AAL3 capable |
| TOTP (RFC 6238) | Medium | Shared secret, 30s step, accept +/-1 window, rate limit, prevent replay |
| Push notification | Medium | Number matching to stop MFA fatigue |
| SMS / email OTP | Low | Restricted authenticator; fallback only, not sole factor for high risk |

- Enrol MFA before sensitive operations; require re-authentication for password/email/MFA changes.
- Recovery codes: hashed, single use, 8-10 codes, shown once.
- Rate limit verification attempts (5 per 15 min) and alert on repeated failures.

## Sources

- OWASP Password Storage Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
- OWASP Session Management Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html
- OWASP Authentication Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html
- NIST SP 800-63B-4: https://csrc.nist.gov/pubs/sp/800/63/b/4/final
- OWASP Top 10:2025 A07: https://top10.owasp.org/2025/A07_2025-Authentication_Failures/
