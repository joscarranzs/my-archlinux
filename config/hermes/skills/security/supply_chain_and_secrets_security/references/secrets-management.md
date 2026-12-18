# Secrets management and leak response

Keeping credentials out of source, logs, images and CI, and dealing with them when they leak. Sources: OWASP Secrets Management Cheat Sheet; GitHub OIDC docs; Docker BuildKit secrets; OWASP Logging Cheat Sheet.

## Where secrets leak

| Surface | Typical failure |
| --- | --- |
| Git working tree and history | `.env` committed, keys in examples/tests, deleted-in-later-commit still in history |
| CI logs | `set -x`, echoed env vars, error dumps, test fixtures |
| Container images | `ENV`/`ARG` values, copied `.env`, layers in `docker history` |
| Application logs | Request dumps, headers, tokens in URLs, exception payloads |
| Frontend bundles | API keys in build-time env vars shipped to the browser |
| URLs and referrers | Tokens in query strings (logs, proxies, Referer header) |
| Backups, dumps, support tickets, screenshots | Unredacted data |
| Chat, issues, PR descriptions | Pasted credentials |

## Prevention

- `.gitignore` env files, key material, dumps; keep only `.env.example` with placeholders (`your_api_key_here`).
- Pre-commit hook with gitleaks (`gitleaks git --pre-commit --staged` or `detect-secrets-hook`) and the same tool in CI on full history (`gitleaks git .`), plus provider push protection.
- Never pass secrets as Docker `ARG`/`ENV`; use BuildKit `RUN --mount=type=secret,id=...` reading `/run/secrets/...`, and `.dockerignore` the `.env` files.
- Runtime injection only: environment variables from the orchestrator/secret manager or mounted files; secrets never baked at build time.
- Scan images in CI with Trivy (`trivy image --scanners secret`) or Grype; inspect `docker history --no-trunc` for build args.
- Log redaction at the logger: filter authorization headers, cookies, `password`, `token`, `secret`, card and PII fields; never log request bodies by default.
- Tokens in URLs: avoid; if unavoidable, short expiry, one-time, strip before logging.
- Frontend: only publishable keys (`pk_...`); secret keys stay server-side behind your own proxy.

## Storage and access

- Central manager: HashiCorp Vault, AWS/GCP/Azure secret managers, SOPS+age for config files in git (encrypted values, keys in KMS).
- One secret per purpose and environment; no shared prod/dev credentials.
- Least privilege: workloads read only their paths; humans access via break-glass with audit.
- Dynamic or short-lived credentials where supported (DB leases, cloud OIDC, Vault dynamic secrets).
- Rotation: automated where possible, on compromise immediately; dual-credential overlap to avoid downtime.
- Audit access to the secret store; alert on unusual reads.

## If a secret leaked

1. Treat it as compromised the moment it touched a shared place; do not wait to confirm exploit.
2. Revoke or rotate first (disable the key, invalidate sessions/tokens, rotate the password).
3. Check for misuse in provider audit logs (unexpected API calls, new resources, logins).
4. Purge from history (`git filter-repo`, BFG) and force-push, but assume copies exist in forks, caches, CI logs and clones.
5. Add a detection rule for that pattern and the root cause fix (hook, ignore rule, template).
6. Write a short incident note: what leaked, exposure window, actions, follow-ups.

## Kubernetes and orchestration

- Kubernetes `Secret` objects are base64, not encrypted; enable encryption at rest (KMS provider) and RBAC on secrets.
- Prefer external secret operators (External Secrets Operator, Secrets Store CSI driver, Sealed Secrets) over committed manifests.
- Mount as files or env per workload; do not dump all secrets into every pod.
- Restrict `get/list/watch` on secrets to the controllers that need it.

## Checklist

- [ ] No `.env`, keys or tokens tracked; history scanned with gitleaks.
- [ ] Pre-commit hook and CI secret scanning with push protection enabled.
- [ ] Secret manager in use; no long-lived static keys in CI (OIDC).
- [ ] Rotation policy and owners defined per secret.
- [ ] Image scan and `docker history` clean; BuildKit secrets used.
- [ ] Logger redaction tested (auth headers, cookies, passwords, tokens).
- [ ] Incident runbook: revoke, rotate, audit, purge, postmortem.

## Sources

- OWASP Secrets Management Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html
- OWASP Logging Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html
- Docker BuildKit secrets: https://docs.docker.com/build/building/secrets/
- gitleaks: https://github.com/gitleaks/gitleaks
- GitHub OIDC: https://docs.github.com/en/actions/concepts/security/openid-connect
