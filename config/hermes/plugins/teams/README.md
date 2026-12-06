# teams

Five roles, one model and one toolset each. Manual: nothing runs until you type
`/teams run`.

```
/teams init            create or update the four worker profiles
/teams init verify     same, then one real minimum call per role (costs tokens)
/teams status          model and toolset actually configured per role
/teams run <goal>      start the pipeline in the current directory
/teams log             what the last run did, and what it cost
/teams roles           the roster
```

`init` writes the model into the profile config; it cannot know whether the plan
includes that model. `kimi-k2.7-code` is listed by the provider and still answers
HTTP 400 "isn't included in OpenCode Go" — which surfaces three steps into a run
as "the writer failed". `init verify` pays ~15K tokens per role to rule that out
before it costs a pipeline.

## Why profiles instead of delegate_task

`delegate_task` pins one `delegation.model` for every child, so five roles would
be five copies of the same brain — which is the orchestration that gets built
and never used. A Hermes profile carries its own `config.yaml`, so a role can
have a different model, a different toolset and a different terminal policy.
That is the only way the separation is real rather than a prompt asking nicely.

| Role | Model | Toolset | Cannot |
|---|---|---|---|
| `analyst` | `qwen4-max` | web, file, skills, vision | write product code, run commands |
| `writer` | `kimi-k3.1-pro` | file, search, skills | run commands |
| `executor` | `mimo-v2.6-flash` | terminal | edit code |
| `documenter` | `minimax-m4` | file, skills | touch anything but docs |
| leader | this session | everything | — |

## The pipeline

```
analyst ──spec──▶ writer ──files──▶ executor ──verdict──▶ documenter
                       ▲                  │
                       └── analyst-fix ◀──┘   (only on FAIL, bounded)
```

Every stage answers with one JSON object, and that object is the handoff to the
next stage. Prose handoffs degrade into reinterpretation by the third hop; JSON
fails loudly instead.

Each role runs as `hermes -p <role> --in <workdir> chat -Q --format stream-json`,
so the plugin reads the real token counts and duration per step instead of
guessing. They land in `<HERMES_HOME>/teams/<slug>/<timestamp>/`.

## `/teams run` does not block

A run takes minutes. The command starts a background thread and returns at once;
`/teams log` follows it. The thread dies if the gateway process exits, so a run
is not a durable job — use the Kanban dispatcher for that.

## Cost control

- `team.max_fix_rounds` (default 2): write/run cycles before the build is
  reported as failing.
- `team.step_timeout` (default 900s): a hung role is abandoned, not waited on.

`/teams log` shows the input and output tokens each run consumed, so a project's
bill is a number, not a feeling.

## Verified

- 16 unit tests over the JSON extraction, the role contracts and the pipeline
  with a faked `call_role` (no tokens spent).
- One real end-to-end run on a throwaway project: four roles, one file written,
  test executed, README produced.
