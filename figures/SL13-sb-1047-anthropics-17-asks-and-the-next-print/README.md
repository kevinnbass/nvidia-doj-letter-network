# SL13: SB 1047, Anthropic's 17 asks of July 23, 2024, and the bill's next print

**How to recount 4 / 8 / 5:** `python3 -I -B recount.py .` prints, for each of the 17 asks, the words at the place the ask names (column aimed_words of asks_at_the_next_print.tsv) counted in the bill of the print of July 3, 2024 and of the print of Aug. 19, 2024, both in pages/california/ (the Legislature's official XML). The class of each ask (column drawn_class) is the stricter of three readers' verdicts; four are made as asked (D3a, D4, M2, M3), eight changed in part or another way, five not changed (D5, D6, M4a, M4b, M9). `python3 -I -B check_card.py` checks the same from the tables; `python3 -I -B base_rate.py .` counts how much of the whole bill the next print rewrote.

What the figure shows, in five lines:
1. On July 23, 2024 Anthropic sent the Chair of the California Assembly Appropriations Committee a letter ("SUPPORT IF AMENDED") asking for 17 changes in SB 1047. The letter prints 15 bulleted items; two of them hold two asks each.
2. The bill's next print is dated Aug. 19, 2024, 27 days later (history row: Aug. 15, 2024, "From committee: Do pass as amended."). It made 4 of the 17 changes as the letter asked (the Frontier Model Division, the pricing section, the word "perjury", a testing rule), 8 in part or another way, and 5 not.
3. The print of July 3, 2024 names the "Frontier Model Division" 31 times, "price schedule" 2 times and "perjury" 4 times; the print of Aug. 19, 2024 names each 0 times. Control: "computing cluster", words of a section the letter asked to eliminate and which stayed, stands 12 and 11 times. The same print rewrote much of the bill: 64 of the July 3 print's 217 bill sentences over 40 characters stand word for word in it (base_rate.tsv).
4. Senator Scott Wiener's release dated August 15, 2024: "While the amendments do not reflect 100% of the changes requested by Anthropic—a world leader on both innovation and safety—we accepted a number of very reasonable amendments proposed, and I believe we've addressed the core concerns expressed by Anthropic and many others in the industry." Anthropic to the Governor, Aug. 21, 2024, p. 1: the bill "appears to us to be halfway between our suggested version and the original bill".
5. The bill was vetoed on Sept. 29, 2024 ("Vetoed by the Governor.").

## Pictures (one post, in this order)
- card_1_the_17_asks_4_made_as_asked_at_the_next_print.png: the 17 asks as labelled squares in three classes (4 / 8 / 5), with a line of time (July 3, 2024 to Sept. 29, 2024) and the base rate on its foot.
- card_2_what_each_side_said.png: two marked crops (the Senator's release of Aug. 15, 2024; his statement of Aug. 17, 2024) and two passages of Anthropic's letter to the Governor of Aug. 21, 2024 (pp. 3 and 1) set as typeset text, under a thin bar of the 4 / 8 / 5 count.
- card_3_three_things_the_letter_asked_out_counted_in_the_two_prints.png: the letter's asks (p. 5 typeset; pp. 5 and 6 cropped; the control row's ask, p. 5, cropped) beside the counts in the two prints.

## Tables (tab-separated, UTF-8, one header line)
- asks_at_the_next_print.tsv: n (the ask's place in the letter), ask_id, card_label, letter_page, letter_sentence, july3_print_paragraphs, aug19_print_paragraphs (or "taken out"), july3_paragraphs_found_verbatim_at_aug19, aimed_words, aimed_words_july3, aimed_words_aug19, place_at_aug19, reader_record_Q1_by_RULE, reader_1_SL3, reader_2_SL3, stricter_of_SL3, drawn_class, record_Q1_why.
- markers_in_the_prints.tsv: ask_id, marker, what, then whole_/bill_/digest_ counts for the prints of July 3, Aug. 19, Aug. 22 and Sept. 3 (enrolled), 2024.
- base_rate.tsv: print_a, print_b, what, sentences_over_40_characters_in_a, found_word_for_word_in_b, share (the measure, two controls on prints against themselves, one between Aug. 19 and Aug. 22, and a planted sentence).
- authors_words.tsv: the Senator's pages, sentence by sentence (date as printed, title, address, saved file, sha256, sentence, who speaks).
- anthropics_account_to_the_governor.tsv: Anthropic's letter of Aug. 21, 2024, sentence by sentence (the letter itself is kept outside the entry).
- who_else_asked.tsv: record Q5's rows by ask (a FLOOR: 21 documents read).
- counts.tsv (what, n, from, unit); claims.tsv (id, kind, text, document, file_or_address, pdf_page); dates.tsv (date, what, file, as printed, days after the letter); searches.tsv ("Anthropic" in the four analyses after the letter, with controls); layout.tsv (every text, mark, crop and typeset passage on the cards); record/company_documents.tsv; pages/INDEX.tsv; crops/ (each crop as cut, with a JSON beside it).
- RULE.md (how an ask is read), LIMITS.md, CHECKS.md, REPRODUCE.md, MANIFEST.tsv, SHA256SUMS.txt.

Credits: the prints, analyses and history rows are the California Legislature's (downloads.leginfo.legislature.ca.gov, bulk file pubinfo_2023.zip); the Senator's pages are his office's website as fetched; the veto message is the Legislature's bulk file member (copy of the AI Legislation Project's file).
