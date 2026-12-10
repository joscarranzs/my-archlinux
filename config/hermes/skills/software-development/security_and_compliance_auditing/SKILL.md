---
name: security_and_compliance_auditing
description: Use when auditing code for secrets, auth and input trust.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Security, OWASP, Secrets, Validation]
    category: software-development
    requires_toolsets: [terminal, file]
---

# Security and compliance auditing

Audits a change or a repo for the failures that actually get exploited: committed secrets,
missing authorization, unvalidated input, injection sinks, unsafe deserialization, dependency
risk. Findings are ranked with evidence and a fix. It does not certify compliance or run
network pentests.

## When to Use

- "audita esto", "es seguro?", "revisa secretos", "antes de publicar el repo"
- Code touching auth, sessions, uploads, SQL, shell, deserialization, or money.
- Before making a repo public, or after adding a dependency.
- A code review where the diff crosses a trust boundary.

## Prerequisites

- Read access; no exploitation. Use `search_files` for patterns, `terminal` for audit tools.
- Audit tools are not installed globally: run them through the project
  (`uv run --with pip-audit pip-audit`, `pnpm audit`, `docker scout`).

## How to Run

```text
/security-and-compliance-auditing audit the upload endpoint before it ships
```

## Quick Reference

| Check | Look for (search pattern) |
|---|---|
| Secrets | `(api[_-]?key\|token\|password\|secret)\s*=\s*[\"'][^\"']{12,}`, `sk-`, `ghp_`, `AKIA`, `BEGIN .*PRIVATE KEY` |
| Env files | staged/committed `.env`, `auth.json`, `*.pem`, `*.key` |
| SQL injection | string-built queries: `f"SELECT`, `\+ \"SELECT`, `execute(.*%s.*%` |
| Command injection | `shell=True`, `os.system`, `subprocess.*\{`, `child_process.exec(` |
| Unsafe deserialize | `pickle.loads`, `yaml.load(` without SafeLoader, `eval(`, `Function(` |
| Authz | handlers with no actor check: `def (get\|update\|delete)_` + no `current_user`/`require_` |
| SSRF | user-supplied URL fetched server-side |
| Secrets in logs | `logger.*(token\|password\|authorization)` |
| Deps | `uv run --with pip-audit pip-audit` / `pnpm audit --prod` |

## Procedure

1. **Map the trust boundaries first**: where untrusted data enters (HTTP, CLI, file upload,
   webhook, queue) and where it reaches a sink (SQL, shell, filesystem, template, HTTP out).
   No boundary, no audit — say so instead of producing a generic checklist.
2. **Scan for secrets** in the working tree and in git history
   (`git log -p --all -- .env ':!*.lock' | rg 'sk-|ghp_|AKIA'`). A secret deleted in a later
   commit is still leaked; it needs rotation, not deletion.
3. **Check authorization on every new route/handler**, not just authentication. The common
   bug is a correct `login_required` with no ownership check: user A reading user B's row.
4. **Validate at the boundary, not deep inside**: type, length, range, encoding, allowlist.
   Reject, don't sanitize silently; the client must see the failure.
5. **Trace each injection sink** to a source. A parameterized query with a string-built
   table name is still injection.
6. **Check the crypto and session basics**: password hashing (argon2/bcrypt, not sha256),
   cookie flags (`Secure`, `HttpOnly`, `SameSite`), CSRF on state-changing forms, token
   expiry, secret compared with a constant-time function.
7. **Run the dependency audit** and report only reachable/vulnerable packages with versions.
8. **Rank findings**: critical (exploitable now, data or RCE), high (auth bypass, secret
   leaked), medium (needs chaining or local access), low (hardening). Each finding gets
   `file:line`, the exploit path in one sentence, and the fix.

## Pitfalls

- **Checklist output with no file:line.** Unverifiable findings train people to ignore the
  audit.
- **Calling a leaked secret "removed" because the file was deleted.** Rotation is the fix;
  history still carries it. `git filter-repo` rewrites history — a decision for the owner.
- **Confusing authentication with authorization.** Both, on every path.
- **"Escaped, therefore safe"**: HTML escaping does not stop SQL injection; context matters.
- **Severity inflation.** A missing `X-Frame-Options` is not critical; crying wolf buries
  the real finding.
- **Auditing `dist/`, `vendor/`, `node_modules/`** and reporting third-party code you will
  not patch. Scope to first-party paths.
- **Reading `.env` values to "check" them.** Check names and shapes; never print a value.

## Verification

```text
git -C <repo> diff --cached | rg 'sk-|ghp_|AKIA|BEGIN .*PRIVATE KEY' ; echo "hits=$?"
```

`hits=1` (no match) and every finding in the report carries a path, a line, and a fix. A
clean scan is not a clean audit: state which boundaries you inspected and which you did not.
