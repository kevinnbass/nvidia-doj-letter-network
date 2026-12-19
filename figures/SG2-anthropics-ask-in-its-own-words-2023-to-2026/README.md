# SG2: Anthropic's ask, in its own words, 2023 to Dec. 18, 2026

One card, `cards/card_SG2.png` (3000 pixels wide; views at 430 and 390 pixels wide in `views/`).

What the card says, first: in 2023 Anthropic's CEO told the Senate that law could require every AI model to pass tests before deployment; on Dec. 18, 2026 Anthropic said it supports government power to block model releases. The card ranks none of its three sentences; it sets them in the order of their dates.

Below the headline, three dated steps, each with who is speaking, the sentence word for word in large type, a crop of the original page with the same sentence highlighted, and the document's name beside the crop:

| Step | Date | Speaker | Document | The sentence on the card | Table, row, column |
|---|---|---|---|---|---|
| 1 | July 25, 2023 | Dario Amodei, CEO of Anthropic | written testimony to the Senate Judiciary Subcommittee on Privacy, Technology, and the Law, page 5 | "legislation could go further by mandating these tests for all models and requiring that they pass according to certain standards before deployment." | `tables/steps.tsv`, step 1, quote_on_card |
| 2 | July 7, 2025 | Anthropic | its page "The need for transparency in Frontier AI" | "Putting a Secure Development Framework transparency requirement into law would ... ensure that the disclosures (which are now voluntary) could not be withdrawn in the future as models become more powerful." | step 2, quote_on_card |
| 3 | Dec. 18, 2026 | Anthropic | its page "Expanding our safeguards on AI research" | "we support laws that would apply to every frontier developer, including us, with waiting periods of perhaps 60–90 days and government power to block training runs or model releases." | step 3, quote_on_card |

The count line, "3 years, 4 months from the first sentence to the last", is computed from the two dates (July 25, 2023 to Dec. 18, 2026; 1,242 days): `tables/counts.tsv`.

## Every mark and its one meaning
- Dark red bold words, underlined, inside a quoted sentence: the words of that sentence the card stresses (`tables/steps.tsv`, marked). Nothing else.
- Light red highlight with an underline on a crop: the sentence the card quotes, as it stands on the original page. Nothing else.
- The dark red second sentence of the headline: the Dec. 18, 2026 statement. Nothing else.
- Square dots and the thin grey line on the left: the three steps in the order of their dates. Nothing else.
- "...": words left out of a sentence; the full sentence is in `tables/steps.tsv`, full_sentence.

## Files
- `tables/steps.tsv` (each step: date, speaker, document, address, the saved page's sha256 and read time, the sentence on the card, the full sentence, the marked words, its crop), `tables/counts.tsv`, `tables/elements.tsv` (every text piece and mark as drawn, with the table, row and column it is read from).
- `record/`: one-row tables for each quoted page of anthropic.com (address, title, date, read time UTC, sha256 of the saved page, the sentence word for word); the page itself is not held here. `record/x_post_2134151355094782252.tsv`: the post of Elon Musk the card answers, as returned. `record/originals.tsv`: the government file held whole (the testimony PDF in `originals/`).
- `crops/`: the three crops and how each was cut (`.json`).
- `build/`: the card's build script, the crop script, the quote finder, the fonts and the ladder.

Tables are plain tab-separated text without quoting.
