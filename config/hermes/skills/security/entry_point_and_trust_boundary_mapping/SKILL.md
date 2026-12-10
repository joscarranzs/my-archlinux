---
name: entry_point_and_trust_boundary_mapping
description: Use when mapping where untrusted input enters a system.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Threat-Model, Attack-Surface, Trust-Boundary, AppSec]
    category: security
    requires_toolsets: [terminal, file]
---

# Entry point and trust boundary mapping

Produces the inventory an audit actually needs: every place untrusted data enters, what
identity is required at that point, and which trust boundary it crosses. Read-only, and it is
step zero — a taint trace or an auth review without this map misses whole surfaces.

## When to Use

- "qué superficie de ataque tiene esto", "por dónde entra el atacante", "threat model"
- Before `source_to_sink_taint_tracking` or `auth_and_session_architecture_audit`.
- A new service, webhook, consumer, queue or CLI is added.
- Reviewing a repo you have never seen (pair with `codebase_exploration`).

## Prerequisites

- The route/resolver/consumer definitions and the deployment topology (who can reach what).
- `search_files` for entry points; `scripts/surface_map.py` for a first inventory.

## How to Run

```text
/entry-point-and-trust-boundary-mapping map the attack surface of this repo before the audit
```

## Quick Reference

| Surface | Where to look |
|---|---|
| HTTP routes | router files, `@app.route`, `router.`, `HandleFunc`, `Path(` |
| GraphQL | schema/resolvers — auth is per **field**, not per endpoint |
| WebSocket / SSE | upgrade handlers, message handlers |
| Uploads | multipart parsers, filename handling, size limits |
| Webhooks | signature verification before parsing |
| Queue consumers | message schema = input from an untrusted producer |
| CLI / cron | argv, env vars, files under a writable path |
| Internal calls | service-to-service auth: mTLS, tokens, or "the network is trusted" |

## Procedure

1. **Enumerate entry points by kind, not by file**: HTTP, GraphQL, WS, uploads, webhooks,
   queues, CLI, timers. `scripts/surface_map.py <repo>` gives a first pass with file:line.
2. **Assign each one an identity class**: anonymous, authenticated user, admin, service
   account, internal-only. Anything you cannot classify is a finding, not a gap in the map.
3. **Mark the trust boundaries** data crosses: browser→edge, edge→app, app→DB,
   app→third party, app→filesystem, tenant→tenant. Each crossing needs a validation story.
4. **Write the flow per entry point**: input → validation → authz check → sink class
   (SQL, shell, HTTP out, file, template, deserializer). One line each.
5. **Hunt implicit trust**: `X-Forwarded-For` believed for rate limits, internal endpoints with
   no auth, a `userId` taken from the body instead of the session, an admin route gated only
   in the UI, CORS wide open with credentials.
6. **Count what is not reachable in the code**: debug routes, `/metrics`, `/graphql`
   introspection, health endpoints leaking versions, actutator endpoints.
7. **Rank by exposure**: anonymous > authenticated > internal, then by data touched.
8. **Hand the top surfaces to the specialists**: auth/session, taint tracking, business logic,
   dependency audit. The map is the work queue.

## Pitfalls

- **Mapping only web routes.** Queues, cron jobs, webhooks and CLI tools process attacker-
  influenced data too, often with fewer checks.
- **Assuming GraphQL has one auth check.** Field-level resolvers leak objects through nested
  queries; the endpoint-level guard is not enough.
- **Trusting the network.** "Internal" is a trust boundary you have not verified.
- **Missing the second-order flows**: data written by one user and rendered to another
  (support dashboards, admin panels, exports).
- **Confusing authentication with exposure.** A login page in front of an endpoint does not
  make its inputs safe.
- **Forgetting the build and admin surfaces**: CI runners, dashboards, DB consoles.

## Verification

```text
python3 <skill_dir>/scripts/surface_map.py <repo> --json | jq '.entry_points | length'
```

Every entry point in the output is either in your table with an identity class, or listed as
"classified: unknown" with a reason. A map with zero unknowns after ten minutes of work is
usually a map that stopped early.
