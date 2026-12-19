# Three States, shared wording: Illinois' AI safety law against California's and New York's

HOW TO RECOUNT 56 / 20 / 15 / 72: open `tables/illinois_three_way.tsv` (one row for each of Illinois' 163 sentences and numbered items) and count the column `three_way_at_THE_SAME_WORDS_90`: "in both" 56, "in California's words only" 20, "in New York's words only" 15, "in neither" 72. A unit counts as in a law's words when 90% or more of its words stand in runs of six or more words, in the same order, in its closest sentence of that law (OVERLAP_RULE.md, unchanged). 56 + 20 = 76, the published count of Illinois against California's law (tables/overlap_illinois_against_sb53.tsv).

What the figure shows, in five lines:
1. California's SB 53 (approved Sept. 29, 2025), New York's new text S8828 (signed March 27, 2026) and Illinois' Public Act 104-0538 (approved July 6, 2026), in the order of their dates.
2. Of Illinois' 163 sentences and numbered items, 91 stand in the same words in California's law, New York's, or both: 56 in both, 20 in California's only, 15 in New York's only; 72 in neither, at the line THE SAME WORDS (90%).
3. 62 of New York's 126 stand in California's words at the same line (the published count, recounted here).
4. The sponsors on their floors: New York Assembly, March 11, 2026; Illinois Senate, May 21, 2026; Illinois House, May 27, 2026, after listing the bill's three main duties (crops of the transcripts).
5. New York's new text added a section that California's law does not have (section 1428, a disclosure statement every large frontier developer must file). Illinois' Section 18 is one too: 4 of its 14 units stand in the same words in New York's section 1428; none stands in California's law (0 of 14 at any line). Section 18 first stands in Senate Floor Amendment 2 (filed May 19, 2026), not in Floor Amendment 1.

## The pictures (upload order)
- card_1_three_states_shared_wording_the_count.png: the three laws by date and Illinois' 163 units in four parts, with the rule; under the bar's legend, one band: the same three laws in Anthropic's own words, a marked crop of page 9 of its 2026 Public Benefit Report (the sentence opens at the foot of page 8 with "In 2025 and 2026, we"; claim C15; the PDF is kept outside the entry, record/company_documents.tsv).
- card_2_the_sponsors_on_their_floors.png: marked crops of the three official transcripts, with the count in one line and a bar.
- card_3_a_section_californias_law_does_not_have_in_new_york_and_illinois.png: Section 18 against section 1428, 14 squares a row, and one pair of crops of a unit that is one of the 4: the public list (New York section 1428.6, Illinois Section 18(f); Illinois unit IL-0139, 93.3%).

## The tables
- tables/illinois_three_way.tsv: il_uid, il_section, il_page, il_layout_line, n_words, best_california_uid, california_share_pct, class_against_california, best_new_york_uid, new_york_share_pct, class_against_new_york, three_way_at_THE_SAME_WORDS_90, three_way_at_the_same_words_or_mostly_50, il_unit.
- tables/three_counts_unit_by_unit.tsv: every Illinois unit's class against California's law and against New York's text in record G1, in the supervisor's count and in this entry's own program, whether the three agree, and the reason where they differ.
- tables/section_18_against_section_1428.tsv: Section 18's 14 units, each with its closest New York unit, share and class, and its share against California's law.
- tables/new_yorks_own_units_in_illinois.tsv: New York's 37 article units under 20% against California's law, each with its closest Illinois unit.
- tables/numbers_side_by_side.tsv: the filing, the renewal, the owners' lists, the contacts, what is paid, the penalty and the public list as each print prints them, each found again by script.
- tables/floor_words.tsv: speaker as printed, role as a saved page prints it, chamber, date, printed page, the sentence whole, found again (yes), the printed page number standing on that PDF page (yes).
- tables/searches.tsv: "Section 18." and "disclosure statement" in Senate Bill 315's prints, with a control that can see ("Predatory Loan Prevention Act" in the introduced print, a shell bill; "frontier developer" in the others) and a planted one ("zeppelin registry").
- tables/units_*.tsv, overlap_illinois_against_sb53.tsv, overlap_ny2026_against_sb53.tsv: the SL4 entry's published units and tables, unchanged (the cut here reproduces them byte for byte).
- counts.tsv (every number on a card or in a text, with its unit and source), claims.tsv (every passage, its file, sha256, page, found again), dates.tsv, record/ (the two earlier counts as received; floor_words_input.tsv; company_documents.tsv).

Credit: the prints are the California Legislature's, the New York Senate's and Assembly's, and the Illinois General Assembly's official publications.
