# New York's AI safety law, print by print: Anthropic's own words beside the text signed Dec. 19, 2025 and the text signed March 27, 2026

Anthropic's 2026 Public Benefit Report (PDF pages 8 to 9; claim Q-A2): "In 2025 and 2026, we worked with lawmakers to strengthen and pass California's SB 53, New York's RAISE Act, and Illinois's SB 315."
Beside it, three rows from the two New York prints (card 0, computed from this entry's tables):
- The bar on deploying (the search "shall not deploy", searches.tsv): 1 sentence in the text signed Dec. 19, 2025; 0 in the text signed March 27, 2026.
- The top civil penalty (tables/numbers_side_by_side.tsv, as each print gives it in words): $30,000,000; $3,000,000.
- Sentences and numbered items in the same words as California's law (the published count, tables/overlap_ny2025_against_sb53.tsv and overlap_ny2026_against_sb53.tsv, part ARTICLE): 1 of 63; 62 of 126.
And Anthropic's own row of the State's lobbying data for January and February 2026 (claim L01): bill A9449; party lobbied: Governor Kathy Hochul. A report prints no position.

Each count here is of article 44-B of the General Business Law as each act prints it (S6953-B, Chapter 699 of 2025; S8828, Chapter 96 of 2026), with its bill's enacting line. The folder keeps its first name ("...-article-print-by-print"); the cards and texts say "law" and "text". Anthropic's report and its page of Dec. 18, 2026 are company documents: they are not in this entry (record/company_documents.tsv gives each address, date as printed and sha256; the report crop is in crops/).

TO RECOUNT 11 OF 63: open `tables/units_2025_against_2026.tsv` (one row for each of the 63 sentences and numbered items of the
2025 article, S6953-B Article 44-B) and count the rows whose `class` is "the same words" (5) or "mostly the same words" (6): 11.
"Its own" gives 48 and "partly" 4. The same table gives each sentence whole, its page and line in the print, its closest sentence
of the 2026 article (S8828 Article 44-B) whole, and the share of its words that stand in runs shared with that sentence.

## What the figure shows (five lines)
1. New York signed an AI safety law on Dec. 19, 2025 (S6953-B, Chapter 699 of 2025): its article 44-B holds 63 sentences and numbered items.
2. A chapter amendment signed March 27, 2026 (S8828, Chapter 96 of 2026) repealed that article and added a new one: 126 sentences and numbered items.
3. 11 of the first text's 63 stand in the new text in the same words or mostly; 48 have no twin; among those, the bar "A large developer shall not deploy a frontier model if doing so would create an unreasonable risk of critical harm."
4. Of the new text's 126: 79 stand in California SB 53's words only, 5 in both texts, 5 in the first text's words only, 37 in neither; 84 (79 + 5) in SB 53's words, the same or mostly, two thirds of 126 ("stands in": the same words or mostly; SB 53 classes from the published table of entry SL4: 62 the same words, 22 mostly).
5. The rule is OVERLAP_RULE.md, unchanged (sha256 in OVERLAP_RULE.sha256): 90% or more of a sentence's words in runs of six or more words, in order, in its closest sentence of the other text: "the same words"; 50%: "mostly"; 20%: "partly"; case and punctuation ignored. No name swap (both texts are New York's).

6. The sponsor's own words on the Assembly floor, March 11, 2026 (pages/new_york_assembly/asm_transcript_2026-03-11.pdf, claims F01-F08): "There's now no requirement to not release dangerous models." (page 13); the bill "has been negotiated with the Governor and the Senate" and restructured to be "more consistent with California's SB 53" (page 11).

This entry counts shared wording between two official texts and shows the sponsor's printed words. It makes no finding about who wrote, asked for or decided any change, and none about which text applied when.

