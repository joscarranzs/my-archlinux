---
name: appsec_finding_and_cwe_reporting
description: Use when writing a finding with CWE, CVSS and a PoC.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Reporting, CWE, CVSS, Findings]
    category: security
    requires_toolsets: [terminal, file]
---

# AppSec finding and CWE reporting

Writes the finding the way a security team consumes it: title, CWE, CVSS vector and score,
exact location, PoC, impact, remediation, references. Machine-checkable, so the score matches
the vector and no field is invented.

## When to Use

- "escribe el reporte", "documenta el hallazgo", "clasifícalo con CWE/CVSS"
- At the end of any audit, one section per confirmed finding.
- Before handing results to a client, a bug bounty, or an engineering ticket.
- A finding needs a severity a non-security reader can act on.

## Prerequisites

- Confirmed findings with evidence (PoC output, `file:line`), not suspicions.
- `scripts/cvss.py` to compute the score from the vector and refuse an inconsistent pair.

## How to Run

```text
/appsec-finding-and-cwe-reporting write up the traversal finding with CVSS and CWE
```

## Quick Reference

| Class | CWE | Typical vector |
|---|---|---|
| SQL injection | CWE-89 | `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N` |
| Command injection | CWE-78 | `AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H` |
| Path traversal | CWE-22 | `AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N` |
| SSRF | CWE-918 | `AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:N/A:N` |
| XSS (stored) | CWE-79 | `AV:N/AC:L/PR:L/UI:R/S:C/C:L/I:L/A:N` |
| IDOR/BOLA | CWE-639 | `AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N` |
| Weak password hash | CWE-916 | `AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:N/A:N` |
| Hardcoded secret | CWE-798 | `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N` |
| Race condition | CWE-362 | `AV:N/AC:H/PR:L/UI:N/S:U/C:N/I:H/A:N` |
| Missing authz | CWE-862 | `AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:N` |

## Procedure

1. **Title = impact + location**, not the class alone: "Path traversal in `GET /files` reads
   arbitrary files". A reader must understand it without the body.
2. **Pick the CWE from the root cause**, not the symptom. An ORM `.raw()` with a formatted
   string is CWE-89 (injection), not CWE-20 (validation) — and cite the specific variant when
   it exists (CWE-89 vs CWE-564 SQLi in Hibernate).
3. **Build the CVSS vector honestly**: `AV` (network vs local), `AC` (does it need a race or a
   special config), `PR` (none/low/high), `UI` (does the victim act), `S` (does it cross a
   security boundary), `C/I/A`. Then let the script compute the score; if you typed a score,
   the script is the source of truth.
4. **State the exact location**: `path/to/file.py:123` plus the function. One location per
   finding; if there are several, they are several findings.
5. **Include the reproduction** verbatim: request, payload, observed output, environment. Redact
   tokens but keep the shape.
6. **Impact in business terms** in two sentences: what data, whose, and what an attacker gains.
   "An attacker reads any tenant's invoices, including pricing" beats "confidentiality impact".
7. **Remediation as a concrete change**, with the control named and a test to add; estimate
   (S/M/L) and note if it is a breaking change.
8. **References**: CWE page, the framework's own guidance, the CVE if one exists. No blog links
   as the primary source.
9. **Validate the report mechanically** with the script; it rejects a CVSS score that does not
   match the vector, a missing CWE, or a finding without a location.

## Pitfalls

- **CVSS inflation.** Scoring everything 9.8 makes the real 9.8 invisible. `AC:H` and `PR:L` are
  how you tell the difference.
- **CWE by keyword.** "It is injection because it says execute" — check the data flow.
- **No reproduction.** A finding nobody can reproduce gets closed as "cannot reproduce".
- **One finding per symptom** instead of per root cause: five rejects, one ticket.
- **Remediation as "sanitise input"** with no code-level change and no test.
- **Score without vector**, or a vector pasted from a template that does not match the impact.
- **Redacting so much that the PoC no longer reproduces.**
- **Mixing severity with priority**: severity is technical, priority is business. Label both
  or neither.

## Verification

```text
python3 <skill_dir>/scripts/cvss.py --vector 'CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N' --json
```

The script prints the base score and severity; the report's stated score matches it, the CWE is
present, the location has a line number, and the PoC is copy-pasteable.
