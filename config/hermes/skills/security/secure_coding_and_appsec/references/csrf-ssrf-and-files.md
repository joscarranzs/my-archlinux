# CSRF, SSRF and file uploads

Defenses for state-changing requests, server-side fetches and user-supplied files. Sources: OWASP CSRF, SSRF and File Upload cheat sheets; OWASP Top 10:2025 A01/A05.

## CSRF

CSRF abuses ambient cookies: a third-party site makes the victim's browser send an authenticated request. Mitigations, layered:

| Layer | Rule |
| --- | --- |
| Method hygiene | No state changes on GET/HEAD; use POST/PUT/PATCH/DELETE |
| Cookies | `SameSite=Lax` (or `Strict` for admin flows), `Secure`, `HttpOnly`, `__Host-` prefix |
| Tokens | Synchronizer token per session for stateful apps; signed double-submit cookie for stateless APIs |
| Fetch Metadata | Reject `Sec-Fetch-Site: cross-site` (and `none` where unexpected) on state-changing routes |
| Origin check | Compare `Origin` (fallback `Referer`) with the allowed origin list on mutations |
| Framework | Use built-in protection first (.NET antiforgery, Django CSRF middleware, Laravel, Go 1.25 `CrossOriginProtection`, Rails) |

Rules:

- XSS defeats every CSRF control, so fix XSS first.
- Do not set cookies on a parent domain (`Domain=.example.com`); subdomains and CNAMEs then share them.
- Send the CSRF token in a custom header (`X-CSRF-Token`) from JS clients; CORS preflight does not hide a token from a destination you allow with credentials.
- JSON APIs that accept only `application/json` still need protection when cookies authenticate them; content-type checks are not a substitute.
- Login and logout are state-changing: protect them too (login CSRF and forced logout).

## SSRF

Server-side request forgery makes the server fetch attacker-chosen destinations: cloud metadata, internal admin panels, localhost services, other tenants.

### When the destination is known (allowlist)

- Allowlist scheme (`https` only), host and port; map an opaque id to a URL instead of accepting raw URLs where possible.
- Resolve DNS yourself, validate every returned address, then connect to that validated IP (pin it) to avoid rebinding.
- Disable redirects or re-validate each hop; block `file://`, `gopher://`, `dict://`, `ftp://`, `data:`.
- Send no credentials or ambient headers on the outbound call; set short connect/read timeouts and response size caps.
- Do not return raw upstream bodies or error details to the caller.

### When any destination is allowed

- Reject private, loopback, link-local, unique-local and metadata ranges after resolution:
  - IPv4: `0.0.0.0/8`, `10.0.0.0/8`, `100.64.0.0/10`, `127.0.0.0/8`, `169.254.0.0/16`, `172.16.0.0/12`, `192.168.0.0/16`, `224.0.0.0/4`, `240.0.0.0/4`.
  - IPv6: `::1`, `fc00::/7`, `fe80::/10`, `::ffff:0:0/96` mapped IPv4, `64:ff9b::/96` NAT64.
- Prefer an egress proxy or firewall that denies internal ranges; enforce IMDSv2 (session-token required) on cloud instances.
- Handle alternate IP encodings (decimal, octal, IPv6-mapped) by parsing with a real URL parser and IP library, not regex.
- Watch features that fetch: avatar-by-URL, webhooks, PDF/HTML rendering, image resizers, RSS readers, importers, link previews, XML with external entities (disable XXE and DTDs).

## File uploads

| Control | Rule |
| --- | --- |
| Authz | Only authenticated and authorized users upload; upload endpoint is CSRF-protected |
| Extension | Allowlist business-needed extensions; check the final extension after decoding; reject `:` (NTFS streams), null bytes, double extensions |
| Content | Do not trust `Content-Type` or extension; verify magic bytes and parse with a safe library; re-encode images; reject SVG or sanitize it |
| Name | Replace with a generated id + safe extension; never use the client filename on disk |
| Size | Enforce per-file and per-request limits, including after decompression; guard zip bombs |
| Storage | Object storage or a directory outside the webroot, not executable, separate host/domain where possible |
| Serving | Stream through an app handler that checks authorization; send `Content-Disposition: attachment` for user files, `X-Content-Type-Options: nosniff`, and a fixed safe `Content-Type` |
| Scanning | Antivirus or CDR for documents where available; never execute uploaded content |
| Logging | Record uploader, generated name, hash and scan result; alert on failures |

- Public file access goes through an id (`/files/<id>`), never a path derived from user input.
- Path traversal defenses: reject `..`, absolute paths, and canonicalize then verify the resolved path stays under the upload root.

## Sources

- OWASP CSRF Prevention Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html
- OWASP SSRF Prevention Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html
- OWASP File Upload Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html
- WHATWG URL Standard: https://url.spec.whatwg.org/