## The pictures (upload order; five, page marks 1 / 5 to 5 / 5)
- card_0_anthropics_own_words_and_the_two_prints.png (round 3, the lead): Anthropic's sentence "worked with lawmakers to strengthen and pass ..." cropped from its report's page 9 (the sentence opens on page 8; the PDF kept outside the entry, rendered at 300 dpi); the three before-and-after rows above, drawn as marks; Anthropic's own lobbying row, typeset (data rows, not a printed page).
- card_1_the_count_63_sentences_and_items_11_stand_in_the_new_text.png: the count, two bars (the 2025 text's 63; the 2026 text's 126 by where each stands), the rule, the bar on deploying as printed (S6953-B page 4, lines 34-35).
- card_2_the_sponsor_on_the_assembly_floor.png: the sponsor's words on the Assembly floor, two crops of the transcript of March 11, 2026 (page 13; page 11), each with one count line from the prints (the bar has no twin; 84 of 126 in California's words). Round 3: the State's lobbying block is off this card.
- card_3_the_top_civil_penalty_and_who_is_covered_as_printed.png: the top civil penalty and who is covered, each in both prints, cropped as printed.
- card_4_the_harm_line_and_what_stands_in_neither_text.png: the harm line in both prints; the 37 sentences and numbered items of the 2026 text in neither text's words, by kind; S8828 § 1428.1 as printed.
Round 1's fourth picture (the sponsor's memo for A9449) is no longer a picture: its crops stay in crops/ (c3_memo_purpose, c3_memo_justification), its layout rows in tables/round1_layout_rows_of_the_memo_card.tsv, its sentences in claims.tsv (G12-G14).

## The tables (tables/, tab-separated)
- units_2025_against_2026.tsv: uid_2025, section_2025, page, line, n_words, unit_2025, share_pct, class, best_twin_2026, section_2026, page_2026, line_2026, twin_text_2026, share_pct_with_rule_swaps.
- units_2026_against_2025.tsv: the same, the other way (126 rows).
- three_way.tsv: each of the 126 units of the 2026 article: its class against SB 53 (the published table), against the 2025 article, and four_way_at_50pct / four_way_at_20pct.
- units_ny2025_s6953b.tsv, units_ny2026_s8828.tsv: the units alone (uid, section, page, line, n_words, unit_as_printed).
- gone.tsv: the 2025 units under 50% (and the two kept units whose printed amounts or words differ), with kind, page and lines, the note.
- came_in.tsv: the 2026 units under 50% against the 2025 article, with their class against SB 53.
- gone_by_kind.tsv, came_in_by_kind.tsv, neither_by_kind.tsv: counts by kind (the kinds are a reader's grouping by unit range, build/make_tables.py).
- numbers_side_by_side.tsv: 26 rows, each passage as printed in both prints with section, page and lines; an absence with its search.
- searches_in_the_prints.tsv: 48 terms searched in both prints (letters and digits, across line ends); searches.tsv: the absences this entry states, each with its control.
- memo_sentences.tsv: the memo paragraphs of both Assembly pages, whole, found again in the page text.
- overlap_ny2026_against_sb53.tsv: the published table of entry SL4 (input of the three-way count).
- overlap_ny2025_against_sb53.tsv: the published table of entry SL4 for the 2025 text against SB 53 (part ARTICLE: 1 the same words, 3 mostly, 1 partly, 58 its own, of 63).
- round1_layout_rows_of_the_memo_card.tsv: the layout rows of round 1's memo card, kept.
- lobbying_rows_jan_feb_2026.tsv: form_submission_id, reporting_year, reporting_period, principal_lobbyist_name, contractual_client_name, lobbying_focus_type, focus_identifying_number, government_body, party_name: the State's rows (data.ny.gov t9kf-dqbc, pages/new_york_state_lobbying/) of January and February 2026 naming A9449 or S8828 for four clients (tools/make_lobbying_rows.py). Only Anthropic's row is drawn (card 0); the others stand in this table and in the post's notes. A report prints no position; the rows are a floor, not a count.
- count_output_COUNTS.tsv, count_output_CONTROLS.txt: the count script's own output (with the rule's swaps as a second reading; controls).
- second_count_E.tsv, second_count_unit_by_unit.tsv: the second count by a program written from the rule alone, and the unit-by-unit comparison (315 rows, all agree).
Also: counts.tsv (every number drawn, each computed twice), claims.tsv (every quotation and fact, with its file and sha256), dates.tsv, layout.tsv (every text, bar and crop drawn), crops/ (each crop with a JSON), pages/ (the official files with INDEX.tsv), record/company_documents.tsv.
