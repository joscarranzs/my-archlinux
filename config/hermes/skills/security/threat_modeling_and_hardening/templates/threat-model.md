# Threat model: <system name>

- Version / date / author:
- Reviewers:
- Status: draft / reviewed / accepted

## Scope and assumptions

- In scope: <services, routes, data stores, cloud accounts, CI/CD>
- Out of scope: <with reason>
- Assumptions: <each one checkable>

## Data-flow diagram

```mermaid
flowchart LR
  User[User browser] -->|HTTPS| Edge[CDN / WAF]
  Edge -->|HTTPS| API[API service]
  API -->|SQL| DB[(Primary DB)]
  API -->|HTTPS| Pay[Payment provider]
  Worker[Worker] -->|AMQP| Queue[(Queue)]
  API -->|enqueue| Queue
  CI[CI/CD] -->|deploy| API
```

## Assets

| Asset | Classification | Owner | Notes |
| --- | --- | --- | --- |
| User credentials | Secret | | |
| Orders data | Confidential / PII | | |
| Payment tokens | Restricted | | |

## Trust boundaries

| Boundary | From | To | Controls |
| --- | --- | --- | --- |
| Internet edge | Internet | CDN/WAF | TLS, WAF, rate limit |
| App edge | Edge | API | AuthN, input validation |
| Data | API | DB | AuthZ, TLS, least privilege |
| Build | CI | Prod | OIDC, signed artifacts |

## Attack surface inventory

| Entry point | Exposure | Auth | Notes |
| --- | --- | --- | --- |
| POST /login | public | none | rate limited |
| POST /uploads | public | user | file checks |
| Admin panel | VPN only | user + MFA | |
| Webhook /payments | public | signature | verify HMAC |

## STRIDE threats

| ID | Element | Boundary | Threat (S/T/R/I/D/E) | Scenario | Likelihood | Impact | Existing controls | Mitigation | Owner | Test |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T-01 | /login | App edge | S | Credential stuffing | High | High | rate limit | Breach-list check, MFA | | |
| T-02 | /orders/:id | Data | E | IDOR to another tenant | Medium | High | none | tenant-scoped query | | |

## Risk register

| Risk | Response (mitigate/transfer/accept/eliminate) | Owner | Review date |
| --- | --- | --- | --- |
| | | | |

## Hardening checklist

- [ ] Hosts: SSH key-only, firewall default deny, updates, sysctls, time sync
- [ ] Containers: non-root, read-only FS, drop ALL caps, no-new-privileges, digest pins
- [ ] Kubernetes: restricted PSS, default-deny NetworkPolicy, RBAC least privilege, secrets encrypted
- [ ] TLS modern profile, certificates auto-renewed
- [ ] Backups encrypted and restore tested

## Logging and detection checklist

- [ ] Auth, authz, admin and data-access events in structured JSON
- [ ] Redaction for tokens, passwords, cookies, PII
- [ ] Central shipping with retention and integrity
- [ ] Alerts defined with owner and runbook (spray, privilege change, mass export)

## Review triggers

- New feature or route shipped
- Security incident or near miss
- Architecture, cloud or CI/CD change
- Accepted risk review date reached
