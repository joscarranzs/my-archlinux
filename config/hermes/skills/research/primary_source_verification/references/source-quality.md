# Source quality and version pinning

## Source tiers

1. **T0 — artefacts:** source code at a release tag, the spec or RFC, paper full text, original dataset, gazette or court text, official advisory.
2. **T1 — owner docs:** the vendor's or standards body's own docs, changelog, release notes, status page, pricing page.
3. **T2 — independent experts:** peer-reviewed reviews, established technical press with bylines, maintainer posts about their own project.
4. **T3 — community:** Q&A threads, forum posts, personal blogs, video tutorials. Leads and hints only.
5. **T4 — junk:** content farms, SEO listicles, undated "top 10", AI-generated summaries, scraped mirrors. Never cite.

## Waste signals (treat as T4 until proven otherwise)

- No author, no date, or a "last updated" stamp regenerated in bulk.
- Restates a source without linking it, or links only to other aggregators.
- Headline promises specifics the body never gives: no commands, no version numbers, no measurements.
- Contradicts the official changelog with no evidence.
- The same sentence appears across many domains (syndication or scraped repo).
- Tables or images with no attribution.
- Shell commands copied from older docs that fail on the current version.

## Pinning version and date

| Ecosystem | Where to look |
| --- | --- |
| Python | PyPI release history, project changelog, installed `*.dist-info/METADATA` |
| JS / TS | Registry release tab, `CHANGELOG.md` at the tag, `package.json` at the tag |
| Arch packages | `pacman -Qi <pkg>` for the installed version, Arch package page for history |
| Web APIs | Docs version selector, OpenAPI spec at the tag, deprecation notes |
| Papers | DOI landing page (version of record), arXiv version history (v1, v2…), publication date |
| Standards | RFC number and year, spec edition or recommendation date |
| Laws | Official gazette date, consolidated versus original text |

- A doc URL with `/latest/` or `/stable/` is a moving pointer; open the versioned URL instead.
- For "is this still true", read changelog entries newer than the doc and look for breaking, removed, deprecated.

## Reading for evidence

- Quote the exact sentence and heading; if the answer paraphrases, the quote stays in the evidence table.
- Prefer the Reference section of docs over tutorials; prefer the source signature over examples.
- For code claims, read the tagged file, not the default branch, unless the claim is about what ships next.
- Keep the retrieval date for prices, limits, rankings and statistics.
- Archive copies prove what was published at a time; they never replace the current primary source.
