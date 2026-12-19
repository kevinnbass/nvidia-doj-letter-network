# SF7: whom Anthropic's rules have cut off or blocked, case by case, by tie to a rival AI company (two cards)

The cards make one point: since June 2025, six companies and people have said Anthropic cut off or blocked their work with its AI, and three of
those six had no tie to a rival AI company. A seventh case, xAI, is known through a reporter's view of a staff message. Of all seven cases, four are
tied to a rival AI company by the record (Windsurf, OpenAI, xAI, Peter Steinberger) and three are not (Belo, Tim Sweeney, a paying subscriber).
Each case is one row in date order: the date, who, what happened in that party's own words (or a named outlet's words), the reason Anthropic gave
where the record has one, and what came back. Under the roster, Anthropic's page of Dec. 18, 2026 says its next blocks "will apply to all users by default".
Post the two cards together: cards/card_SF7_1_of_2.png (headline, count panel, June 2025 to Jan. 2026) and cards/card_SF7_2_of_2.png (Apr. to Dec. 2026, then Dec. 18).

## Every element and where it comes from
- Every drawn element is listed with its table, row and column in tables/elements_SF7_1_of_2.tsv and tables/elements_SF7_2_of_2.tsv (column `source`).
- Cases: tables/cases.tsv, one row per case (C1 to C7). The roster prints `date_shown`, `who`, `whose_words`, `tie_line` (C4 only), `words_card`
  (a stretch of the quotation `words_key` in record/quotes.tsv), `reason_line`, `back_line` and the crop named in `crop`.
- Tie to a rival AI company: columns `tied_to_rival` (yes/no) and `tie_source` (the key in record/quotes.tsv of the sentence that says so):
  - C1 Windsurf: q_ws5 (WS-5), Anthropic co-founder Jared Kaplan, as TechCrunch reported: "I think it would be odd for us to be selling Claude to OpenAI".
  - C2 OpenAI: q_oc7 (OC-7), TechCrunch: "Anthropic rival OpenAI".
  - C3 xAI: q_xa1 (XA-1), the co-founder's Slack message as the reporter saw it: "for all its major competitors".
  - C4 Peter Steinberger: q_oc7 (OC-7), TechCrunch: "given that Steinberger is now employed by Anthropic rival OpenAI".
  - C5 Belo, C6 Tim Sweeney, C7 @synthwavedd: no sentence of the record ties them to a rival AI company (`tied_to_rival` = no).
  - A press report that Windsurf had been acquired by OpenAI (OfficeChai, q_ws10) is in record/quotes.tsv; it is not the tie source and not on the cards.
- Rule changes drawn between rows: tables/marks.tsv (`drawn` = yes: M1, Sept. 15, 2025; M2, Nov. 12, 2026, is listed but not drawn).
- Numbers: tables/counts.tsv, computed by build/counts.py from tables/cases.tsv:
  - "six" in the headline: `cases counted in the headline` = C1 C2 C4 C5 C6 C7, each of which said so itself: in its own post, or, for OpenAI,
    through its spokesperson as WIRED reported.
  - "Three of them" in the headline: `headline: no tie to a rival` = C5 C6 C7.
  - "seventh" and "All 7 cases": `cases`. The 7 includes C3, xAI, the only case known only through a reporter.
  - The count panel: 4 = `tied to a rival AI company, by the record` (C1 C2 C3 C4); 3 = `no tie to a rival in the record` (C5 C6 C7).
  - Access back: `access back, as the press reported` 3 (C1 C4 C5), `access kept in part, as Anthropic said` 1 (C2), `access back not stated` 3 (C3 C6 C7).
- Quotations: record/quotes.tsv. Each row gives the exact words, the speaker, where (own post, or "as <outlet> reported"), the date, the address and
  the sha256 of the saved copy it was found in. X posts are one-row records in record/posts.tsv. The saved originals are listed in record/originals.tsv.
- Crops: crops/email_steinberger.png and crops/email_belo.png are cut from the screenshots the two parties posted
  (https://x.com/steipete/status/2042615534567457102 and https://x.com/patomolina/status/2045254152377323970), with a highlight added over
  "As a result, we have revoked your access to Claude." crops/d18_all_users.png is cut from https://www.anthropic.com/news/expanding-safeguards-ai-research.
  Each crop has a .json giving its source sha256 and box.
