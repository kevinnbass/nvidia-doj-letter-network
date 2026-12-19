# Anthropic's written rules, version by version, and the block on AI research

**The point:** 15 versions of Anthropic's Usage Policy and Commercial Terms are held, from 2023 to Dec. 2026. Every one bars what a customer does with Claude's answers: train a model on them, or build a competing product. 0 of the 15 mention AI research, pretraining or LLM research. On Dec. 18, 2026 a news page announced that the next Opus model will "block work on LLM pretraining data, tokenizers, model architectures, optimizers, and scaling", and that "The blocks will apply to all users by default". Anthropic's prospectus counts about 40 million customers under $100,000 of revenue, plus more than 11,900 above it (Sept. 30, 2026).

## The cards
- `cards/card_1_the_line_of_time.png`: each version as a mark on one line of time, 2023 to 2026, in three rows (training on the outputs; building a competing product; AI research). A filled mark: the version holds the clause; a ring: its wording changed; the research row is empty. Dec. 18, 2026 stands beside the line. Count panel: 15 versions; 15 of 15 bar training on outputs; 8 of 15 bar competing products; 0 of 15 mention AI research.
- `cards/card_2_the_words.png`: the training clause of July 8, 2023; its wording of Sep. 15, 2025 ("without prior authorization from Anthropic"); the Dec. 18, 2026 sentence on what will be blocked. Each with a marked crop of the saved page (see crops/).
- `cards/card_3_who_it_covers.png`: "The blocks will apply to all users by default" and the page's sentence on June, beside the prospectus' customer count (p. 148).

## Files
- `tables/versions.tsv` every version and capture, effective date as the page prints it, sha256; `tables/clauses.tsv` each clause word for word; `tables/clause_changes.tsv` each change, before and after; `tables/research_search.tsv` the search for AI research with its control; `tables/timeline.tsv` the dated facts with page and line; `tables/counts.tsv`.
- `record/numbers.json` every count on the cards; `record/quotes.tsv` every quotation and its source; `record/third_party_pages.tsv` the company pages used (not in this repository: address, saved time, bytes, sha256, the sentence used).
- `pages/` printed pages 148 to 151 of the prospectus (SEC EDGAR).
- `claims.tsv` every sentence the cards and texts may use, with what it rests on. `LIMITS.md`, `REPRODUCE.md`.
