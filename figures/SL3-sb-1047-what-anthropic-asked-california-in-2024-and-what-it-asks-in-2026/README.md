# SB 1047: what Anthropic asked California in 2024, and what it asks in 2026

## What the figure shows
1. On July 23, 2024, Anthropic's letter on California's SB 1047 (signed by its State and Local Policy Lead) asked: "Eliminate the Frontier Model Division (Section 11547.6)."
2. On Aug. 21, 2024, a letter signed by Dario Amodei, Anthropic's chief executive, said a prescriptive framework could make more sense "Down the road (perhaps in as little as 2-3 years)".
3. In June 2026 Amodei wrote: "It is time to go beyond transparency to more serious and binding regulation of AI." That is 22 whole calendar months after August 2024.
4. On Dec. 18, 2026, Anthropic's page said it supports laws with "government power to block training runs or model releases".
5. The essay's own reason is on card 2: "However, now the risks are clearly here."

This entry records what the letters, the bill's prints and the pages say. It makes no finding about who proposed any amendment.

## The pictures (upload order)
- card_1_the_timetable.png: the point; one bar of time from July 2024 to August 2027 with five round dated marks (orange: the August letter and the Dec. 18, 2026 page; black: the other documents; a key in the foot) and the span "2 to 3 years after the August letter"; three crops in the order of time (the July letter p. 5, the August letter p. 4, the Dec. 18, 2026 page), each one rectangle of the page's own ground with a hairline border; only the key words carry a translucent band (the July sentence whole; "(perhaps in as little as 2-3 years)" and "a prescriptive framework could make more sense"; "government power to block training runs or model releases").
- card_2_the_two_letters_and_the_reason_given.png: the July letter's 17 asks as 17 solid squares in the neutral ink (no square says what became of any ask); the August letter p. 1 (band over "halfway between our suggested version and the original bill: many of our amendments were adopted while many others were not" and "However, we are not certain of this"); its p. 3 sentence on the amended bill as a crop (band over "the FMD is eliminated"; the p. 3 sentences on what stayed are in claims.tsv, Q12 and Q13); the June 2026 essay in two crops apart (band over "now the risks are clearly here" and "It is time to go beyond transparency to more serious and binding regulation of AI."; the first crop carries no band); its footnote 2 (typeset); a foot with the veto as a dated line of the official history.

## The tables
- claims.tsv: every quotation the cards and the texts use: claim, document, date_as_printed, signed_or_written_by, page (a file of pages/ or, for a company document, its address), pdf_page, quoted_passage, sha256 of the saved copy, read_on_the_page, used_on, note.
- counts.tsv: what, count, unit, how_counted, recount (each count made twice by script).
- dates.tsv: what, date_as_printed, iso, kind_of_date (a signing date, a posting date, a month with no day), claim_or_page.
- july_letter_asks.tsv: the July 23, 2024 letter's asks, one row each (17 asks and its 3 framework points): ask_id, group, where_in_the_letter, ask_sentence_whole, pdf_page, what_it_asks, reason_given_whole, reason_pdf_page, found_on_the_page_by_script, document.
- august_letter.tsv: 30 sentences of the Aug. 21, 2024 letter: row, what_it_is, sentence_whole, pdf_page, found_on_the_page_by_script, document.
- ask_by_ask_through_the_prints.tsv: for each ask, the sentences the July 3, Aug. 19, Aug. 22 and enrolled prints hold, side by side (each found again in the print's XML by script), the marker searches with counts, a planted control, and two readers' verdicts: reader_verdict with reader_note (the record's reader: taken out, changed as asked, changed otherwise, kept), and second_reader_verdict with second_reader_sentence_where_the_readings_differ (the check of that record). These are two readers' readings of the prints, being checked, not findings. They differ on six asks: the second reader reads D2, D3b, M1, M5 and M7 as "changed in part as asked" (the first reader: changed as asked for D2 and M5, changed otherwise for D3b, M1 and M7) and M4a as not done, with other carve-outs added (the first reader: changed otherwise); the second reader's sentence for each stands in the row. No card, text or count uses either reading, and the record names no author of any amendment.
- record/company_documents.tsv: the company documents (two letters, two essays, two pages, two renderings, and the chief executive's post on X of Dec. 7, 2026, held as text only): address, date as printed, who signed or wrote it, sha256, where the saved copy is kept outside this entry.
- pages/INDEX.tsv: the government documents held whole in pages/california/ (the four prints, the history row, the veto message, the Senate floor analysis): saved_as, address, read_utc, status, sha256, bytes, what.
- layout.tsv: every text and crop drawn on the cards, with its place and size.
- crops/: each crop of a company document as cut (one PNG per printed line) with a JSON beside it (document, address, sha256, page, the sentences in the crop, the words marked, how it was cut); build/card.py KEY_WORDS names the words marked in each crop.

Credit: the official bill history row and the veto message are files of the AI Legislation Project, R-360 safeguards comparison.
