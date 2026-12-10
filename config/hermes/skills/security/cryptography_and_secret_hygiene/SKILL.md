---
name: cryptography_and_secret_hygiene
description: Use when checking secrets, ciphers or randomness.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Secrets, Cryptography, Randomness, Git-History]
    category: security
    requires_toolsets: [terminal, file]
---

# Cryptography and secret hygiene

Finds secrets in the tree and in git history, and judges the crypto primitives that actually
matter: password hashing, randomness, modes, IVs, comparisons. Reports rotation as the fix for
leaks, not deletion from the latest commit.

## When to Use

- "hay secretos en el repo?", "revisa el cifrado", "esto usa bien random"
- Before making a repository public, or after a contractor leaves.
- Any code that hashes passwords, signs tokens, encrypts values, or generates ids.
- A dependency audit turned up a crypto library change.

## Prerequisites

- `scripts/secret_history.py` for tree + history scanning (stdlib, no trufflehog needed).
- The deployment's secret store story (env vars, vault, KMS) and how CI injects values.

## How to Run

```text
/cryptography-and-secret-hygiene scan the repo and its history before we open-source it
```

## Quick Reference

| Wrong | Right |
|---|---|
| `md5`/`sha1`/`sha256` for passwords | argon2id, bcrypt (cost ≥ 12), scrypt |
| `random.random()` for tokens/ids | `secrets.token_urlsafe`, `os.urandom` |
| ECB mode, static IV, reused nonce | AES-GCM with a random 96-bit nonce per message |
| `==` comparing tokens/hashes | `hmac.compare_digest` / constant-time |
| Key hardcoded or in the image | env/secret manager, rotated, scoped |
| Base64 called "encryption" | it is encoding; say so in the report |
| JWT signed with the public key | private key for RS/ES, secret for HS, pinned alg |
| Password reset token from `uuid1`/timestamp | CSPRNG, hashed at rest, single use |

## Procedure

1. **Scan the working tree and history**: `scripts/secret_history.py <repo> --history`. It
   reports `commit:path:line` with the value redacted. History hits are the ones that matter —
   deleting the file later does not un-leak it.
2. **Classify each hit**: live secret (has entropy and a provider prefix), test fixture, or
   documentation placeholder. Do not report `sk-test-123` as a leak; do report a real key in
   a test file, because it is a real key.
3. **Check where secrets land at runtime**: logs, error trackers, CI output, Docker image
   layers (`docker history`), `.env` baked into an image, frontend bundles (`search_files`
   the built JS for `apiKey`).
4. **Review password hashing with the parameters**, not the algorithm name: cost factor,
   memory, parallelism, and whether the comparison is constant-time.
5. **Review randomness at the source**: `search_files 'random\.|Math\.random|rand\(\)'` and
   check every use that produces a token, password, salt, id, or nonce.
6. **Review encryption shape**: mode, IV/nonce generation and uniqueness, key derivation
   (PBKDF2/argon2 with a salt), authentication tag checked, no padding oracle.
7. **Check key lifecycle**: rotation possible without redeploy, old keys still accepted during
   rotation, scopes minimal, no shared key across services.
8. **Write the finding as rotation + prevention**: which secret, where it leaked, what it can
   reach, rotate now, then add the scanner/secret manager. `git filter-repo` is a separate
   decision for the owner — say so, do not run it.

## Pitfalls

- **Assuming deletion fixes a leak.** Commits, forks, CI logs and packfiles keep it.
- **Entropy-only scanning** produces false positives on minified bundles and test data; report
  with confidence and let the owner confirm.
- **Base64 mistaken for encryption** in both directions (code and report).
- **Nonce reuse in AES-GCM** is catastrophic, not a style point — flag it as critical.
- **`random` seeded with time** looks random in tests and is predictable in production.
- **Secrets in `docker build` args** (`ARG`), which persist in image history.
- **Comparing hashes with `==`** in session validation: timing leak.
- **Rotating the key but not invalidating existing sessions/tokens**; the leaked token still
  works until expiry.

## Verification

```text
python3 <skill_dir>/scripts/secret_history.py <repo> --history --json | jq '[.findings[] | {commit, path, kind}] | length'
```

Every hit is classified (live / fixture / placeholder) with a reason, and every live hit has a
rotation step in the report — not a `git rm`.
