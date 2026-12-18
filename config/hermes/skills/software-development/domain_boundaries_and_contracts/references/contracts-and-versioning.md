# Contracts, schemas and versioning

Strict, versioned contracts at every module border. Sources: OpenAPI and JSON Schema, Pact contract-testing docs, Confluent Schema Registry compatibility rules, Protobuf language guide, Fowler on Tolerant Reader.

## The three contract kinds

| Kind | Form | Example | Versioned by |
| --- | --- | --- | --- |
| Public API | OpenAPI for HTTP, Protobuf/gRPC, typed IDL | REST endpoints of a module | API major version or additive-only policy |
| Message or event | JSON Schema, Avro, Protobuf in a schema registry | `OrderPlaced` event | Registry subject plus compatibility mode |
| Shared module API | Exported types and interfaces | `billing.public.InvoicePort` | Semver of the package |

A contract states inputs, outputs, error shape and compatibility promises. Anything not in the contract is free to change without notice.

## Schema rules

- Wire contracts live in a schema file owned by the providing module and are validated in CI.
- HTTP APIs use OpenAPI 3.1 (aligned with JSON Schema 2020-12) or an equivalent typed IDL; request and response schemas are explicit, not inferred from code annotations alone.
- Events are named in the past tense (`OrderPlaced`), carry an id, a timestamp, a schema version and a correlation id, and never embed foreign internal models.
- No contract field carries a database identifier that is not public, a stack trace or PII.
- One reader module per payload: a single place parses and validates messages from the outside; the rest of the code receives domain types.

## Compatibility modes

| Mode | Guarantee | Typical use |
| --- | --- | --- |
| Backward | Consumers with the new schema can read data written with the old schema | Default in Confluent Schema Registry |
| Forward | Consumers with the old schema can read data written with the new schema | Rolling upgrades of producers first |
| Full | Both backward and forward compatible | Shared topics where either side may deploy first |
| Transitive | Checked against all previous versions, not just the last | Long-lived registries |

Field-change rules (Avro/Protobuf, per the Confluent compatibility table):

| Change | Backward | Forward | Full |
| --- | --- | --- | --- |
| Add optional field | yes | yes | yes |
| Remove optional field | yes | yes | yes |
| Add required field | no | yes | no |
| Remove required field | yes | no | no |
| Add union/oneof variant | yes | no | no |
| Remove union/oneof variant | no | yes | no |
| Widen scalar type | yes | no | no |
| Narrow scalar type | no | yes | no |

- JSON Schema compatibility depends on the content model: open schemas (`additionalProperties: true` or omitted) and closed ones (`false`) behave differently under strict policies, so state which one a schema is.
- Protobuf: never change or reuse field numbers; reserve removed numbers with `reserved`. Renumbering is delete + add.
- Avro: default values and unions decide whether fields are optional; define defaults on every new field.
- An enum gains values safely only if consumers treat unknown values as a fallback; otherwise version the enum.

## Evolving without breaking

1. Add, don't change: new optional fields with defaults; never rename, retype or repurpose an existing field.
2. If a breaking change is unavoidable, add a new endpoint, event type or schema version beside the old one and run both for a deprecation window.
3. REST: keep one major version in the URI (`/v1`) or via a header, ship additive changes inside it, and publish deprecation only with a dated sunset header and migration notes.
4. Messages: bump the registry subject version, set a compatibility policy, and verify consumers before the producer deploys.
5. Delete old shapes only in a major version, after usage metrics show no callers.

## Consumer-driven contracts and testing

- A schema says what is *possible*; a contract test says what the consumer actually *relies on*. Pact captures concrete request/response examples from consumer tests, publishes them, and the provider replays them in its own CI; a deployment gate (`can-i-deploy`) blocks incompatible pairs.
- "Provider contract testing" (validating the provider against its own OpenAPI document) only proves the provider matches its spec; it does not prove any consumer calls it correctly.
- Keep contract tests on the messages that cross module or service borders, not on every internal function.
- Validate both ends of each message at runtime: strict inbound schema validation, then tolerant reading of extra fields downstream.

## Tolerant reader

- Read only the fields you need; ignore everything else, and avoid fixed positional or structural paths.
- Keep a single reader/DTO for each payload so a provider change touches one place.
- Tolerant does not mean unvalidated: inbound trust boundaries get strict schema validation first; tolerant reading governs future additive fields.
- Pair tolerant readers with the consumer's tests sent to the provider, so the provider knows which parts are actually read.

## Idempotency and delivery

- Assume at-least-once delivery on queues and retries on HTTP: every state-changing command accepts an idempotency key or a natural dedup key.
- Events are immutable facts; corrections are new events, never edits in place.
- Ordering is only guaranteed per partition/key; consumers must tolerate out-of-order arrival or compare versions/timestamps.

## CI gates

- Schema diff plus compatibility check (backward/forward/full) where a registry is used.
- Contract verification on the provider side; `can-i-deploy` style gate before release.
- A test that fails when a required field disappears or changes type.
- Contract artifacts versioned alongside the code that owns them.

## Sources

- Pact docs: https://docs.pact.io/
- Confluent schema evolution and compatibility: https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html
- Protobuf proto3 language guide: https://protobuf.dev/programming-guides/proto3/#updating
- Tolerant Reader: https://martinfowler.com/bliki/TolerantReader.html
- RFC 9457 Problem Details: https://www.rfc-editor.org/rfc/rfc9457.html
