# SG3: Warner's bill, Anthropic's lobbying report, and the money

One card, `cards/card_SG3.png` (3000 pixels wide; views at 430 and 390 pixels wide in `views/`).

What the card says, first: Anthropic's own lobbying report names Sen. Mark Warner's bill to give the NSA access to a frontier AI model 21 days before its release. Then three things, in this order:

| On the card | Value | Table, row, column |
|---|---|---|
| 1. the bill | S. 5061, Secure A.I. Development Act of 2026; sponsor Sen. Mark R. Warner (D-VA); introduced July 21, 2026 | `tables/bill.tsv`, short_title, sponsor, introduced |
| its duty, word for word | "Not later than 21 calendar days before a provider introduces into interstate or foreign commerce a frontier artificial intelligence model, the provider shall make available to the Artificial Intelligence Security Center ... access to the frontier artificial intelligence model" (sec. 3(c)) | `tables/bill.tsv`, duty_on_card |
| crop of the printed bill | page 15 of the PDF from govinfo.gov, the duty highlighted | `crops/sg3_bill_s5061.png`; `originals/BILLS-119s5061is.pdf` |
| 2. the report | Anthropic's own lobbying report for the third quarter of 2026, posted Oct. 20, 2026 at lda.gov; its line "S.5061 - Secure A.I. Development Act of 2026; provisions related to Artificial Intelligence" | `tables/filing.tsv`, period, posted, line_on_card |
| crop of the report's page | the line highlighted on the report's print page at lda.gov | `crops/sg3_lda_report.png`; `originals/lda_d0b9f104_print.html` |
| 3. the big number | $137,600 from Anthropic's side to Mark Warner since Jan. 1, 2025 | `tables/money.tsv`, total |
| its three lines | Anthropic employees $133,100; Anthropic's PAC $2,500; lobbyists on Anthropic's reports $2,000 | `tables/money.tsv`, employees, anthropic_pac, lobbyists |
| the foot | the dates each line runs to: employees, reports received through Dec. 9, 2026; the PAC, its gifts through Sept. 30, 2026; lobbyists, their reports through June 30, 2026 | `tables/money.tsv`, employees_reports_through, pac_gifts_through, lobbyists_reports_through |

The money is three lines of the Congress study's published tables, held here in `inputs/repo/` (each file's repository path and sha256 in `inputs/repo/SOURCES.tsv`); the ladder adds them up again. `inputs/keeper/` holds the study keeper's recount of the same lines, which the three lines equal to the cent.

## Every mark and its one meaning
- Dark red bold words, underlined, inside the duty or the report's line: the words the card stresses. Nothing else.
- Light red highlight with an underline on a crop: the words the card quotes, as they stand on the original page. Nothing else.
- Dark red words of the headline: how long before release the bill sets the duty. Nothing else.
- The numbers 1, 2, 3 at the left: the order to read the card in. Nothing else.
- The three squares beside the three lines: the three kinds of money, from darkest (employees) to lightest (lobbyists). Nothing else.
- "...": words left out of the duty; the full text is in `originals/`.

## Files
- `tables/`: `bill.tsv`, `filing.tsv`, `money.tsv`, `counts.tsv`, `six_bills.tsv` (the six bills of the sister card's main set and the dates they were introduced), `elements.tsv` (every text piece and mark as drawn, with the table, row and column it is read from).
- `originals/`: the government files held whole: the bill as introduced (PDF and XML, govinfo.gov), the report's print page and its API page (lda.gov). `record/originals.tsv` gives each file's sha256, address and read time.
- `crops/`: the two crops and how each was cut (`.json`).
- `inputs/repo/`, `inputs/keeper/`: the money, as above.
- `build/`: the card's build script, the crop script, the quote finder, the fonts and the ladder.

Tables are plain tab-separated text without quoting.
