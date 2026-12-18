# Dependencies, lockfiles and reproducible installs

Pinning, auditing and updating the third-party code a project ships. Sources: OWASP Top 10:2025 A03 Software Supply Chain Failures and A08 Software or Data Integrity Failures; OSV; OpenSSF Scorecard; SLSA v1.1.

## Lockfiles and frozen installs per ecosystem

| Ecosystem | Lockfile | Frozen install | Audit / SCA |
| --- | --- | --- | --- |
| npm | `package-lock.json` | `npm ci` | `npm audit --omit=dev` |
| pnpm | `pnpm-lock.yaml` | `pnpm install --frozen-lockfile` | `pnpm audit` |
| yarn (berry) | `yarn.lock` | `yarn install --immutable` | `yarn npm audit` |
| Python pip | `requirements.txt` with hashes | `pip install --require-hashes -r requirements.txt` | `pip-audit` |
| Python uv | `uv.lock` | `uv sync --frozen` | `uv run pip-audit` |
| Poetry | `poetry.lock` | `poetry install --no-root` (lock verified) | `pip-audit` |
| Rust | `Cargo.lock` | `cargo build --locked` | `cargo audit` |
| Go | `go.sum` | `go mod verify`, `go mod download` | `govulncheck ./...` |
| Ruby | `Gemfile.lock` | `bundle install --frozen` | `bundle-audit check --update` |

- Commit every lockfile; never `.gitignore` them.
- CI uses the frozen command only; a lockfile change in a dependency-only PR is reviewable, a silent resolution is not.
- Pin direct versions exactly in the manifest; ranges belong in libraries, not in deployable apps.
- Python hashes: generate with `pip-compile --generate-hashes` or `uv pip compile --generate-hashes`; every transitive requirement needs a hash.

## Pinning more than packages

- Container base images: pin `image@sha256:<digest>` and rebuild on a schedule to pick up patches.
- GitHub Actions: `uses: owner/action@<full-commit-sha> # v4.2.2`; tags are mutable.
- System packages: pin versions in Dockerfiles/apt preferences or use snapshot repos; avoid `apt-get install latest` drift.
- CDN scripts: Subresource Integrity (`integrity="sha384-..."`) and `crossorigin="anonymous"`.
- Avoid `curl | sh` in Dockerfiles and CI; download, verify checksum or signature, then execute.

## SCA workflow

1. Run on every PR (changed manifests) and nightly (full tree): OSV-Scanner (`osv-scanner scan source -r .`), Trivy fs, or ecosystem auditors above.
2. Deduplicate against Dependabot/Renovate alerts; one source of truth for findings.
3. Triage by exploitability: is the vulnerable function reachable, is the input attacker-controlled, is the dependency runtime or dev-only?
4. Patch SLAs: critical 7 days, high 30, medium 90, low next cycle; exceptions need an owner and an expiry.
5. Re-scan after upgrade; verify the lockfile diff only bumps the intended package tree.

## SBOM

- Generate CycloneDX or SPDX per release (`syft dir:. -o cyclonedx-json=sbom.cdx.json` or `-o spdx-json`).
- Attach it to the release artifact or registry (OCI attestation); keep it retrievable for the support lifetime of the version.
- Include direct and transitive dependencies, container base OS packages, and versions.
- Use the SBOM to answer "are we affected by CVE-X?" without rebuilding.

## Update policy and dependency hygiene

- Automate updates with Renovate or Dependabot: grouped minor/patch PRs, separate majors, lockfile maintenance, a cooldown (minimum release age) to dodge freshly hijacked releases.
- Keep dependency count small; each package is attack surface and maintenance. Prefer the platform or an existing dependency over a new micro-package.
- Review new dependencies before adding: maintainer count, release cadence, download counts, install scripts, recent ownership change, OpenSSF Scorecard.
- Dependency confusion: scope internal packages (`@company/...`), configure the private registry per scope, and never let public registry shadow internal names.
- Typosquatting: check exact names and spellings; lockfile diff review catches surprises.
- Install scripts: use `npm ci --ignore-scripts` or `pnpm --config.ignore-scripts=true` where the project allows it, and allowlist packages that truly need scripts.
- Vendoring or private mirrors protect against registry outages and takedowns; refresh them on the same SLA.

## Sources

- OWASP Top 10:2025 A03: https://top10.owasp.org/2025/A03_2025-Software_Supply_Chain_Failures/
- OWASP Top 10:2025 A08: https://top10.owasp.org/2025/A08_2025-Software_or_Data_Integrity_Failures/
- OSV: https://osv.dev/
- OpenSSF Scorecard: https://scorecard.dev/
- SLSA v1.1: https://slsa.dev/spec/v1.1/levels
- CycloneDX: https://cyclonedx.org/
