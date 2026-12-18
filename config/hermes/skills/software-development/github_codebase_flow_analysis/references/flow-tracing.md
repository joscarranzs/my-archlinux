# Flow tracing recipes

## Entry point discovery by stack

| Stack | Where to look |
| --- | --- |
| Python web (Flask/FastAPI/Django) | app factory/main, `@app.route`, `@router.get`, `urls.py`, ASGI/WSGI config |
| Python CLI | `[project.scripts]`, `__main__.py`, argparse/click/typer commands |
| Node/TS (Express/Nest/Next) | `server.ts`/`index.ts`, route files, `app.get/post`, file-based routes, middleware |
| Go | `cmd/*/main.go`, `http.HandleFunc`, router registration |
| Java/Kotlin | main class, `@RestController`, `@RequestMapping`, `@Scheduled` |
| Ruby/Rails | `config/routes.rb`, controllers, jobs |
| Queues/cron/webhooks | consumers, scheduler config, `.github/workflows` `schedule`/`workflow_dispatch`, webhook handlers |

Use `search_files` for the registration pattern, then `read_file` the router/config to enumerate real endpoints rather than guessing.

## Local tracing

- Find definitions first: `search_files` for `def <name>`, `class <Name>`, `function <name>`, `struct <name>`, `interface <Name>`.
- Read the definition and every caller: search the symbol import path or call name across the tree.
- Record per hop: `path:line symbol` → inputs → outputs → side effects.
- Middleware, decorators, DI wiring, plugin lists and callbacks are hops; search their registration sites and config.
- Async: producers and consumers (queues, threads, tasks, promises, goroutines, webhooks); follow both ends.
- Data boundaries: schemas/validators, DB session/transaction, cache, HTTP clients; where exceptions are mapped to responses.
- External services: config/env files for URLs, timeouts, retries; note which env vars gate behaviour.

## History correlation

```bash
git log --oneline -12 -- <path>
git log -S '<symbol>' --oneline
git log -G '<regex>' --oneline
git blame -L <start>,<end> <file>
gh pr list --state merged --limit 20 --json number,title,mergedAt
gh pr view <n> --json title,body,files,commits,mergedAt
gh pr diff <n> --name-only
gh api repos/{owner}/{repo}/commits?path=<path>&per_page=10 --jq '.[] | "\(.sha[0:7]) \(.commit.message)"'
```

- Build a timeline: which PR introduced the path, which later reshaped or bypassed it (feature flag, deprecated leg).
- Cite `PR #n` and short SHAs in the trace; read changed files, not only titles.
- Renames: `git log --follow --oneline -- <path>` keeps history through moves.

## Remote-only reading

```bash
gh repo clone <owner>/<repo>
gh api -H 'Accept: application/vnd.github.raw' repos/{owner}/{repo}/contents/<path>
gh search code '<symbol>' --repo <owner>/<repo> --json path,url
gh pr view <n> -R <owner>/<repo> --json files
```

- Raw content comes back as the file text; a clone is preferred once more than a few files are needed.
- `gh search code` is the legacy engine (no regex); use it to get candidate paths.

## Validation

- Every hop points to a `file:line` that was read in this session.
- The trace ends at a named effect (response, row written, message emitted, file created).
- If the project runs locally, one read-only smoke command or existing test may confirm the entry; no production code edits for tracing.
- Unknowns are listed with the missing evidence needed.
