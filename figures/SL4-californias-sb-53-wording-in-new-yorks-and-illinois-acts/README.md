# California's SB 53 wording in New York's and Illinois' AI safety acts

ASK THIS TABLE FIRST: `sentences_side_by_side.tsv`. One row for each sentence and numbered item of New York's 2026 article (S8828)
and of Illinois' act (Public Act 104-0538): the item whole, its section, its closest SB 53 sentence whole with its section, the share
of its words that stand in runs shared with that sentence, and its class. Paste it into a chatbot and ask it about any item.
TO RECOUNT: count the column `class` over the rows with text "New York 2026 (S8828)" and part "article" (62 / 22 / 5 / 37 of 126), and over the
Illinois rows, part "act" (76 / 22 / 11 / 54 of 163). New York's rows also hold the bill's findings and other sections (part "findings", "other sections"): all 143 rows give 73 / 24 / 5 / 41.

## What the count shows (five lines)
1. New York signed an AI safety article on Dec. 19, 2025 (S6953-B, Chapter 699): 1 of its 63 sentences and numbered items repeats California SB 53's wording.
2. New York signed an act on March 27, 2026 (S8828, Chapter 96) that repealed that article and enacted a new one: 62 of its 126 repeat SB 53's wording (84 of 126 at half or more of their words).
3. Illinois' act, approved July 6, 2026 (Public Act 104-0538): 76 of its 163.
4. A federal bill measured the same way, as a control (S. 5856, as introduced): 5 of 616.
5. "Repeats SB 53's wording": 90% or more of the item's words stand in runs of six or more words, in the same order, in its closest SB 53 sentence; the State's and the office's names treated as equal (OVERLAP_RULE.md).

This entry counts shared wording between official texts. It makes no finding about who wrote any of them.

## The pictures (one post, in this order)
- `card_1_the_count_new_york_illinois_and_californias_sb_53.png`: the count as four bars on one scale (share of items; the darker part 90% or more, the lighter "mostly", half to 90%), the rule in one line, and one sentence of SB 53 beside its twin in S8828 (marked crops of the two official texts).
- `card_2_the_same_sentence_three_states.png`: one sentence, cropped from California's, New York's and Illinois' official texts, each crop labelled with act, section and subdivision, page (and line where the print numbers its lines); what differs, in one line.
- `card_3_what_anthropic_says_it_did.png` and `card_4_what_anthropic_says_it_did_continued.png`: Anthropic's own sentences about these laws, as crops of its documents ((a) and (b) on card 3, (c) and (d) on card 4), each crop ending at the end of a printed sentence. The company documents are not in this entry (see record/company_documents.tsv).

## The tables
- `sentences_side_by_side.tsv`: text, part (article / findings / other sections for New York; act for Illinois), unit_id, section, print_page (Illinois: the PDF page), print_line (New York: the margin number; Illinois prints none), unit_whole, best_sb53_unit_id, sb53_section, sb53_unit_whole, share_pct, class.
- `counts.tsv`: key, value, unit, what, how. Every number on the cards and in the texts.
- `tables/overlap_ny2026_against_sb53.tsv`, `tables/overlap_ny2025_against_sb53.tsv`, `tables/overlap_illinois_against_sb53.tsv`: every item of each text with its closest SB 53 sentence, share and class (the count script's own output; the class "New York's own" is the script's name for "under 20%" in every text).
- `tables/control_s5856_against_sb53.tsv`, `tables/control_sb53_against_itself_and_shuffled.tsv`: the controls, item by item.
- `tables/units_*.tsv`: how each text was cut into items (uid, kind HEADING or UNIT, part, section, page, line, words, text).
- `tables/what_new_york_has_that_sb53_lacks.tsv`, `tables/what_sb53_has_that_new_york_lacks.tsv`: the items with no twin on the other side.
- `tables/count_output_COUNTS.tsv`, `tables/count_output_CONTROLS.txt`: the script's counts and its controls' verdicts.
- `tables/second_count.tsv`: an independent re-count by a second program written from the rule alone (its own blocks and notes). Blocks 2 and 3 are the runs that agree with this entry's build; block 1 is the second program's first version (S8828 61 / 23 / 5 / 37; 64 items for the 2025 text), superseded because it kept each SB 53 paragraph whole and read a print mark as a letter (block 2's own note). `tables/illinois_units_against_the_second_count.tsv`: Illinois' 163 items beside the second count's, item by item (all 163 in the same class).
- `tables/second_measure.tsv`: a sanity check by another measure (share of each text's five-word sequences found anywhere in SB 53).
- `claims.tsv`: every quotation and fact of the cards and texts that is not a count, with its page, sha256 and PDF page. `searches.tsv`: every negative, with its search, its control and a planted control.
- `dates.tsv`: every date, as an official page prints it. `eye_read.md`: pairs read by eye, and where a class name fails.
- `record/company_documents.tsv`: Anthropic's documents quoted (address, date as printed, sha256 of the saved copy). `crops/`: every crop as cut, with a JSON beside it.

## Files
`OVERLAP_RULE.md` (the rule, with the changes C1 to C3), `OVERLAP_RULE.as_in_the_record.md` and `OVERLAP_RULE.sha256_before_count` (the record's rule and its fingerprint taken before the first count), `build/` (the count and the cards), `tools/` (tables, claims, crops), `pages/` (the official texts and history pages whole, with INDEX.tsv), REPRODUCE.md, LIMITS.md, CHECKS.md, check_card.py, MANIFEST.tsv, SHA256SUMS.txt.
