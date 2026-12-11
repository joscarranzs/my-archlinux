# Rhythm: the sentence-length distribution

Machine text has a narrow band (typically 18–25 words per sentence, paragraph after paragraph).
Human prose is bimodal: many short sentences, a few long ones, and the long ones exist for a
reason.

## Target for this author

| Metric | Target |
|---|---|
| Mean words per sentence | 12–16 |
| Share of sentences under 10 words | 30–45% |
| Share of sentences over 30 words | 10–20% |
| Longest sentence | ≤50, and only when chaining `que`/`y` clauses |
| Same-length run | never more than 3 sentences in a row inside a 3-word band |

## How to build it

1. **Measure before editing.** Split on `[.!?]`, count words, list the lengths. A column of
   near-identical numbers is the diagnosis.
2. **Split the worst offenders.** A 28-word sentence with an `y` in the middle is usually two
   sentences joined for elegance.
3. **Then join two short ones** where the second explains the first: that is where the 30–50 word
   chain comes from, and this author's chains use `que` and `y`, not `dado que`.
4. **Vary the openings.** Three consecutive sentences starting with the same subject or connective
   read as generated even when the lengths differ.
5. **Break a paragraph where the argument turns**, not where the word count is even.

## What not to do

- Do not insert "burstiness" at random: a short sentence that adds no claim is a tic, not rhythm.
- Do not fragment academic prose into bullet-sized sentences; a method section needs its long
  sentences because it tracks a sequence.
- Do not use rhythm to hide a missing argument. If a paragraph cannot say what it proves in one
  short sentence, the structure is the problem, not the cadence.

## Check

```
python3 rhythm_check.py texto.md
```

`scripts/rhythm_check.py` prints sentence count, mean, min/max and the share of short and long
sentences, so the before/after is a number rather than an impression.
