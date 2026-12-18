# Secure headers and safe defaults

Response headers, cookies, CORS, TLS and error behavior that should be on by default. Sources: OWASP HTTP Headers and Content Security Policy cheat sheets; OWASP Top 10:2025 A02 Security Misconfiguration.

## Response headers

| Header | Recommended value | Purpose |
| --- | --- | --- |
| `Content-Security-Policy` | app-specific, nonce/hash based (below) | Second layer against XSS, framing, injection |
| `Strict-Transport-Security` | `max-age=63072000; includeSubDomains` (+ `preload` once sure) | Force HTTPS for two years |
| `X-Content-Type-Options` | `nosniff` | Stop MIME sniffing |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | Limit referrer leakage |
| `Permissions-Policy` | `camera=(), microphone=(), geolocation=()` (drop what you use) | Disable unneeded browser features |
| `Cross-Origin-Opener-Policy` | `same-origin` | Isolate browsing context |
| `Cross-Origin-Resource-Policy` | `same-origin` (or `same-site`) | Block cross-origin embedding of your resources |
| `X-Frame-Options` | `DENY` | Legacy fallback; CSP `frame-ancestors` supersedes it |
| `X-XSS-Protection` | `0` (or omit) | The old auditor is deprecated and can cause XSS |
| `Cache-Control` | `no-store` on sensitive responses | Keep secrets out of caches |
| `Content-Type` | correct type with `charset=UTF-8` for HTML | Prevent content confusion |

- Set headers at one layer only; behind a reverse proxy use `proxy_hide_header` before adding your own to avoid duplicates.
- Send the full set on every response, not just the HTML entry page.
- Verify with `curl -sI` and Mozilla Observatory.

## Content Security Policy

Start strict and relax with nonces or hashes:

```
Content-Security-Policy:
  default-src 'self';
  script-src 'self' 'nonce-<random-per-response>';
  style-src 'self' 'nonce-<random-per-response>';
  img-src 'self' data:;
  connect-src 'self';
  object-src 'none';
  base-uri 'self';
  form-action 'self';
  frame-ancestors 'none';
  upgrade-insecure-requests;
```

- Roll out with `Content-Security-Policy-Report-Only` plus a report endpoint, fix violations, then enforce.
- Avoid `unsafe-inline` and `unsafe-eval`; if legacy code needs them, move to nonces first.
- `frame-ancestors 'none'` prevents clickjacking; `'self'` if you embed your own pages.
- A meta tag works for static hosts but cannot carry `frame-ancestors` or reporting.

## Cookies

- Session cookies: `Secure; HttpOnly; SameSite=Lax` (or `Strict`), `Path=/`, no `Domain`, and the `__Host-` name prefix for the strongest scoping.
- Set `Max-Age`/`Expires` deliberately; clear on logout with the same attributes.
- Non-session preference cookies may omit `HttpOnly` but keep `Secure` and a `SameSite` value.
- Never store tokens or session ids in `localStorage` or URLs.

## CORS

- Default to same-origin; no CORS headers needed.
- If cross-origin is required, allowlist exact origins, methods and headers; never reflect arbitrary `Origin`.
- `Access-Control-Allow-Credentials: true` requires an exact origin, never `*`.
- Preflight caching (`Access-Control-Max-Age`) is fine; do not treat CORS as authentication.

## TLS and transport

- TLS 1.2+ (prefer 1.3), modern cipher suites, HSTS on; redirect HTTP to HTTPS.
- Use the Mozilla SSL Configuration Generator (intermediate profile) for nginx/Apache/HAProxy.
- Keep certificates auto-renewed (ACME) and monitor expiry.

## Safe defaults and misconfiguration checklist

| Item | Safe default |
| --- | --- |
| Debug mode | Off in production; generic error pages; no stack traces or SQL in responses |
| Default accounts | Removed or renamed; no default passwords |
| Directory listing | Disabled |
| HTTP methods | Only those used; no `TRACE`/`TRACK`; PUT/DELETE off static servers |
| Admin panels | Separate host/network, auth required, IP allowlist where possible |
| Unused features | Disable sample apps, docs endpoints, GraphQL introspection in prod, verbose health checks |
| Server version | Hide banners where cheap; keep patched instead of relying on hiding |
| Request limits | Body size, header size, timeouts, rate limits on auth and expensive endpoints |
| Upload dir | Not executable, outside webroot |
| Backups and config | No secrets in images, repos or world-readable files |

## Framework quick map

- Express: `helmet()` sets CSP, HSTS, nosniff, frameguard, referrer policy; add `app.disable("x-powered-by")`, rate limiting and `cookie` options.
- Django: `SECURE_HSTS_SECONDS`, `SECURE_CONTENT_TYPE_NOSNIFF`, `SECURE_REFERRER_POLICY`, `SESSION_COOKIE_SECURE`, `SESSION_COOKIE_HTTPONLY`, `CSRF_COOKIE_SECURE`, `SECURE_PROXY_SSL_HEADER`, `DEBUG=False`.
- Nginx: `add_header ... always;` for every response; `server_tokens off;`; `proxy_hide_header` for duplicates.

## Sources

- OWASP HTTP Security Response Headers Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html
- OWASP Content Security Policy Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html
- OWASP Top 10:2025 A02: https://top10.owasp.org/2025/A02_2025-Security_Misconfiguration/
- MDN Strict-Transport-Security: https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Strict-Transport-Security
