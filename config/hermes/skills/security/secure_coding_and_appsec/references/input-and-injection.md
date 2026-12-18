# Input validation, injection and XSS

Validation rules and injection defenses for the OWASP Top 10:2025 A05 Injection and the encoding chapters of ASVS 5.0. Sources: OWASP Input Validation, XSS Prevention and Injection Prevention cheat sheets; ASVS 5.0.0.

## Validate, don't sanitize blindly

- Prefer allowlist validation over denylist: define the exact shape (type, length, charset, range, enum) and reject everything else.
- Validate on the server; client validation is convenience only. Use the same schema for every entry point: HTTP, CLI, queue, file import.
- Use schema libraries (Pydantic, Zod, JSON Schema, Bean Validation) with `extra="forbid"` or equivalent on strict endpoints.
- Set maximum lengths on every string, array size on every list, size on every body and file.
- Canonicalize before validating: decode once, normalize Unicode (NFKC where appropriate), resolve case, reject null bytes and control characters.
- Validate type and range, not just presence; reject unexpected enum values; never cast with `int()` and hope.
- Sanitization is for rich content where arbitrary HTML is allowed; use a maintained allowlist sanitizer (DOMPurify server-side via jsdom, Bleach, Sanitizer API) and still encode on output.

## Injection families

| Attack | Bad pattern | Defense |
| --- | --- | --- |
| SQL | string concat or f-string into `execute` | Parameterized queries / prepared statements; identifiers from a fixed map |
| NoSQL | `{$where: user}` or operator injection via JSON keys | Strict schema, reject unknown keys, cast types, never pass raw operators |
| OS command | `shell=True`, `os.system`, `exec()` with interpolation | Argument arrays, `execFile`/`spawn` without shell, allowlist binaries |
| Template | compiling user templates (Jinja, EJS, Handlebars) | Never compile user-supplied templates; sandbox and static templates |
| LDAP / XPath | string-built filters or expressions | Escaping libraries, fixed filters, parameterized APIs |
| Log injection | raw user input written to logs | Encode newlines and control chars, structured JSON logs |
| Header / CRLF | user input in headers | Reject CR/LF, use framework header APIs |
| Deserialization | `pickle.loads`, Java native, YAML unsafe load | JSON + schema, `safe_load`, allowlist classes |

Parameterized query example (the value is data, not code):

```python
cur.execute("SELECT * FROM orders WHERE customer_id = %s AND status = %s", (cid, status))
```

If a column or sort direction must vary, map a small fixed dictionary of allowed names to SQL fragments.

## XSS and output encoding

Encode at output, for the context where the data lands. Storing encoded data is wrong; encode when rendering.

| Context | Encode with |
| --- | --- |
| HTML body | HTML entity encoding (`&lt;`, `&gt;`, `&amp;`, `&quot;`, `&#x27;`) |
| HTML attribute | HTML attribute encoding; always quote attributes |
| JavaScript string | JS Unicode escaping (`\u003c`); avoid inline scripts; pass data via `JSON.parse` of a safe block or data attributes |
| URL parameter | Percent-encoding plus scheme and host allowlist; block `javascript:` and `data:` |
| CSS | CSS escape sequences; avoid user-controlled CSS entirely |

- Use frameworks that autoescape by default (React JSX, Jinja2 with autoescape, Django templates, Thymeleaf).
- Never use raw sinks: `innerHTML`, `outerHTML`, `document.write`, `dangerouslySetInnerHTML`, `v-html`, `bypassSecurityTrust*`, `eval`, `new Function`, `setTimeout(string)`.
- If you must build HTML in JS, use `textContent` and `createElement`, or sanitize with DOMPurify.
- Rich text: sanitize with an allowlist of tags and attributes, strip `style`, `class`, `id` unless needed, rewrite links to `http(s)` only, add `rel="noopener noreferrer"` to `target=_blank`.
- Add `X-Content-Type-Options: nosniff` and a correct `Content-Type: text/html; charset=UTF-8` so uploads cannot be sniffed as HTML.
- CSP is the second layer, not the first: see `references/headers-and-defaults.md`.

## Manual payload checklist

Run these against every input in a test environment and confirm they are rejected or inert:

1. SQL: `' OR '1'='1`, `1; DROP TABLE x`, `admin'--`, and a time-based `pg_sleep` style probe.
2. XSS: `<script>alert(1)</script>`, `"><img src=x onerror=alert(1)>`, `javascript:alert(1)` in URL fields, SVG payloads in uploads.
3. Template: `{{7*7}}`, `${7*7}`, `<%= 7*7 %>` in every text field.
4. Command: `; id`, `| whoami`, `` `id` ``, `$(id)` in filenames and parameters passed to tools.
5. Path traversal: `../../etc/passwd`, `..%2f..%2f`, absolute paths, null bytes in filenames.
6. Oversized inputs, deep JSON nesting, duplicate keys, wrong types, extra fields.

## Sources

- OWASP Top 10:2025: https://top10.owasp.org/2025/
- OWASP Input Validation Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html
- OWASP Cross Site Scripting Prevention Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html
- OWASP Injection Prevention Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Injection_Prevention_Cheat_Sheet.html
- OWASP ASVS 5.0.0: https://asvs.owasp.org/
