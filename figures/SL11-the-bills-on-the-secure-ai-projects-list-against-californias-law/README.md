# SL11: the bills on the Secure AI Project's list, against California's AI safety law

**What the card shows.** The Secure AI Project's page "Bills We Support (updated 8 December 2026)" lists 14 bills; two of its sentences say the group has "advised on and promoted" state legislation and supported lawmakers' efforts to "develop, explain, negotiate, and advance such bills in nine states". The card shows those two sentences as crops of the page, then ranks the eight listed bills of the frontier-developer kind by the share of their sentences and numbered items that stand in "the same words" as California's SB 53 (Chapter 138, Statutes of 2025): New York's law 62 of 126, Illinois' law 76 of 163, Massachusetts' Section 164 of S.3228 37 of 132 (S. 2630, an earlier text: 147 of 174), Tennessee 25 of 115, Nebraska 27 of 143, Utah 22 of 165, New Jersey 25 of 284, Michigan 2 of 82. Three listed bills of another kind: 2 of 24, 0 of 4, 1 of 41.

**How to recount a row.** Open `tables/overlap_<bill>_against_sb53.tsv`, keep the rows of the counted part (`part` = `A` for the listed bills' prints, `FRONTIER` for Tennessee, Utah and S. 2630, `ARTICLE` for New York's S8828; Illinois: every row), and count the rows whose `class` is `the same words`. `python3 -I -B check_card.py` does it for every row. To count again from the official prints: `python3 -I -B build/count_all.py --out <folder>` (REPRODUCE.md).

## The picture
- `card_1_the_bills_on_the_secure_ai_projects_list_against_californias_law.png` (3000 wide): the point; the list page's two sentences (crops of the page as rendered from its saved copy); the ranked count; the three of another kind; the rule; the foot. Its every text, bar and crop: `layout.tsv`.

## The tables
- `ranked.tsv`: the card's rows (rank, key, list row, State, the bill as the list names it, print counted, counted part, same / mostly / partly / own / total, share, kind, status as short as drawn, the page it is read on, the words found there, the second count's same and total and where they come from).
- `the_list.tsv`: every row of the page's table as printed (links left out), the print counted for it here and why, or why none.
- `counts.tsv`: every number the card draws (key, value, from).
- `claims.tsv`: C1 and C2, the page's two sentences with its own marks, address, saved time, sha256 of the saved copy (kept outside the entry); S_<key>: each status, the words found again in the legislature's saved page.
- `dates.tsv`: dates as printed.
- `massachusetts_two_texts.tsv`: S.3228's Section 164 and S. 2630, each against SB 53, and S.3228's chapter 93M against S. 2630's.
- `tables/units_*.tsv`, `tables/overlap_*_against_sb53.tsv`: every unit of every print counted, its closest SB 53 unit, share and class; `tables/count_output_*`: the count's own summary rows and the controls.
- `tables/second_count_comparison.tsv`: unit by unit, this count against the second programs (written from the rule alone); `tables/second_count_differences.tsv`: every differing unit with the rule sentence that decides it (also `record/second_count_differences_listed.tsv`).
- `OVERLAP_RULE.md` (the rule, unchanged; sha256 in `record/rules_sha256.txt`), `DENOMINATOR_RULE.md` (the counted part of each print).
- `pages/` with `pages/INDEX.tsv`: every government document counted or read, whole. `crops/`: the two crops and a JSON for each. `record/company_documents.tsv`: the list page (not held whole).
- `LIMITS.md`, `CHECKS.md`, `REPRODUCE.md`, `check_card.py`, `build/`, `MANIFEST.tsv`, `SHA256SUMS.txt`.
