# Descriptions, triggering and evals

Synthesised from agentskills.io (best-practices, optimizing-descriptions, evaluating-skills).

## The description is the trigger

At startup the agent sees only `name` and `description`. Write it as an instruction to the agent ("Use when ..."), describe user intent rather than implementation, and state contexts where the skill applies even when the user does not name the domain. Inside this library's 60-character budget, put the strongest trigger words first: anything past the budget is clipped from the index.

## Test the trigger

1. Write about 20 realistic queries: 8-10 that should trigger, 8-10 that should not. Vary phrasing (formal, casual, typos), explicitness (domain named vs implied) and detail (terse vs context-heavy).
2. Make the negatives near-misses: same keywords, different task (editing an Excel budget vs analysing a CSV).
3. Split roughly 60/40 into train and validation; keep the split fixed.
4. Run each query through the agent 3 times with the skill installed; record the trigger rate (fraction of runs that loaded the skill). Pass = above 0.5 for positives, below 0.5 for negatives.
5. Revise from train failures only:
   - positives failing → description too narrow; broaden scope or add implied contexts.
   - negatives firing → description too broad; state what the skill does not do.
   - never paste keywords from failed queries; generalise.
   - stuck after 2-3 iterations → reframe the sentence instead of tweaking words.
6. Keep the iteration with the best validation pass rate, not the last one. Five iterations is usually enough.

In Hermes a loaded skill shows as a `skill_view` call; a new description takes effect on the next message or session, not the cached index.

## Test the output

- Store 2-3 cases in `evals/evals.json` inside the skill: realistic prompt, expected output, optional input files.
- Run each case with the skill and without it (or against a snapshot of the previous version). Fresh context per run.
- After the first run, add objectively checkable assertions ("output file is valid JSON", "chart has 3 bars with labelled axes"), never "output is good".
- Grade each assertion PASS/FAIL with quoted evidence; a labelled section with no substance is a FAIL.
- Read transcripts, not only outputs: wasted steps mean vague instructions, skipped steps mean unclear order, over-applied rules mean the rule is too broad.
- Iterate on all three signals (failed assertions, human feedback, transcripts): generalise, keep it lean, explain the why, and bundle into `scripts/` any helper the agent keeps rewriting.
- Stop when feedback is consistently empty or two iterations produce no gain.
