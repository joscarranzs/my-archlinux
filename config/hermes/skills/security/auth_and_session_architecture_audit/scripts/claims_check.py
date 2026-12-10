#!/usr/bin/env python3
"""Decode a JWT without verifying it and flag the claims that must be enforced.

Usage: python3 claims_check.py --token <jwt> [--json]
       python3 claims_check.py --token-file path

The point is not verification (a real check needs the key) but which claims exist, which
are dangerous, and what the code must enforce. Exit codes: 0 clean, 1 dangerous flags,
2 malformed token. Stdlib only; never prints the signature.
"""

import argparse
import base64
import json
import sys
import time

DANGEROUS_ALGS = {"none", "HS256"}


def b64(part: str):
    padding = "=" * (-len(part) % 4)
    return json.loads(base64.urlsafe_b64decode(part + padding))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--token")
    ap.add_argument("--token-file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    raw = args.token
    if not raw and args.token_file:
        raw = open(args.token_file, encoding="utf-8").read().strip()
    if not raw:
        print("usage: claims_check.py --token <jwt>", file=sys.stderr)
        return 2

    parts = raw.strip().split(".")
    if len(parts) != 3:
        print(f"FAIL  not a JWT: {len(parts)} segments", file=sys.stderr)
        return 2
    try:
        header, claims = b64(parts[0]), b64(parts[1])
    except Exception as exc:
        print(f"FAIL  cannot decode token: {exc}", file=sys.stderr)
        return 2

    flags = []
    alg = str(header.get("alg", ""))
    if alg.lower() == "none":
        flags.append("alg=none: the token is unsigned")
    elif alg.upper() == "HS256":
        flags.append("alg=HS256: verify the secret is not a public key (algorithm confusion)")
    if not header.get("typ"):
        flags.append("no typ header (informational)")
    if "kid" in header and any(c in str(header["kid"]) for c in "/.\\"):
        flags.append(f"kid={header['kid']!r} contains path characters: check the key loader")
    for remote in ("jku", "x5u"):
        if remote in header:
            flags.append(f"{remote}={header[remote]!r}: remote key source, must be allowlisted")

    now = int(time.time())
    if "exp" not in claims:
        flags.append("no exp claim: the token never expires")
    else:
        try:
            ttl = int(claims["exp"]) - now
            if ttl > 86400 * 30:
                flags.append(f"exp is {ttl // 86400} days out: long-lived access token")
            elif ttl < 0:
                flags.append("exp already passed (expired token)")
        except (TypeError, ValueError):
            flags.append("exp is not a number")
    for claim in ("aud", "iss"):
        if claim not in claims:
            flags.append(f"no {claim} claim: cannot bind the token to a service/issuer")
    for claim, value in claims.items():
        if claim.lower() in {"admin", "is_admin", "isadmin", "role", "roles"} and value:
            flags.append(f"authorization claim present: {claim}={value!r} (must be checked server-side)")

    report = {"header": header, "claims": claims, "flags": flags}
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print("header", json.dumps(header, default=str))
        print("claims", json.dumps(claims, indent=2, default=str))
        if flags:
            print("flags")
            for flag in flags:
                print(f"  - {flag}")
        else:
            print("no dangerous claim shape detected")
    return 1 if any("alg=" in f or "no exp" in f or "kid=" in f or "already passed" in f for f in flags) else 0


if __name__ == "__main__":
    raise SystemExit(main())
