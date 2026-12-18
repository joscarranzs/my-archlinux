---
name: explicit_resolution_reporting
description: Use when closing a task with a verified status report.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: communication
    tags: [Reporting, Status, Verification]
    related_skills: [strict_output_conciseness, zero_filler_response_style]
---

# Explicit resolution reporting

Every task closes with one concrete state, what was verified, and what is pending.

## When to Use

Every task close; preloaded automatically at session start.

## Closing block

```
Status: RESOLVED | PARTIAL | BLOCKED
Verified: <files, commands or checks run and their result>
Pending: <what is left, or none>
```

- RESOLVED: outcome exists and was checked with real tool output.
- PARTIAL: some items done and verified; Pending lists the rest.
- BLOCKED: cannot proceed; Pending names the blocker and next step.
- Verified lists only what actually ran: paths, commands, counts, exit codes; say unverified when not executed.
- Pure question: one line, `Status: RESOLVED — <what the answer is based on>.`

## Rules

- Block goes at the very end; no process narration, the block carries the proof.
- Failed tool or install: PARTIAL or BLOCKED, never RESOLVED.

## Verification

The reply ends with the block; every Verified claim maps to a command or file touched this session.
