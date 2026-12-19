# SF6: Anthropic's next model blocks LLM research for all users by default; its internal research models do not have these limits

One card, `cards/card_SF6.png` (3000 by 3744 pixels; views 430 and 390 pixels wide in `views/`). Every sentence on it is from one page:
Anthropic, "Expanding our safeguards on AI research," by Sam McCandlish, Co-Founder and Responsible Scaling Officer, published Dec. 18, 2026
(https://www.anthropic.com/news/expanding-safeguards-ai-research). The page itself is not held here; each quoted sentence is a one-row table in `record/`.

## What the card says, first
The headline: "Anthropic's next Opus model will block research on LLM pretraining for all users by default. The same page: “Our internal research models do not have these limits.”"
It joins three sentences of the page: "Starting with our next Opus model, we will block research on pretraining, the first stage of building large language models (LLMs)." (Q19),
"The blocks will apply to all users by default, ..." (Q2) and "Our internal research models do not have these limits, for reasons I explain below." (Q4).

## What "these limits" refers to
The sentence is the last of the page's Overview. The Overview describes two measures: the blocks (Q19) and training changes made "to how we train publicly released models" (Q6),
and says "Both measures are designed to keep these models from advancing substantially beyond the capabilities of Claude Opus 5.5 in this area." (Q10).
The sentences just before it: "We expect this approach to be unpopular, and we know it’s already frustrated some of our customers." (Q8) and
"But we think it’s the right thing to do for safety, and an important way to reduce the risks of accelerating AI development." (Q9).
The page's later section "What about our own work?" says: "But our research models don’t have the limits described above, so people might reasonably object that we’re keeping a capability for ourselves." (Q5),
after the section "What we’re doing" has described both the blocks and the training changes. So by the page's own words its internal research models have neither.

The page's own reasons, in its words: "We also use AI to build AI, and the same risks apply to our own work." (Q16)
"When our models help us find a compute multiplier, we can guard it, test the models we build with it, and slow down if we need to." (Q11)
"When a released model helps someone else find one, we can’t do any of that." (Q12)

## The flow panel
Two columns.
- Left, THE MODELS YOU CAN USE: the count 5 (`tables/counts.tsv`), the areas the page lists in Q1, "LLM pretraining data, tokenizers, model architectures, optimizers, and scaling",
  split at its commas and "and" (`tables/areas.tsv`, rows 1 to 5); "at all model sizes" (Q1) and "all users by default" (Q2); the line "Blocked work → an earlier Claude model"
  drawn from Q7, "Blocked work will fall back to an earlier Claude model automatically in our apps, and API developers can opt in."; the training changes in the page's words (Q17);
  and the page's line "some legitimate research will be blocked, and sometimes some unrelated work, as well." (Q3).
- Right, ANTHROPIC'S INTERNAL RESEARCH MODELS: "do not have these limits" (Q4) and the later sentence Q5.

## The three sentences under the panel
Each: the words the crop marks, typed; the crop of the saved page with the same words highlighted and underlined; the page and section.
| Row | Sentence | Section | Crop |
|---|---|---|---|
| 1 | Q1 | What we’re doing | `crops/d18_block_work.png` |
| 2 | Q2 | What we’re doing, the next paragraph | `crops/d18_all_users.png` |
| 3 | Q4 | Overview, its last sentence | `crops/d18_internal_models.png` |
Each crop's `.json` names the saved page's sha256 (equal to every `record/quote_` row) and the exact words marked.

## Every mark and its one meaning
- Dark red words: the page's words the card stresses (headline second sentence; typed sentences above crops; the count). Nothing else.
- Light red highlight with underline on a crop: the words typed above it, as they stand on the page. Nothing else.
- Small red squares: the five areas the page lists. Nothing else.
- Arrow: "falls back to", as Q7 says. Nothing else.
- Warm panel: the models users can use; grey panel: Anthropic's internal research models.

## Files
- `tables/quotes.tsv` (Q1 to Q19: the full sentence, the words on the card, the marked words, crop, place), `tables/areas.tsv`, `tables/counts.tsv`,
  `tables/elements.tsv` (every text and mark as drawn, with the table, row and column it is read from).
- `record/quote_2026-12-18_Q*.tsv`: one row per sentence (address, title, date, author on the page, read time UTC, saved page sha256, sentence).
  `record/x_post_2134118897267728668.tsv` (Sam McCandlish's post announcing the page) and `record/x_post_2134151355094782252.tsv` (Elon Musk's reply), as returned.
  `record/originals.tsv`: the saved page's address and sha256 (the page is not held).
- `crops/`, `build/` (build_card.py, crops.py, textfind.py, ladder.py, fonts), `views/`.
Tables are plain tab-separated text without quoting.
