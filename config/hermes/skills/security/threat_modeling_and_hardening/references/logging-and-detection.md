# Security logging and detection

Logs that let you reconstruct who did what and alert on the few events that matter. Sources: OWASP Logging Cheat Sheet; NIST SP 800-92; MITRE ATT&CK; OWASP Top 10:2025 A09 Security Logging and Alerting Failures.

## What to log

| Category | Events |
| --- | --- |
| Authentication | Login success and failure, logout, lockout, MFA enrolment and failure, password reset request and completion, token refresh failure |
| Authorization | Access denied, role or permission change, admin action, cross-tenant access attempts |
| Session | Session creation, regeneration, expiry, revocation, concurrent sessions |
| Input | Validation failures on security-relevant fields, file upload accept/reject, deserialization errors |
| Admin / config | Config changes, feature flag flips, user create/delete, secret access |
| Data | Bulk export, mass read, deletion, permission changes on sensitive records |
| System | Startup/shutdown, crashes, dependency failures, rate-limit triggers, WAF blocks |

Do not log: passwords, tokens, session ids, full card numbers, secrets, full PII payloads, authorization headers, cookies. Redact at the logger so callers cannot forget.

## Event schema

Structured JSON, one event per line, UTC ISO-8601 timestamp:

```json
{
  "timestamp": "2026-01-14T18:22:41.512Z",
  "level": "info",
  "event": "auth.login.failure",
  "outcome": "denied",
  "actor": { "id": "user_123", "type": "user" },
  "source_ip": "203.0.113.7",
  "target": { "type": "session", "id": null },
  "reason": "invalid_password",
  "correlation_id": "01J8Z...",
  "service": "auth-api",
  "version": "1.4.2"
}
```

- Use a stable event vocabulary (`auth.login.failure`, `authz.denied`, `admin.role.granted`, `data.export.requested`) so queries and alerts do not depend on free text.
- `reason` codes are bounded enums, not exception messages.
- Include `correlation_id`/trace id from the edge so a request can be followed across services.
- Keep levels meaningful: info for normal security events, warn for denied/rate-limited, error for failures needing attention.

## Log injection and integrity

- Encode newlines and control characters in user-derived fields; structured JSON serializers handle quoting, but still cap field length.
- Logs are append-only from the app's perspective; ship them to a central store the app cannot modify or delete.
- Protect access to logs (they contain IPs, user ids, sometimes PII) with the same care as the database.
- Sync clocks (chrony) or timestamps become useless for correlation.
- Set retention from policy (often 90 days hot, 1 year cold for security events); rotate and compress local files; alert on disk fill.

## Detection and alerts

High-signal candidates:

| Signal | Why |
| --- | --- |
| Burst of login failures per account or IP, or distributed spraying | Credential attacks |
| Login success after many failures, or from new ASN/country | Possible compromise |
| MFA reset, password reset, email change followed by session activity | Account takeover path |
| New admin or role grant outside change window | Privilege escalation |
| Access-denied spikes from one actor | Authorization probing |
| Mass export/download or unusual query volume | Data exfiltration |
| Outbound connections to rare destinations or metadata service | SSRF / C2 |
| Secret store access outside deploy pipeline | Credential theft |
| Config change on firewall, IAM, security group, CI workflow | Defense evasion / persistence |
| App crash loop, 5xx spike, disk full | DoS or failing dependency |

- Every alert needs: query, threshold, owner, runbook link and a test that fires it.
- Map key detections to MITRE ATT&CK techniques (T1110 brute force, T1078 valid accounts, T1562 impair defenses, T1611 escape to host) to find gaps.
- Tune noise: start with the ten signals above, measure false positives, and delete alerts nobody acts on.
- Test detection with synthetic events (a scripted failed-login burst) and record the result.

## Pipeline

- App writes JSON to stdout (12-factor) or a local file; the platform ships it (journald, Fluent Bit, Vector, OTel Collector).
- Central store with search and retention (Loki/Elastic/SIEM); restrict who can delete.
- Metrics and traces complement logs: rate-limit counters, auth failure counters, dependency latency.
- Keep audit logs (who changed what) separate from debug logs; audit must survive app log rotation.

## Checklist

- [ ] Auth, authz, admin, data-access and config events logged with structured schema.
- [ ] Redaction verified for passwords, tokens, cookies, PII.
- [ ] Log injection defenses (newline/control char encoding, length caps).
- [ ] Central shipping with integrity protection and retention.
- [ ] Clocks synced on every host.
- [ ] Top ten alerts defined with owners and runbooks.
- [ ] Synthetic event test fires the expected alerts.

## Sources

- OWASP Logging Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html
- NIST SP 800-92: https://csrc.nist.gov/pubs/sp/800/92/final
- OWASP Top 10:2025 A09: https://top10.owasp.org/2025/A09_2025-Security_Logging_and_Alerting_Failures/
- MITRE ATT&CK: https://attack.mitre.org/
