---
name: <lowercase-hyphenated, max 64 chars>
description: <one sentence, max 60 chars, ends with a period, no marketing words>
version: 1.0.0
author: Hermes
license: MIT
platforms: [linux]          # only when the skill uses OS-bound primitives
metadata:
  hermes:
    tags: [Relevant, Capitalized]
    category: <category>
    requires_toolsets: [terminal, files]
---

# <Human Title>

<2-3 sentences: what it does, what it does NOT do, dependency stance (e.g. "stdlib only").>

## When to Use

- <concrete trigger phrase the user would actually say>
- <situation, not a category>

## Prerequisites

- <env var names, install steps, credentials — names only, never values>

## How to Run

```text
/<skill-name> <the instruction the user types alongside it>
```

## Quick Reference

| Need | Command / call |
|---|---|
| <verb> | `<exact command>` |

## Procedure

1. **<Step name>.** <copy-paste-exact command or Hermes tool call>
2. **<Step name>.** <...>

## Pitfalls

- **<what looks broken but isn't>** — <why, and what to do instead>.

## Verification

```text
<one command or check that proves the procedure worked>
```

<What a pass looks like.>
