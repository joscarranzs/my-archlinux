# Authorization and route coverage

How to make sure every request and every resource is authorized, with least privilege. Sources: OWASP Authorization Cheat Sheet, OWASP Top 10:2025 A01 Broken Access Control, NIST SP 800-63B-4 session and AAL guidance.

## Authentication vs authorization

- Authentication answers who the subject is; authorization answers what this subject may do to this resource right now.
- Authenticated does not mean authorized. Every handler performs both: resolve identity, then evaluate policy against the resource.
- Authorization happens on the server, on every request, regardless of what the UI shows or hides.

## Deny by default

- Routes are private unless explicitly declared public (`/login`, `/health`, static assets, docs).
- A middleware or dependency runs before handlers and rejects missing identity with 401.
- A separate policy check per handler rejects authenticated-but-not-allowed with 403 (or 404 where existence is sensitive).
- New routes inherit the default; adding a route without a policy is a failing test, not a review comment.

## Route-level and object-level checks

| Level | Check | Failure mode it prevents |
| --- | --- | --- |
| Route | Is the caller authenticated and allowed this action type? | Anonymous or wrong-role access |
| Object | Does the caller own or belong to this resource/tenant? | IDOR: changing `/orders/123` to `/orders/124` |
| Field | May the caller read/write these fields? | Mass assignment, privilege field escalation |
| Action | Is this transition allowed in the current state? | Approving your own request, refunding after refund |

- Fetch the object with the ownership constraint in the query (`WHERE id = ? AND tenant_id = ?`) rather than fetching then comparing; it also prevents timing leaks.
- Mass assignment: bind only declared input fields; never pass request JSON into the model/ORM update.
- Never trust ids, roles or prices sent by the client; re-read them from the server.

## Policy models

| Model | Fit | Example |
| --- | --- | --- |
| RBAC | Coarse, stable roles | admin, editor, viewer |
| ABAC | Attributes and context | region, clearance, time, amount |
| ReBAC | Relationship graph | owner, member of org, shared with |
| Policy as code | Centralized, testable rules | OPA/Rego, Casbin, Cedar |

Start with roles plus ownership; move to relationships or attributes when "who owns this" becomes the question. Centralize policy so UI, API and background jobs share one truth.

## Multi-tenancy and sensitive resources

- Every query is scoped by tenant id from the session, never from a request parameter.
- Admin panels and internal tools use the same checks plus stronger authentication (MFA, re-auth, IP allowlist, separate host).
- Background jobs, queue consumers and websocket messages carry the acting subject and re-check policy at processing time; they are entry points too.
- Signed URLs and share links: random unguessable token, scoped to one resource and action, short expiry, revocable.

## Status codes and errors

- 401 for missing/invalid authentication; 403 for authenticated but denied; 404 when revealing existence is itself a leak (cross-tenant ids).
- Never include "you need role X" or resource details in a 403 for another tenant.
- Log authorization denials with actor, action, resource id and reason, and alert on spikes.

## Route matrix test

Fill one row per route and one column per identity class; run it as an automated test.

| Route | Anonymous | User A | User B | Admin |
| --- | --- | --- | --- | --- |
| GET /orders | 401 | 200 own | 200 own only | 200 |
| GET /orders/:id | 401 | 200 own / 404 other | 404 | 200 |
| PATCH /orders/:id | 401 | 200 own | 403/404 | 200 |
| DELETE /users/:id | 401 | 403 | 403 | 204 (not self) |

Rules:

- Test both the wrong role and the right role on the wrong object (IDOR).
- Include method overrides (`X-HTTP-Method-Override`) and alternate paths to the same handler.
- Assert status AND that no data leaks in the body.
- A new route without a matrix row fails CI.

## Least privilege

- Application DB user: only DML on its schema, no DDL, no superuser, no access to other schemas.
- Service accounts: one per service, scoped tokens/roles, short-lived via OIDC where available, no shared admin keys.
- Human admins: named accounts, MFA, just-in-time elevation where possible; no shared root.
- Containers and functions: minimal IAM role, no wildcard `*` actions/resources.
- Review grants periodically and remove unused roles.

## Sources

- OWASP Authorization Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html
- OWASP Top 10:2025 A01: https://top10.owasp.org/2025/A01_2025-Broken_Access_Control/
- OWASP Top 10:2025 A06 Insecure Design: https://top10.owasp.org/2025/A06_2025-Insecure_Design/
