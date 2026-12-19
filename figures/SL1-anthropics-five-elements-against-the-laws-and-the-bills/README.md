# SL1: Dario Amodei's five elements of an AI safety law, against three state laws (New York's in its two signed texts), an earlier California bill and eight bills in Congress

## What you can ask
Paste the link to this folder into a chatbot and ask, for example (every answer is in ASK_THIS_TABLE.tsv, with the sentence of the law or bill word for word and its section):
1. What would S. 5856, the MONITOR Act, let the government do before an AI model is deployed?
2. Which of these laws and bills hold a waiting period before a new model is used to improve the next one?
3. Does California's SB 53, New York's RAISE Act or Illinois's SB 315 let any government body block a release?
4. What has Anthropic said, in its own documents, about each of these laws and bills?
5. What did New York's RAISE Act as signed in 2025 (S6953-B) say that S8828, signed in 2026, does not?

## What the entry holds (counted by script from the tables: tools/make_release.py)
- federal bills read whole, as introduced (selected bills found so far): 8
- state law texts read whole (three laws; New York in two texts): 4
- vetoed state bills read whole: 1
- laws or bills still pending: 0
- operative sentences quoted word for word: 20
- government texts held whole in texts_of_the_bills/: 13

The 8 federal bills are selected bills found so far, not a complete list: bills of the 119th Congress whose text, read whole as introduced, puts a duty on developers to test, evaluate or audit models or to submit them to evaluation, as the roster entry of this line chose them; other such bills exist. Bill metadata (sponsor, date, status) comes from the official BILLSTATUS files.

## What the figure shows, in five lines
1. Dario Amodei, Anthropic's chief executive, lists five elements an AI safety law should have ("We Must Pace the Frontier, Part 2", darioamodei.com, printed November 2026); Amodei calls it "an early outline of possible frontier AI legislation".
2. The rows: the three state laws Amodei writes Anthropic helped pass ("Policy on the AI Exponential", printed June 2026), New York's shown in both of its texts (S6953-B, signed Dec. 19, 2025, chapter 699; S8828, signed March 27, 2026, chapter 96, which repeals the article S6953-B added and enacts a new one); an earlier California bill, SB 1047 as enrolled in 2024 (vetoed Sept. 29, 2024); eight bills in Congress, each as introduced.
3. A full mark where a sentence of the text does what the element's own sentence asks, by the test stated in data/input/elements.tsv; a half mark where it does part.
4. Each of the three state laws: none in full (New York's in both texts). In part: California SB 53, Illinois SB 315 and New York's S8828 text one each; New York's S6953-B text two. SB 1047: none in full, two in part. S. 5856, the MONITOR Act: three in full (testing with approval, embedded evaluators, agency standards for deployment, not training), one in part.
5. No Anthropic page or statement names any of the eight bills. Its lobbying report for the third quarter of 2026 lists S. 5061 and H.R. 9925, without saying for or against.

## Pictures (upload order)
- card_1_the_grid.png: the grid (rows by elements), the count per row, Anthropic by document.
- card_2_helped_pass_in_amodeis_words.png: Amodei's "helping to pass" sentence and "It is time to go beyond transparency ...", marked on the rendered essay.
- card_3_new_york_the_2025_text_and_the_repeal.png: the bar on deployment in S6953-B (signed Dec. 19, 2025) and the repeal of that article in S8828 (signed March 27, 2026), marked on the printed bills.
- card_4 to card_6: the five elements, marked on the rendered essay.
- card_7 and card_8: the MONITOR Act's sentences behind its three full marks, marked on the printed bill.
A printed line too long for a card at a legible size is shown in two parts, one under the other; the pixels are the page's own.

## Tables
- ASK_THIS_TABLE.tsv: one row per law or bill: name, title, number, state or federal, sponsor as printed, introduced, status with its date and page; for each of the five elements, holds (yes, part, no) and the operative sentence with its section; what Anthropic has said, in the document's own verb, with addresses; where the whole text stands in this entry; how it was read.
- ANTHROPICS_FIVE_ELEMENTS.tsv: the five heads, each sentence, the test used here, the essay, its address and printed date.
- texts_of_the_bills/: the government texts whole (govinfo XML, the Illinois act's PDF, New York's two printed bills, California's two official XML files) with a plain-text copy made by script; INDEX.tsv gives each file's sha256 and address.
- data/input/elements.tsv, rows.tsv, cells.tsv (row, element, mark, words, section, sentence, page, why, pdf_page), searches.tsv (the words searched behind every empty cell, with a control and a planted phrase).
- counts.tsv: per row, group, full_marks, half_marks, pending_cells, of.
- claims.tsv: every mark, quotation, status and fact with its quoted passage, page and sha256.
- layout.tsv: every text, mark and crop drawn on the cards.
- pages/: the saved government pages cited (bills, acts, status and history records, the lobbying filing), with INDEX.tsv (address, read time, status, sha256, bytes).
- record/company_documents.tsv: the company documents quoted (Anthropic's pages, letters and report, the two essays of Dario Amodei, the post on X): title, who published it, address, date as printed, when the copy was saved, sha256 of the saved copy, the claims that quote it.
- crops/: every crop of a company document drawn on cards 2, 4, 5 and 6, each printed line as cut (PNG), with a JSON beside it saying the document, its address, the sentence marked, the rendered page and how it was cut.

Company pages are not in this entry: their quoted sentences, addresses, dates and sha256 are (record/company_documents.tsv, claims.tsv), and the crops on the cards are in crops/.

This comparison records what the bills say and what the cited documents say. It makes no finding about who drafted the bills.

How to rebuild: REPRODUCE.md. What the record does not show: LIMITS.md.
