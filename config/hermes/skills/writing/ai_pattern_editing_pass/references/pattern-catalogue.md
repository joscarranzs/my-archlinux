# AI-writing pattern catalogue

Field guide for revising drafts. Sources: Wikipedia:Signs of AI writing (WikiProject AI Cleanup), Liang et al. 2023 on detector bias, OpenAI's classifier note (January 2023, retired 20 July 2023), Turnitin AI-detection FAQs, Strunk & White, Orwell, plainlanguage.gov.

## What detectors can and cannot do

- Classifiers estimate whether text resembles model output; they are probabilistic and poorly calibrated outside their training data (OpenAI listed this among its own limitations).
- OpenAI's classifier scored 26% true positives and 9% false positives on its challenge set and was withdrawn on 20 July 2023 "due to its low rate of accuracy".
- Liang et al. (Patterns, 2023) found GPT detectors systematically misclassified non-native English essays as AI-generated, and that simple prompting bypassed the detectors.
- Turnitin states its AI score "should not be used as the sole basis for action"; since August 2025 scores between 1% and 19% are shown only as an asterisk, short texts (under 300 words) are less accurate, and bullet points, tables and code are not reliably detected.
- Wikipedia's list is explicitly descriptive, not prescriptive: the patterns are signs, not proof, and many appear in human editorials. Fixing signs without fixing vague content is cosmetic.
- Practical rule: edit for clarity and specificity; never promise a detector percentage or treat it as authorship proof.

## Pattern table

| Pattern | Sounds like | Why it reads formulaic | Edit |
| --- | --- | --- | --- |
| Significance inflation | "marking a pivotal moment", "underscores its importance", "reflects broader trends" | Adds importance instead of evidence | State the concrete effect or delete |
| Empty closers | "In conclusion", "In summary", "Overall", "En resumen" | Recaps without adding information | End on the last point |
| Negative parallelism | "not only X but also Y", "It's not just X, it's Y", "no solo... sino también" | Manufactured contrast | Make the positive claim; keep contrast only if surprising |
| Rule of three | "X, Y, and Z" everywhere | Rhythm over content | Use the real count (two, four, seven) |
| Copula avoidance | "serves as", "stands as", "represents" | Avoids plain "is/are" | Write "is" when it is |
| Vague attribution | "experts say", "studies show", "se ha demostrado" | Sounds sourced, names nobody | Cite the source or cut the claim |
| Superficial analysis | "creating a lively community", "enhancing its significance" | Assertion with no mechanism | Show the evidence or drop it |
| Outline endings | "Challenges and Future Directions" with generic bullets | Template section | Name specific open problems or remove |
| Hedging chain | "may potentially", "it could be argued that" | Dilutes the claim | State it or bound the uncertainty with data |
| Formatting tics | Bold lead-in + one sentence for every bullet, random bold, emoji, title-case headings | Uniform packaging | Plain headings, prose where it argues |
| Transition padding | "Furthermore", "Moreover", "Additionally" on every other sentence | Connects nothing | Use because/so/after/unlike |
| Em-dash habit | spaced em dashes everywhere | Punchy sales rhythm (weak sign alone) | Commas, colons, parentheses |

## Vocabulary to question (not a ban list)

English: delve, tapestry, testament, pivotal, underscore, showcase, foster, landscape, realm, seamless, robust, comprehensive, crucial, vibrant, intricate, meticulous, unwavering, myriad, plethora, leverage, navigate, paradigm, holistic, synergy, transformative, cutting-edge, groundbreaking, revolutionize, empower, unlock, elevate, streamline, facilitate, utilize, furthermore, moreover, additionally.

Spanish: sumergirse, aprovechar, sinergia, holístico, transformador, revolucionario, vanguardia, empoderar, desbloquear, optimizar, facilitar, utilizar, asimismo, por consiguiente, fundamental, robusto, integral, vibrante, intrincado, meticuloso, inquebrantable, miríada, plétora, paisaje, ámbito, testimonio, juega un papel.

Wikipedia tracks these by model era: "delve" peaked in 2023-2024 and dropped sharply in 2025. Treat the list as a prompt to reread the sentence, not as words to replace with synonyms.

## Before / after

Before:

> In today's fast-paced landscape, it is crucial to leverage robust security practices. Not only do they protect data, but they also foster trust. In conclusion, organizations must prioritize comprehensive defenses.

After:

> Rotate the database password every 90 days. Last year's breach started with a key that had not changed in three years.

Before:

> The system serves as a testament to the team's unwavering commitment, showcasing an intricate architecture that underscores its pivotal role in the evolving realm of payments.

After:

> The team split payments from the main monolith after checkout timeouts hit 8% on Black Friday. Three months later, timeouts sat at 0.4%.

Before:

> Additionally, it is important to note that the tool may potentially improve performance. Furthermore, it can be seen as a comprehensive solution.

After:

> The tool cut build time from 11 minutes to 4. The benchmark ran on 30 commits.

## Sources

- Wikipedia:Signs of AI writing: https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing
- Liang et al., GPT detectors are biased against non-native English writers: https://arxiv.org/abs/2304.02819
- OpenAI classifier note: https://openai.com/index/new-ai-classifier-for-indicating-ai-written-text/
- Turnitin AI writing detection FAQs: https://guides.turnitin.com/hc/en-us/articles/28477544839821-Turnitin-s-AI-writing-detection-capabilities-FAQs
- Plain language guidelines: https://www.plainlanguage.gov/guidelines/
