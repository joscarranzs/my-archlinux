# The author's measured voice profile

Built from 15 user messages in Hermes sessions (2 859 chars, 30 sentences), measured with
`scripts/rhythm_check.py`. Small corpus: treat the numbers as a baseline, not a law, and re-measure
when more writing is available.

**This profile describes style only. Spelling, accents and punctuation are excluded by design** —
see "Artifact, not style" below.

## Measured

| Trait | Value |
|---|---|
| Words per sentence (mean) | 14.8 |
| Median | 9.5 — the author is bimodal, not uniform |
| Sentence span | 3 to 52 words (stdev 11.4) |
| Sentences ≤10 words | 53% |
| Sentences ≥30 words | 13% |
| Sentences in the 18–25 band | 13% — the machine band is nearly absent |
| Semicolons | 0 |
| Em dashes | 0 |
| Most frequent glue | `que` chains (14 occurrences), then `pero`, `entonces`, `de hecho` |
| Confirmatory tags | `no?`, `no es así?` |
| Hedges | `creo que`, `me parece`, `pensándolo bien` |
| Request form | bare imperative: `Dame otra lista.` `Cámbialo a ese.` `Sube los cambios.` |
| Acknowledgment | `Ok,` to open, `Listo,` to close |

## How the author writes (Spanish)

- **One idea per sentence, then a question.** Statement first, then a tag asking for agreement:
  `Creo que snapshot tiene más sentido, no?` / `no es así?` when checking a fact.
- **Short declaratives, no padding.** `Dame otra lista, que no me termina de convencer.` Two clauses,
  one connective, no throat-clearing.
- **Long sentences are built by chaining, not subordinating.** `que suelen ser algo estrictos… y
  analizan documentos…`, never `dado que…, en la medida en que…`.
- **Clause-initial `pero` and `entonces`.** `Pero el comando /note cómo lo podríamos renombrar?`
- **Identifiers in quotes.** `"hermes reopen"`, `"/scribe"`.
- **Open self-correction.** `Pensándolo bien, creo que scribe suena mejor.` The author revises in
  public instead of presenting a settled opinion first.
- **No typographic ornament.** No semicolons, no em dashes, no parenthetical asides. Do not add
  them as "voice".

## Artifact, not style — correct on sight

| Artifact in the chat corpus | What a submission carries |
|---|---|
| `esta`, `mas`, `no se` (missing accent) | `está`, `más`, `no sé` |
| `suana`, `porcetaje`, `orhanizo` (speed typos) | `suena`, `porcentaje`, `organizo` |
| `con el eso de la AI` (slip) | the corrected phrase |
| lowercase start after a period | capitalized |
| no `¿` / `¡` opening marks | both marks present |

The author types fast on an English keyboard layout; these are keyboard artifacts, not a lack of
command of spelling or punctuation. **The voice profile never authorizes reproducing them.**

## When writing as this author in academic Spanish

- Open with the claim, not with context.
- Use `no?` sparingly: a chat habit. In formal prose it becomes a short rhetorical question or it
  disappears.
- Keep lists flat and parallel, one line each — that is how the author enumerates requirements.
- Avoid `en primer lugar`, `asimismo`, `por consiguiente`, `cabe destacar`: absent from the corpus
  and among the clichés a detector keys on.
- Prefer a 15-word sentence to a 25-word sentence carrying two subordinate clauses.
