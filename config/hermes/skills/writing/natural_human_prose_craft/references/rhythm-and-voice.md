# Rhythm, verbs, concreteness and voice

Craft rules for prose that reads written by a person with something to say. Sources: Strunk & White (omit needless words, active voice, concrete language), Orwell's "Politics and the English Language" (dying metaphors, pretentious diction, needless words), Joseph Williams (characters as subjects, actions as verbs), plainlanguage.gov guidelines, Verlyn Klinkenborg on sentence rhythm.

## Sentence rhythm

- Vary length on purpose. A 28-word sentence that builds a case lands harder when the next one has six words.
- Average 14-20 words in academic and technical prose; standard deviation should be visible, not uniform.
- One idea per sentence. If a sentence has two "and" clauses plus a "which", split it.
- Put the old, known information first and the new, important information at the end (Williams' old-to-new flow).
- Start sentences with different words; three consecutive sentences opening with "The" or "This" is a tic.
- Paragraphs: one point each, 3-6 sentences, with a sentence that carries the claim near the top.

### Before / after

Before (uniform, abstract, nominalised):

> The implementation of the new caching layer resulted in a significant improvement in the overall performance of the system, and it was determined that the reduction of latency was substantial across multiple endpoints.

After (varied, active, concrete):

> The new cache cut latency. Median response time on `/orders` fell from 420 ms to 90 ms, and the two slowest endpoints improved by half.

Before (filler opener and closer):

> In today's fast-paced digital landscape, it is important to note that security is crucial. In conclusion, organizations must prioritize it.

After:

> The breach came through an unpatched dependency. Patching it took four days; the outage lasted nine.

## Verbs

- Actions belong in verbs, not nouns: "analyze" not "perform an analysis", "decide" not "make a decision", "fail" not "experience a failure".
- Active voice unless the actor is unknown or irrelevant: "The team measured latency" beats "Latency was measured".
- Cut light verbs: "is able to", "has the ability to", "serves to", "acts as", "plays a role in" → use the real verb.
- Prefer the short word: "use" over "utilize", "show" over "demonstrate", "help" over "facilitate", "start" over "commence".
- Keep technical terms that name the thing precisely; plain does not mean vague.

## Concrete detail

- Numbers with units and dates beat adjectives: "38 of 120 users" beats "many users"; "14% in two quarters" beats "significant growth".
- Name the thing: the endpoint, the file, the law, the author, the city.
- One specific example does more than three general claims. Use a real case from the material or the user's context.
- If the source gives no detail, say so instead of inventing one; a gap is information.
- Show the mechanism: not "the cache helped" but "the cache skipped the database round trip on repeated reads".

## Voice and stance

- Pick a register and keep it: academic, technical, or conversational. Mixing them mid-paragraph sounds synthetic.
- A person can have a view. "The rule is too broad" is clearer than "it could be argued that the rule may be considered somewhat broad".
- Hedge only real uncertainty: "the sample was too small to separate the two effects" beats "may potentially have some impact".
- Use first person where the genre allows ("I measured", "we chose"); it shortens passives and adds accountability.
- Keep one term per concept; synonyms for variety confuse readers in technical text.

## Structure without templates

- Headings describe the content: "Cache hit rate by endpoint", not "Performance Considerations".
- Don't force parallel headings or mirrored paragraphs unless the genre is a comparison.
- Transitions carry logic: "because", "so", "after", "unlike". "Furthermore", "Moreover", "Additionally" at the head of every other sentence is scaffolding, not thought.
- Endings: stop at the last point. A short consequence or open question is fine; a recap is not.
- Lists: only for parallel items (steps, parameters, options). If items differ in shape or need explanation, write prose.

## Rhythm check

Read the draft aloud. Where your voice flattens or you run out of breath, the sentence is too long. Where three sentences in a row have the same shape, change one. Where a sentence says nothing a reader could disagree with or verify, cut it.

## Sources

- Strunk & White, The Elements of Style: https://www.gutenberg.org/files/37134/37134-h/37134-h.htm
- Orwell, Politics and the English Language: https://www.orwellfoundation.com/the-orwell-foundation/orwell/essays-and-other-works/politics-and-the-english-language/
- Plain language guidelines: https://www.plainlanguage.gov/guidelines/
- Plain language guide series: https://digital.gov/guides/plain-language
