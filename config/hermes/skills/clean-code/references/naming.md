# Naming

The name is the cheapest documentation you will ever write, and the only kind that
cannot go stale on its own.

## Rules

1. **Intention, not mechanism.** `retryWithBackoff` over `callWithSleepLoop`. The
   name says what it is for, not how it happens to work today.
2. **Pronounceable and searchable.** `elapsedTimeMs` beats `elt`. A name you cannot
   grep without a hundred false positives is a bad name.
3. **Length scales with scope.** `i` is fine in a three-line loop; a module export
   or a public API deserves a full phrase.
4. **No type encodings.** No `strName`, no `pUser`, no Hungarian notation, no
   `IUserService`, no `UserImpl`. The language already knows the type.
5. **No vague bins.** `data`, `info`, `obj`, `temp`, `result`, `value`, `handle`,
   `process`, `manage`, `util`, `helper`, `stuff` describe nothing. A domain word
   exists; find it.
6. **One concept, one word.** Pick `fetch` or `load` or `get` for a given operation
   and use it everywhere. Synonyms in a codebase imply a difference.
7. **Booleans read as assertions.** `isReady`, `hasAccess`, `canRetry`,`shouldFlush`
   — true/false falls out of the sentence. Avoid negations: `isNotEditable`
   inverted at every call site is a bug generator; prefer `isEditable`.
8. **Functions are verbs, values are nouns.** `chargeCustomer` returns `Receipt`. A
   noun function (`userData()`) hides whether it reads a field or hits the DB.
9. **The failure mode is part of the name.** `getUser` throws on missing users,
   `findUser` returns null, `requireUser` fails loudly — pick a convention, then
   never mix them silently.
10. **Units and domains in the name.** `timeoutMs`, `sizeBytes`, `priceCents`,
    `dueAt` (instant) vs `dueOn` (date). A silent unit change is a production
    incident with a friendly face.
11. **Symmetry.** `open`/`close`, `start`/`stop`, `push`/`pop`, `encode`/`decode`.
    Asymmetric pairs (`open`/`destroy`) make an API feel arbitrary.
12. **Numbers are named once.** `MAX_RETRIES`, `DEFAULT_PAGE_SIZE` — not a bare `3`
    in three files that must agree.

## Before / after

| Before | After | Why |
| --- | --- | --- |
| `d` | `elapsedDays` | unit + meaning |
| `data` | `rawCsvRows` | says the shape and the origin |
| `checkPassword()` returning bool | `passwordMatches()` | promise matches the work |
| `validatePassword()` that throws | `assertPasswordStrength()` | failure mode explicit |
| `getUser()` hitting the API | `fetchUser()` | `get` is cheap and local |
| `processOrder(order, true)` | `submitOrder(order, { notify: true })` | the `true` told nobody anything |
| `list` of maps | `usersById` | carries shape and key |
| `UserManager` | `SessionStore` | manager manages nothing; the noun is the truth |
| `handleClick()` | `openSettingsPanel()` | effect, not trigger |
| `doStuff()` | `applyRetryBackoff()` | vocabulary from the domain |

## Renaming without breaking things

- Rename with the language server / IDE, never `sed`. You will miss the shadowed
  local and the string in a test.
- After the rename, search the old name across the repo *and* the config, docs and
  serialized formats. A renamed field that appears in JSON or a DB column is a
  behaviour change, not a rename — split it into its own change.
- Rename commits contain renames only. Nothing else.

## Checklist

- [ ] Does the name read correctly at the call site, without the definition?
- [ ] Would a domain expert outside this codebase understand it?
- [ ] Does it state the unit when the unit is not obvious?
- [ ] Is every word load-bearing, or could one be deleted without losing meaning?
- [ ] Same word as the rest of the codebase for the same concept?
