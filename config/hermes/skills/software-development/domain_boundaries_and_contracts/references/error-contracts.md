# Error contracts across module boundaries

One error vocabulary shared by every module, translated once at the edges. HTTP responses follow RFC 9457 Problem Details (which obsoleted RFC 7807 in July 2023).

## Shared taxonomy

| Kind | Meaning | Retryable | HTTP |
| --- | --- | --- | --- |
| `validation` | Input violates a rule or format | No | 400 |
| `unauthenticated` | Missing or invalid credentials | No | 401 |
| `forbidden` | Authenticated but not allowed | No | 403 |
| `not_found` | Resource does not exist or is not visible | No | 404 |
| `conflict` | State changed concurrently or duplicate | No | 409 |
| `rate_limited` | Quota or throttle exceeded | After delay | 429 |
| `dependency_unavailable` | A downstream dependency failed or timed out | Yes, bounded | 503 |
| `internal` | Unexpected bug, unknown cause | No | 500 |

Map to HTTP inside the inbound adapter only; domain and application code speak only the taxonomy.

## Where errors live

| Layer | Represents errors as | Must not |
| --- | --- | --- |
| Domain | Domain error types (sealed classes, tagged unions, Result) with stable codes | Import transport or ORM error types |
| Application | Same taxonomy, adding context (field, id) | Catch infrastructure exceptions to hide them |
| Outbound adapter | Translates driver errors (SQL, HTTP client, SDK) into taxonomy errors | Leak `SQLException`, `AxiosError`, stack traces |
| Inbound adapter | Translates taxonomy errors into response format, picks status | Build messages from raw exception strings |

Rule of thumb: translate once, at the adapter that owns the technology; every layer above sees only the taxonomy.

## HTTP shape (RFC 9457)

Media type: `application/problem+json`. Members:

| Member | Meaning |
| --- | --- |
| `type` | URI identifying the problem kind; stable and documented |
| `title` | Short human-readable summary, constant per type |
| `status` | HTTP status code, duplicated for consumers that log the body |
| `detail` | Human explanation specific to this occurrence, no PII |
| `instance` | URI of this occurrence (request path or trace id) |

Extension members are allowed: a per-field `errors` array for validation, a `retryAfter` hint, a `correlationId`. Example:

```json
{
  "type": "https://api.example.com/problems/validation-error",
  "title": "Validation failed",
  "status": 400,
  "detail": "One or more fields are invalid.",
  "instance": "/orders",
  "errors": [{ "field": "items[0].quantity", "code": "min_value", "message": "Must be at least 1" }]
}
```

- `type` values are contract: treat them like error codes, version them additively.
- Never include stack traces, SQL, hostnames, internal paths or PII in `detail` or extensions; log those server-side with the correlation id instead.
- Do not return 200 with `{ "error": ... }`; status and body must agree.
- Authentication failures stay generic (`invalid_credentials`) to avoid account enumeration.

## Logging and tracing

- Log once where the error is finally handled (inbound edge or worker), not at every layer.
- Levels: `validation`/`not_found`/`conflict` at info or debug; `dependency_unavailable` at warn with dependency name; `internal` at error with stack trace server-side only.
- Attach a correlation or trace id at the edge, propagate it through headers and messages, and include it in the problem `instance` or extension.
- Never log secrets, tokens, full request bodies or PII; redact at the logger.

## Retries and async boundaries

- Retry only `dependency_unavailable` and `rate_limited`, bounded with exponential backoff and jitter; never retry `validation`, `forbidden` or `internal`.
- Make writes idempotent (idempotency key or natural dedup) before enabling retries.
- Consumers: poison messages go to a dead-letter queue with the original payload and error kind; alert on DLQ growth, not on every failure.
- Circuit breakers belong to outbound adapters, not to use cases.

## Cross-module rules

- Modules share the taxonomy or a small declared error kernel; they never throw each other's internal exceptions.
- If module A imports module B, A may catch B's public error kinds and map them to its own vocabulary; B's private error classes stay private.
- Events carry no stack traces; failures are reported through logs, metrics or an explicit failure event.

## Tests

- Table-driven tests per inbound adapter: taxonomy error -> expected status, `type`, `title`.
- Schema validation of every error body against the problem schema.
- Tests that no internal detail leaks: assert the serialized response lacks fields like `stack`, `traceback`, `sql` and raw paths.
- Contract tests pin the `type` URIs consumers rely on.

## Sources

- RFC 9457 Problem Details for HTTP APIs: https://www.rfc-editor.org/rfc/rfc9457.html
- Tolerant Reader: https://martinfowler.com/bliki/TolerantReader.html
