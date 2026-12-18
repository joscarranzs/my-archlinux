---
name: supply_chain_and_secrets_security
description: Use when auditing dependencies, builds and secrets.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: security
    tags: [Security, Supply Chain, SLSA, Secrets, SBOM]
    related_skills: [secure_coding_and_appsec, threat_modeling_and_hardening]
---

# Supply chain and secrets security

Audits dependencies and build inputs, pins installs and artifacts reproducibly, and keeps keys, tokens and credentials out of source, logs and images. App-level hardening lives in `secure_coding_and_appsec`; authentication in `auth_and_access_control`.

## When to Use

- "audit dependencies", "CVE in a package", "pin versions", "lockfile", "SBOM"
- "secrets in repo", "leaked API key", "rotate credentials", "image contains secrets"
- "supply chain", "SLSA", "provenance", "sign the build"

Don't use for: runtime auth or session design (`auth_and_access_control`); host and cluster hardening beyond image hygiene (`threat_modeling_and_hardening`).

## Prerequisites

Repo with lockfiles; per-ecosystem tools (npm/pnpm/yarn, pip/uv/poetry, cargo, go, bundler); optional OSV-Scanner, gitleaks or trufflehog, Syft, Trivy, cosign, cloud OIDC. Python 3 stdlib for `scripts/secrets_scan.py`.

## How to Run

```
python3 scripts/secrets_scan.py .
```

Copy the CI and pre-commit blocks from `templates/ci-and-tooling.md` and make them required checks.

## Quick Reference

| Topic | Covers | File |
| --- | --- | --- |
| Dependencies and lockfiles | frozen installs, pinning, SCA, SBOM, update policy, triage | `references/dependencies-and-lockfiles.md` |
| Builds and provenance | SLSA levels, signing, CI hardening, OIDC | `references/build-and-provenance.md` |
| Secrets | leak sources, scanning, rotation, storage, image hygiene | `references/secrets-management.md` |
| Tooling | pre-commit, CI workflow, digest pinning, SBOM, cosign | `templates/ci-and-tooling.md` |
| Working-tree scan | provider tokens, private keys, generic assignments, URL creds | `scripts/secrets_scan.py` |

## Procedure

1. Inventory dependency sources (lockfiles, base images, CI actions, OS packages) and who can publish or change them. Done when each source has an owner and an update path.
2. Commit lockfiles for every ecosystem and install frozen: `npm ci`, `pnpm install --frozen-lockfile`, `yarn install --immutable`, `uv sync --frozen` or `pip install --require-hashes`, `cargo build --locked`, `go mod verify`; pin base images and CI actions by digest or commit SHA. Per `references/dependencies-and-lockfiles.md`.
3. Run SCA on every PR and daily: OSV-Scanner or ecosystem auditors (`npm audit`, `pip-audit`, `govulncheck`, `cargo audit`) plus Dependabot or Renovate; triage by reachability and exploitability, not CVSS alone; set patch SLAs (critical 7 days, high 30). Generate a CycloneDX or SPDX SBOM per release and store it with the artifact.
4. Harden builds: least-privilege workflow permissions, no long-lived cloud keys (OIDC federation), no `pull_request_target` with secrets, install scripts disabled where possible, protected branches and signed commits; sign artifacts and provenance (SLSA build levels, Sigstore cosign, in-toto). Per `references/build-and-provenance.md`.
5. Keep secrets out of source and history: ignore env files, run gitleaks or detect-secrets as a pre-commit hook, enable CI secret scanning with push protection. If a secret leaked, treat it as compromised: revoke and rotate first, then clean history. Per `references/secrets-management.md`.
6. Store secrets in a manager (Vault, cloud secret manager, SOPS+age) with least-privilege access and rotation; inject at runtime through env or mounted files; never bake into images (`ENV`/`ARG` persist in `docker history`), never log them, and scan images with Trivy or Grype secret rules.
7. Run `scripts/secrets_scan.py .` and the dependency audit; fail CI on new findings and track exceptions with an expiry date.

## Pitfalls

- `npm install` can rewrite the lockfile and resolve new versions; CI must run `npm ci`.
- Version ranges (`^`, `~`, `*`) without a lockfile make builds non-reproducible.
- Base images and actions pinned by tag (`:latest`, `@v4`) can move under you; pin digests and commit SHAs.
- Transitive dependencies are most of the tree; auditing direct dependencies only misses the risk.
- A scanner hit is not automatically exploitable; check reachability, but never ignore critical findings silently.
- An SBOM that is generated and discarded is paperwork; attach it to the release.
- Deleting a leaked secret from the latest commit leaves it in git history, forks, caches and build logs: revoke it.
- Docker `ARG` and `ENV` values persist in image layers and `docker history`; use BuildKit `--secret` mounts.
- `curl | sh` installers and unpinned GitHub Actions are arbitrary code execution in CI.
- Long-lived cloud keys in CI outlive the people who created them; use OIDC short-lived tokens.
- Private package names without scope and registry configuration invite dependency confusion.
- Disabling install scripts globally is not free; some packages need them, so allowlist after review.

## Verification

`scripts/secrets_scan.py .` exits 0 on the tree and on the staged diff, frozen installs succeed with no lockfile drift, CI shows SCA, secret scanning, SBOM generation and signature verification steps, and an image scan plus `docker history` show no secret material.
