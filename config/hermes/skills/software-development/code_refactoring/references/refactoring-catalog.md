# Refactoring catalog reference

Source: Martin Fowler, refactoring.com/catalog (Refactoring, 2nd edition). The site's definition: a change to the internal structure of software that makes it easier to understand and cheaper to modify without changing its observable behaviour.

Refactoring is not a synonym for cleaning up code and not a place to add features: each step is a small behaviour-preserving transformation and the system stays working after every step.

## Mechanics for the common refactorings

| Refactoring (catalog name) | When | Safe mechanics |
| --- | --- | --- |
| Rename Variable / Function / Class | name does not say what it holds or does | change declaration and every reference together; use the language server or type checker, then tests |
| Extract Function | block needs a comment or does several things | create a function named by intent, move the fragment, pass needed locals as parameters, call it, run tests |
| Inline Function | a wrapper adds no meaning | replace calls with the body, delete the wrapper, tests |
| Introduce Parameter Object | the same group of parameters travels together | create the object or record, replace parameters, tests |
| Replace Nested Conditional with Guard Clauses | deep nesting hides the common path | invert conditions into early returns one at a time, tests |
| Replace Magic Literal | unexplained number or string | name it near configuration, replace occurrences, tests |
| Move Function | function sits in the wrong module or layer | move it with its helpers, update imports, tests |
| Change Function Declaration | signature must change | add the new name or parameter with a default, migrate callers, remove the old path, tests |
| Remove Dead Code | nothing references it | confirm with the type checker and a search, delete, tests |

Each step ends with green tests and its own commit; a green commit can be reverted alone.

## Legacy code without tests

- Characterization tests (Feathers) pin current behaviour — including bugs you must not change — before any edit: same inputs, captured outputs (golden files) where assertions are hard.
- A seam is a place where a dependency can be substituted without editing the caller: pass the function or object in, wrap peripheral I/O, then fake it in tests.
- Break dependencies first (introduce seams) with tests after each move; then extract functions.
- Prefer small enumerated steps over a big rewrite; a rewrite changes behaviour by definition.

## When to stop

- Stop when the named goal is met and tests pass; unrelated smells go into the report, not into the same diff.
- If a step needs a behaviour change to stay green, the step was too big or the behaviour was not pinned: undo and split.
- Commit messages follow Conventional Commits (`refactor(scope): ...`); no behaviour change means tests and linters pass with no snapshot churn.
