# Review a diff for readability

Fast, ordered pass. Stop at the first blocking item; nits can wait.

## 1. Intent

- Does the diff do what the title says, and nothing unrelated?
- Does it mix a refactor with a behaviour change? Block and ask to split.

## 2. Read the call sites first

- Open the places that *use* the new code. If the call site reads like a sentence,
  the naming is right. If you must open the definition, it is not.
- New params: are `true`/`false`/`0` visible at the call site? That is a naming
  failure, not a style nit.

## 3. The expensive parts

- Longest function in the diff: describable without "and"?
- Deepest nesting: guard clause available?
- Duplicated knowledge: search the repo for the constant or rule before accepting a
  second copy. Two copies tolerated, three are a defect.
- Error paths: any swallowed exception, sentinel return, or ignored error?
- Boundary values: empty list, single item, max, null/undefined, unicode, timezone.

## 4. Debris

- Dead code, unused exports/params, commented-out lines, debug prints.
- `TODO` with no condition.
- Tests asserting implementation details (private calls, exact log strings) instead
  of behaviour — they break for the wrong reason and teach people to delete tests.

## 5. Style

- Style gate clean: formatter and linter (`scripts/style-check.sh`).
- Matches the neighbours' patterns. A new pattern is allowed only if the diff also
  migrates the neighbours or the description justifies it.
- Comments explain *why*. Any comment restating the code is a rename request.

## 6. How to say it

- **Blocking**: state the defect, the consequence, the concrete change. "This
  silently returns null on a missing row and the caller indexes it; return an error
  or make the type optional."
- **Nit**: prefix it and mark it optional. Never gate a merge on taste.
- **Question**: when the intent may be right and the code is not — ask, do not
  rewrite it in the comment.
- Quote the line. Never "clean this up": propose the name, the split, the shape.
- The review is about the diff, never the author. No "you always", no praise
  padding.

## Output shape

```
Blocking (2)
1. src/parse.ts:88  error swallowed; malformed input becomes an empty list
2. src/store.ts:14  shared mutable map across requests, race on insert

Nits (2, optional)
- src/parse.ts:12  rename `data` -> `rawRows`
- src/parse.ts:40  drop the wrapper, call `store.insert` directly

Good: guard clauses in `publish`, retry path covered by tests.
```
