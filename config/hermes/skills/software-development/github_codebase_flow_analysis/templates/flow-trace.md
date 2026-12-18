# Flow trace: <flow name>

- Trigger: <HTTP METHOD /path | CLI command | event | job>
- Entry point: `<file>:<line>` (`<symbol>`)
- Terminal effect: <response / DB write / message / file>
- Repo commit: `<sha>`

## Steps

1. `<file>:<line>` `<symbol>` — <what happens; input → output>
2. `<file>:<line>` `<symbol>` — <...>

## Call diagram

```mermaid
sequenceDiagram
  participant C as Client
  participant E as <entry module>
  participant D as <domain/service>
  participant S as <storage/external>
  C->>E: <trigger>
  E->>D: <call>
  D->>S: <effect>
  S-->>D: <result>
  D-->>E: <result>
  E-->>C: <response>
```

## Data and side effects

| Point | Data | Side effect | Error behaviour |
| --- | --- | --- | --- |
| `<file:line>` | <schema/object> | <DB/network/file/queue> | <raised/handled/response> |

## Branches and edge paths

- <condition> → `<file>:<line>` — <what changes>

## History notes

- PR #<n> (<date>) — <what it changed in this flow>; files: `<...>`
- Commit `<sha>` — <...>

## Open questions

- <unverified hop and how to confirm>
