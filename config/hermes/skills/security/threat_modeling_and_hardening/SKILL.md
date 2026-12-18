---
name: threat_modeling_and_hardening
description: Use when threat modeling or hardening systems.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: security
    tags: [Security, Threat Modeling, Hardening, Logging, STRIDE]
    related_skills: [secure_coding_and_appsec, auth_and_access_control, supply_chain_and_secrets_security]
---

# Threat modeling and hardening

Maps attack surfaces and risks before deploy, hardens servers, containers and services, and leaves logs useful for detecting incidents. It turns findings from the other security skills into a prioritized model plus operational controls.

## When to Use

- "threat model", "STRIDE", "attack surface", "what can go wrong", "security review before launch"
- "harden this server or container", "CIS benchmark", "SSH hardening", "pod security"
- "security logging", "audit logs", "detection", "alerting"

Don't use for: fixing code flaws (`secure_coding_and_appsec`), auth design (`auth_and_access_control`), dependency or secret hygiene (`supply_chain_and_secrets_security`).

## Prerequisites

Architecture diagram or source, access to host and container configs, Python 3 stdlib for `scripts/hardening_audit.py`; optional CIS-CAT, Lynis, OpenSCAP, kube-bench, Trivy.

## How to Run

```
python3 scripts/hardening_audit.py --system
python3 scripts/hardening_audit.py --dockerfile path/to/Dockerfile
```

Write the model with `templates/threat-model.md` before launch and keep it in the repo.

## Quick Reference

| Topic | Covers | File |
| --- | --- | --- |
| Threat modeling | four questions, DFD and trust boundaries, STRIDE, risk rating, methods, update triggers | `references/threat-modeling-process.md` |
| Hardening | Linux host, SSH, firewall, sysctls, containers, Kubernetes, CIS baselines | `references/hardening-servers-and-containers.md` |
| Logging and detection | events to log, schema, redaction, integrity, alerts, ATT&CK | `references/logging-and-detection.md` |
| Model template | scope, DFD, STRIDE table, risks, mitigations, checklists | `templates/threat-model.md` |
| Local audit | sysctl/SSH/listeners and Dockerfile checks | `scripts/hardening_audit.py` |

## Procedure

1. Scope the system and draw a data-flow diagram: external entities, processes, data stores, flows and trust boundaries (internet to edge, edge to app, app to DB, app to third parties, CI to prod, admin to prod). Per `references/threat-modeling-process.md`.
2. Enumerate attack surface: public routes, auth endpoints, uploads, webhooks, admin panels, queues, DNS, integrations, CI/CD and cloud roles; confirm listeners with `ss -tulpn` or `nmap`. Done when every entry point maps to a trust boundary.
3. Apply STRIDE per element across each boundary (Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege); rate each threat by likelihood and impact with existing controls noted. Per `references/threat-modeling-process.md`.
4. Decide mitigations: eliminate, reduce, transfer or accept with owner and review date; map each to a control and a test. Record everything in `templates/threat-model.md`; re-run on new feature, incident or architecture change.
5. Harden hosts: minimal services, SSH keys only with no root login, default-deny firewall, unattended updates, kernel sysctls, time sync, least-privilege sudo, CIS baseline. Per `references/hardening-servers-and-containers.md`.
6. Harden containers and Kubernetes: non-root user, read-only root filesystem, drop all capabilities, `no-new-privileges`, seccomp/AppArmor, digest-pinned minimal images, no privileged/host namespaces/hostPath, Pod Security restricted profile, default-deny NetworkPolicies, RBAC least privilege, secrets encrypted at rest.
7. Ship detection-ready logs: structured JSON with UTC timestamp, event, actor, source IP, target, outcome, correlation id; log auth events, access-control denials, admin actions, validation failures and errors; never secrets or PII; centralize, protect integrity, sync clocks, set retention. Per `references/logging-and-detection.md`.
8. Define alerts on high-signal events (spraying or lockouts, privilege change, new admin, mass data access, unexpected egress, config drift), test them, and run `scripts/hardening_audit.py` before deploy.

## Pitfalls

- A threat model that is never updated is stale; re-run it on new features, incidents and architecture changes.
- DREAD scoring is largely retired; use likelihood x impact with evidence and review dates.
- STRIDE is a prompt list, not a deliverable; the output is prioritized mitigations with tests.
- Host hardening cannot compensate for an app that trusts client input; fix the app too.
- Disabling password SSH before a working key and break-glass path locks you out; test first.
- CIS benchmarks are baselines; blindly applying every rule can break the workload, so document exceptions.
- `privileged: true`, hostPath, hostNetwork or a mounted docker socket cancel container isolation.
- Base64 Kubernetes Secrets are not encrypted; enable encryption at rest and RBAC.
- Logs that record passwords, tokens or full PII become a second breach; redact at the logger.
- Alerts nobody owns are noise; every alert needs an owner, threshold and runbook.
- Clock skew breaks correlation; sync time with chrony or systemd-timesyncd.

## Verification

`scripts/hardening_audit.py` exits 0 or reports only accepted exceptions; the threat model names every trust boundary and each threat has a mitigation, owner and test; a synthetic failed-login burst and a privilege change show up in logs and trigger their alerts.
