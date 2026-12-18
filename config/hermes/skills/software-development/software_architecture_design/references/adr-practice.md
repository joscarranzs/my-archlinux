# Architecture Decision Records in practice

Source: Michael Nygard's 2011 post "Documenting Architecture Decisions" (the format and rules below), with the ADR organisation's guidance on templates and statuses.

## Format (Nygard)

| Section | Content |
| --- | --- |
| Title | Short noun phrase, numbered: "ADR 7: Database per module" |
| Status | proposed, accepted, deprecated or superseded (with a link to the replacement) |
| Context | The forces at play: technological, political, social, project-local; value-neutral facts, including tensions |
| Decision | The response in full sentences, active voice: "We will ..." |
| Consequences | The resulting context: positive, negative and neutral outcomes |

The document runs one to two pages. Write it as a conversation with a future developer; bullets are fine visually but each point should still be a complete thought.

## Rules

- One decision per ADR. If a record needs "and" in its decision sentence, split it.
- Number sequentially and monotonically; never reuse a number.
- Store them in the repo, e.g. `docs/adr/NNNN-short-title.md` or `doc/arch/adr-NNN.md`, in Markdown.
- If a decision changes, keep the old record, mark it superseded or deprecated, and link the replacement. Reversal history is the point.
- Consequences of one ADR become the context of later ones; link both directions where useful.

## When to write one

Write an ADR for decisions that affect structure, non-functional characteristics, dependencies, interfaces or construction techniques. Typical triggers:

- Choosing the architectural style or how modules are split.
- Adopting or replacing a database, message broker, framework or major library.
- Defining an API or event contract strategy or versioning policy.
- Security, authentication and data residency choices.
- A cross-cutting pattern (error handling, transactions, caching) that binds new work.

Not worth an ADR: naming conventions, local code style, reversible small library picks that no one will ask about later.

## Lighter variants

- MADR: Nygard plus "Considered Options" and "Decision Drivers"; fine when options need to be compared in the record.
- Y-statement: one sentence in the form "In the context of X, facing Y, we decided Z, to achieve W, accepting V." Useful as the abstract inside a full ADR.

## Reviewing an ADR

1. Context names forces with evidence (numbers, constraints), not adjectives.
2. Decision is unambiguous and in active voice.
3. Consequences list at least one real cost, risk or follow-up; "none" is a smell.
4. Status reflects reality; superseded records point to the successor.
5. Alternatives considered are brief if kept, and include why they lost.

## Decision log hygiene

The ADR set is the project's decision log. Read it during onboarding and before proposing reversals. A quarterly skim removes stale proposed records and catches accepted decisions whose context has expired.

## Sources

- Documenting Architecture Decisions (Nygard, 2011): https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions
- Architectural Decision Records hub: https://adr.github.io/
