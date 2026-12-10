---
name: source_to_sink_taint_tracking
description: Use when tracing user input to a dangerous sink.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Taint-Analysis, Injection, SSRF, XSS, AppSec]
    category: security
    requires_toolsets: [terminal, file]
---

# Source to sink taint tracking

Traces untrusted data from where it enters to where it does damage — SQL, shell, HTTP client,
filesystem path, template, deserializer — and reports each path with the sanitizer it is
missing. Semi-manual by design: a grep heuristic proposes candidates, you prove each one.

## When to Use

- "hay SQL injection?", "revisa SSRF/path traversal/XSS", "mira este endpoint de subida"
- A new string-built query, shell call, outbound fetch or file path appears in a diff.
- After `entry_point_and_trust_boundary_mapping` produced the surfaces.
- A scanner reported something and you need to know if it is reachable and exploitable.

## Prerequisites

- The entry-point map, or at least the handler in question.
- `scripts/sink_scan.py` for candidates; the language's own tooling for a second opinion
  (`bandit`, `semgrep`, `gosec` — install per project, not globally).

## How to Run

```text
/source-to-sink-taint-tracking trace the search parameter to the query builder
```

## Quick Reference

| Sink | Dangerous shape | Correct control |
|---|---|---|
| SQL | `f"... {user}"`, `% user`, `+ user` in `execute` | parameter binding; identifiers from an allowlist |
| Shell | `shell=True`, `os.system`, backticks, `exec(` | argv array, no shell; allowlist of commands |
| HTTP out | `requests.get(user_url)`, fetch of a body field | scheme+host allowlist, block link-local/metadata IPs |
| File | `open(base + user)`, `send_file(user)` | resolve, then assert it stays under a fixed root |
| Template | `render_string(user_input)` | logic-less templates; escape by context |
| HTML | `innerHTML`, `v-html`, `dangerouslySetInnerHTML` | text nodes, sanitizer with an allowlist |
| Deserialize | `pickle.loads`, `yaml.load`, `ObjectInputStream` | JSON/typed parsers; SafeLoader |
| Redirect | `redirect(request.args['next'])` | relative-path allowlist |

## Procedure

1. **Define the three sets for this stack** before scanning: sources (request, body, args,
   headers, cookies, uploads, queue, env from an untrusted producer), sinks (the table above),
   and the sanitizers the framework provides for each sink.
2. **Run `scripts/sink_scan.py <repo>`** and keep only candidates where the same statement (or
   an assignment chain) carries a source into a sink. The script labels confidence; treat
   `low` as "read it", not as "it is fine".
3. **Trace one path at a time, physically**: source line → every assignment → sink line. Quote
   the two ends. If the trace passes through a function, open that function; do not assume the
   name `sanitize_*` does the right thing.
4. **Check the control is right for the context.** HTML-escaping stops XSS in HTML, never SQL.
   `shlex.quote` is not a substitute for argv arrays. Escaping inside a JS string in a template
   is a different rule from escaping HTML.
5. **Look for second-order flows**: input stored in the DB, then used later in a report, an
   export, or another service. Those bypass every request-time filter.
6. **Check the indirect paths**: ORM `.raw()`, query builders with a string fragment, template
   includes chosen by user input, dynamic `import`, `pickle` over a socket.
7. **Confirm with a benign payload** (`non_destructive_poc_synthesis`): quote, semicolon,
   `../`, `http://169.254.169.254/`. A finding without a payload that behaves differently is
   a suspicion.
8. **Report the path**, not the line: source file:line → sink file:line → the missing control →
   the payload that proves it.

## Pitfalls

- **Scanner output as findings.** Tools flag `execute("SELECT 1")` and miss the real injection
  in a helper. Reachability is the whole job.
- **Context-free sanitizer faith.** The classic: `html.escape` protecting a SQL query.
- **Missing the ORM's escape hatches** (`.raw`, `.extra`, `whereRaw`, `$queryRawUnsafe`).
- **Parameterized values, string-built identifiers**: table/column names cannot be bound;
  they need an allowlist.
- **SSRF guards that check the hostname** but not DNS rebinding, redirects, or IPv6 forms.
- **Path traversal filtered with `..`**: bypassed with URL encoding, `....//`, absolute paths,
  or Windows separators. Resolve and compare the final path.
- **Trusting a client-side check**; the sink runs on the server.

## Verification

```text
python3 <skill_dir>/scripts/sink_scan.py <repo> --min-confidence medium
```

Every reported path has a quoted source line, a quoted sink line, the missing control named,
and a benign payload that changes the sink's behaviour (part of the PoC, not the report alone).
