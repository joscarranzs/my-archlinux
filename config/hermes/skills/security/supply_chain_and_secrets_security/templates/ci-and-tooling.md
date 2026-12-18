# CI, pre-commit and tooling snippets

Placeholders such as `<full-commit-sha>` and `<digest>` are intentional: pin real values before use.

## Pre-commit (gitleaks)

`.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: <tag>
    hooks:
      - id: gitleaks
```

Manual: `gitleaks git --pre-commit --staged` (staged changes) and `gitleaks git .` (history).

## GitHub Actions workflow

```yaml
name: security
on: [pull_request, push]
permissions:
  contents: read
jobs:
  supply-chain:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      id-token: write        # OIDC for cloud auth
      attestations: write    # provenance
    steps:
      - uses: actions/checkout@<full-commit-sha> # v4.x
        with:
          persist-credentials: false
      - uses: actions/setup-node@<full-commit-sha> # v4.x
        with:
          node-version: 22
      - run: npm ci
      - run: npx --yes osv-scanner@<version> scan source -r . || true   # replace with pinned action
      - run: npx --yes @cyclonedx/cyclonedx-npm --output-file sbom.cdx.json
      - uses: gitleaks/gitleaks-action@<full-commit-sha>
      - run: docker build -t app:ci .
      - run: trivy image --exit-code 1 --severity HIGH,CRITICAL --scanners vuln,secret app:ci
      - uses: actions/attest-build-provenance@<full-commit-sha>
        with:
          subject-name: ghcr.io/org/app
          subject-digest: ${{ steps.push.outputs.digest }}
```

Replace placeholder actions with the real pinned SHAs; Dependabot can keep them updated.

## Frozen installs cheat sheet

```sh
npm ci
export npm_config_ignore_scripts=true   # when the project allows it
pnpm install --frozen-lockfile
yarn install --immutable
uv sync --frozen
pip install --require-hashes -r requirements.txt
cargo build --locked
go mod verify
```

## Dockerfile: digest pin + BuildKit secret

```dockerfile
# syntax=docker/dockerfile:1.7
FROM node:22-bookworm-slim@sha256:<digest> AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=secret,id=npmrc,target=/root/.npmrc \
    npm ci --ignore-scripts
```

Build: `docker build --secret id=npmrc,src=$HOME/.npmrc .` (or `--secret id=npmrc,env=NPM_TOKEN`).

## .gitignore baseline

```
.env
.env.*
!.env.example
*.pem
*.key
*.p12
id_rsa*
```

## Local verification commands

| Check | Command |
| --- | --- |
| Secrets (tree) | `python3 scripts/secrets_scan.py .` |
| Secrets (history) | `gitleaks git .` |
| Python CVEs | `pip-audit` |
| Node CVEs | `npm audit --omit=dev` |
| Go CVEs | `govulncheck ./...` |
| Multi-ecosystem | `osv-scanner scan source -r .` |
| SBOM | `syft dir:. -o cyclonedx-json=sbom.cdx.json` |
| Image scan | `trivy image --scanners vuln,secret <image>` |
| Sign image | `cosign sign --yes <image>@sha256:<digest>` |
| Verify image | `cosign verify --certificate-identity <workflow-ref> --certificate-oidc-issuer https://token.actions.githubusercontent.com <image>@sha256:<digest>` |
| Provenance | `slsa-verifier verify-image <image>@sha256:<digest>` |
