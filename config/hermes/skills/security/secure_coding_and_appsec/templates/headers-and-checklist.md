# Headers, config snippets and manual checklist

Copy per stack; keep each header at one layer only.

## nginx

```nginx
server_tokens off;
add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'nonce-$request_id'; style-src 'self' 'nonce-$request_id'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'; upgrade-insecure-requests" always;
add_header Strict-Transport-Security "max-age=63072000; includeSubDomains" always;
add_header X-Content-Type-Options "nosniff" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;
add_header Cross-Origin-Opener-Policy "same-origin" always;
# When the app already sends headers:
# proxy_hide_header X-Frame-Options;
# add_header X-Frame-Options "DENY" always;
```

## Express

```js
import helmet from "helmet";
import rateLimit from "express-rate-limit";

app.disable("x-powered-by");
app.use(helmet());
app.use(helmet.hsts({ maxAge: 63072000, includeSubDomains: true }));
app.use("/auth", rateLimit({ windowMs: 60_000, limit: 10 }));
app.use(express.json({ limit: "100kb" }));
```

## Django settings

```python
DEBUG = False
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 63072000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = True
CSRF_TRUSTED_ORIGINS = ["https://app.example.com"]
```

## Session cookie

```
Set-Cookie: __Host-session=<opaque-id>; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=28800
```

## Verify

```sh
curl -sI https://app.example.com/ | grep -Ei 'content-security-policy|strict-transport|x-content-type|referrer-policy|permissions-policy|set-cookie'
```

## Manual checklist per endpoint

- [ ] SQL payloads return validation errors, no DB errors or timing change.
- [ ] XSS payloads render as text in HTML, attributes, JS strings and URLs.
- [ ] Template payloads (`{{7*7}}`, `${7*7}`) are not evaluated.
- [ ] State-changing requests without CSRF token or from cross-site origin are rejected.
- [ ] GET requests never mutate state.
- [ ] SSRF: `http://169.254.169.254/latest/meta-data/`, `http://127.0.0.1:22`, `http://[::1]/`, decimal-IP forms and redirects are blocked.
- [ ] Upload: double extension, wrong magic bytes, SVG with script, oversized file, zip bomb are rejected; stored file is not executable and served as attachment.
- [ ] Errors show no stack trace, SQL, internal hostnames or versions.
- [ ] CORS: arbitrary Origin is not reflected; credentials only with exact origin.
- [ ] Cookies carry Secure, HttpOnly, SameSite on every set.
