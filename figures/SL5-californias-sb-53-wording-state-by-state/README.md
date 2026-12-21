# California's SB 53 wording, State by State

Recount the headline from the table: in `sentences_side_by_side.tsv`, rows with bill `MA_S2630`, part `frontier part (counted)`: 174 rows; of them, class `the same words`: 147.
`awk -F'\t' '$1=="MA_S2630" && $2=="frontier part (counted)" && $12=="the same words"' sentences_side_by_side.tsv | wc -l` prints 147 (drop the class test: 174).
The same for `TN_SB2171` (25 of 115), `LA_SB474` (23 of 125), `UT_HB286S01` (22 of 165) and `MA_S3228` (37 of 132).

## What the figure shows (five lines)
1. How many sentences and numbered items of each State measure repeat the wording of California's SB 53 (approved Sept. 29, 2025), by one published rule (OVERLAP_RULE.md).
2. Massachusetts' bill S. 2630: 147 of 174. Massachusetts' later text, S.3228 (the Senate's text of July 24, 2026, an economic development bill), its SECTION 164's chapter 93M: 37 of 132 (37 of 132 as the rule is written for the chapter alone; LIMITS.md 3h-3j). Tennessee's bill SB 2171 as introduced: 25 of 115. Louisiana's bill SB 474 (engrossed): 23 of 125. Utah's bill H.B. 286 (first substitute): 22 of 165.
3. Beside them, the rows of the published entry, copied and not recounted: New York's 2026 article 62 of 126; Illinois' act 76 of 163; New York's 2025 article 1 of 63; the control, federal S. 5856, 5 of 616.
4. Massachusetts (both prints), Louisiana and Utah hold a bill, not a law; Tennessee's House passed a substitute text without the frontier-developer duties. Each bar carries its status.
5. This entry counts shared wording between official texts. It makes no finding about who wrote any of them.

## The pictures (one post, in this order)
- card_1_californias_ai_safety_law_state_by_state.png: the ranking (dark: "the same words", 90% or more; light: "mostly", 50% to 90%), with each measure's status.
- card_2_one_item_in_three_more_states_bills.png: SB 53's item 22757.11(d)(4) and its twin in the prints of Massachusetts, Louisiana and Utah (crops at 300 dpi; key words shaded), each bill's whole count under its crop's label.
- card_3_what_louisianas_bill_holds_of_its_own.png: one item of Louisiana's own (a yearly third-party audit from July 1, 2028), cropped from the print.

## The tables
- `sentences_side_by_side.tsv`: bill, part, uid, section, pdf_page, line, unit, closest_sb53_uid, sb53_section, sb53_sentence, share_pct, class. Every unit of the five prints (four States' bills and Massachusetts' later text).
- `tables/units_<bill>.tsv` (uid, kind, part, section, pdf_page, line, n_words, text: every unit and heading as cut) and `tables/overlap_<bill>_against_sb53.tsv` (each unit's closest SB 53 sentence and share).
- `tables/count_output_COUNTS.tsv` and `tables/count_output_CONTROLS.txt`: the count as the build wrote it (SB 53 against itself 100%; shuffled 0).
- `counts.tsv`: key, value, unit, what, source ("this entry's count" or "published, copied").
- `tables/overlap_MA_S3228_against_MA_S2630.tsv`: each unit of S.3228's part beside its closest unit of S. 2630's part (the same measure; 41 of 132 the same words).
- `tables/second_count.tsv`: this count against the second count (a program written from the rule alone), unit by unit, with both classes.
- `tables/second_measure.tsv`: a second measure: the share of each part's five-word sequences found anywhere in SB 53 (Massachusetts 92.0%, Tennessee 39.8%, Louisiana 34.3%, Utah 31.9%).
- `tables/dated_actions_from_the_ai_legislation_project.tsv`: the dated actions for Massachusetts, Louisiana and Utah (AI Legislation Project, R-360 safeguards comparison; rows marked CHECKED and releasable YES).
- `claims.tsv` (every quotation and dated fact, its page and sha256), `dates.tsv`, `searches.tsv` (every negative with its control), `layout.tsv` (every mark drawn), `crops/` (each crop with a JSON).
- `record/company_documents.tsv`: the company documents cited (address, date as printed, sha256); they are not in this entry.
