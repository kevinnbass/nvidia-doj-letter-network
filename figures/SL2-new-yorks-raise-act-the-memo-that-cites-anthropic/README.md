# New York's RAISE Act: the sponsor's memo that cites Anthropic's eighteen months

What the figure shows, in five lines:
1. On Oct. 31, 2024 Anthropic's page "The case for targeted regulation" told governments to act on AI policy "in the next eighteen months" and called state regulation "a backstop if necessary" behind federal law.
2. The Memorandum in Support of New York's A6453-B (the RAISE Act; sponsor Bores; "REVISED 6/12/25"), on the New York State Assembly's own page, quotes that page, footnotes its address, says governments must put rules on frontier models in place "by April 2026 at the latest" and says "that requires urgent action in our 2025 session." Both houses passed the bill's Senate companion, S6953-B, on June 12, 2025.
3. Three state laws were then signed: California's SB 53 (Sept. 29, 2025), New York's RAISE Act (Dec. 19, 2025, Chapter 699; amended by Chapter 96 on March 27, 2026) and Illinois' SB 315 (July 6, 2026): 3 state laws signed within 21 months of Anthropic's page (Oct. 31, 2024 plus 20 months is June 30, 2026, before Illinois' approval; 20 whole months elapsed: counts.tsv), 2 of them inside its eighteen months.
4. Anthropic's 2026 Public Benefit Report says: "In 2025 and 2026, we worked with lawmakers to strengthen and pass California's SB 53, New York's RAISE Act, and Illinois's SB 315."
5. The memo cites and quotes Anthropic's page. Nothing in the record read says Anthropic asked the sponsor for anything (LIMITS.md).

## The pictures (upload order; one post)
1. `card_1_the_clock_eighteen_months_and_three_laws.png`: the point; one month bar from October 2024 to July 2026 with the eighteen months shaded and six dated steps an official page prints; three crops in the order of time, each one rectangle: Anthropic's page ("in the next eighteen months" marked); the memo's first two sentences, RE-WRAPPED to read on a phone (said on the card; "by April 2026 at the latest" and "urgent action in our 2025 session" marked); Anthropic's 2026 report, page 8 and page 9 (the sentence runs over the page break; "worked with lawmakers to strengthen and pass" marked).
2. `card_2_the_memos_footnote_and_the_page_it_points_to.png`: the memo AS PRINTED, in the page's own fixed lines, at the full width of the card: its head, its Anthropic paragraph (the second sentence marked), footnotes 8 and 9; a count panel of the memo's ten footnotes by host (Anthropic's page is the one source cited twice, note 8 and note 9, which prints Ibid).
3. `card_3_the_page_the_footnotes_point_to.png`: Anthropic's page of Oct. 31, 2024, the two passages the memo quotes from, in the page's order, each one rectangle under the heading the page prints above it: the "In the US" sentence with the sentence before it (what its "this" refers to), then the "backstop" passage.

How each crop's lines relate to its page: the memo on card 2 is shown as printed (the page's own lines, never re-broken); the memo excerpt on card 1 is re-wrapped (the same words in the same fixed-width face, the browser wrapping them at about 50 characters a line: crops/memo_rewrapped/CROPS.json); Anthropic's page on cards 1 and 3 is rendered at a narrow window, 360 CSS pixels wide, so its lines are the browser's own at that width (crops/company/*.json); the report's lines are its PDF's own (pdftoppm at 300 dpi).

## The tables
- `tables/dates.tsv`: step, date, what, claims, pages, as_printed (every dated step, with the claim ids whose passages print it).
- `claims.tsv`: claim, kind, document, page (address), date_as_printed, saved_copy, sha256, pdf_page, quoted_passage (as printed, curly marks kept), used_in, read_here.
- `counts.tsv`: count, value, unit, rule (every count by script, the rule stated).
- `tables/memo_names.tsv`: name_as_printed, kind, claims, sentences_of_the_justification_naming_it, sentence (every company and person the memo names, with the sentence; the fourth column counts the sentences of the memo's justification that name it).
- `tables/memo_footnotes.tsv`: note, as_printed, host, ibid (the memo's ten footnotes as printed; the count panel on card 2 is drawn from it and checked against counts.tsv).
- `tables/search_raise_before_signing.tsv`: document, date, role, file, sha256, hits for RAISE, New York, S6953, A6453, Bores, planted (the search behind LIMITS 6).
- `record/company_documents.tsv`: document, title, published_by, address, date_as_printed, saved_utc, sha256, bytes kept outside, claims (company documents are not in this entry).
- `pages/INDEX.tsv`: path, address, read_time_utc, status, sha256, bytes, what (the government pages, whole).
- `layout.tsv`, `cards.tsv`: what is drawn where (text, crop blocks, dated marks); the cards and their heights.
- `crops/`: every crop ONE rectangle cut once. `memo_shared/` (the co-supervisor's crops of the memo with CROPS.json and SHA256SUMS.txt, unchanged), `memo_marked/` (shared crop 2 with its second sentence marked, CROPS.json), `memo_rewrapped/` (card 1's re-wrapped excerpt, CROPS.json with the one style rule and the characters per line), `company/` (each crop of an Anthropic document with a JSON: document, address, sha256 of the saved copy and of the rendering, window width, passage, words marked, page, rectangle, how cut).

Credit for the official history files: AI Legislation Project, R-360 safeguards comparison.
