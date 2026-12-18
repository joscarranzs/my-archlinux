---
name: primary_source_verification
description: Use when a claim needs primary sources and exact versions.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: research
    tags: [Research, Sources, Verification]
    related_skills: [cross_source_fact_triangulation]
---

# Primary Source Verification

Before a claim reaches the answer, trace it to the original document and pin its exact version and date. Does not cover reconciling conflicting sources across origins; that is `cross_source_fact_triangulation`.

## When to Use

- A factual answer depends on documentation, a spec, a release, a paper, a price, a statistic or an API.
- A search result, blog, tutorial, forum post or AI summary is all you have so far.
- The user asks for sources, or the fact is version-sensitive or time-sensitive.

Don't use for: pure opinion or arithmetic you can compute directly; facts already present in the user's own files.

## Prerequisites

None. Use `web_search` for leads, `web_extract` to read pages, `browser_exec` when JS or login is required, and `read_file` / `search_files` for local repos and installed packages.

## How to Run

Search for a lead, then open the originating artifact and read it. A snippet never counts as a source. Record URL, publisher, version and date using `templates/evidence-table.md`.

## Quick Reference

| Claim type | Primary source |
| --- | --- |
| Library or API behaviour | Official docs for the installed version, or source at the release tag |
| Standards and protocols | Spec or RFC itself (IETF, W3C, ISO, OASIS) |
| Research claims | Paper full text, DOI landing page or original dataset |
| Vendor facts, prices, limits | Official pricing page, release notes, changelog |
| Security | Vendor advisory, CVE/NVD record, fixing commit |
| Law and regulation | Official gazette, regulator or court text |
| Current events | Official statement or first-hand data, with timestamp |

## Procedure

1. **State the claim and its dependency.** Write the exact proposition, the thing it is about (product, package, version, jurisdiction) and how fresh it must be.
2. **Pin the version and date.** Check the installed version, release tag, docs version selector or publication date. Confirm the doc belongs to that version; "latest" may be ahead of what runs.
3. **Go to the origin.** Locate the canonical URL, DOI or repository (`site:` on the official domain helps). Prefer versioned docs, release notes, source at the tag or the standards text over any restatement.
4. **Read the whole passage, not the snippet.** Open the page with `web_extract`; for code, read the function at the tag with `read_file`. Confirm the quote exists verbatim and note its section.
5. **Check currency.** Look for deprecation notices, superseding versions, errata or a newer release that changes the answer. A 2019 guide is not evidence for 2026 behaviour.
6. **Grade the source** with `references/source-quality.md`. If only secondary material exists, say so and attribute it; never present it as primary.
7. **Record before writing.** Every material claim gets one row in `templates/evidence-table.md`; an answer without that row is not done.

## Pitfalls

- Search snippets and AI overviews are leads, not evidence; they drop qualifiers and mix versions.
- "Last updated" dates are often regenerated boilerplate; cross-check release history or archive copies.
- A fork, mirror, tutorial or aggregator copying the same doc is still one origin.
- Marketing pages state aspirations as capabilities; look for the technical doc, changelog or API reference.
- If the page is blocked or dead, try `browser_exec`, the Wayback Machine or another primary distribution channel; if none is reachable, mark the claim unverified.

## Verification

Every material claim names an opened primary source with URL, version, date and quoted section; secondary-only claims are labelled as such.
