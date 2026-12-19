# SM2: the groups California names as the source of its AI safety bill, in the records of California, Illinois and New York

**The point.** California's Legislature names three groups as the source of SB 53: Economic Security California Action, Encode and Secure AI Project
(together, as source or sponsor, in 9 of the 14 analyses held). Two of them, Encode and Secure AI Project, stand in a
record that names the bill in all three States. 10 people are printed in-house for the same employer on both the Illinois and the New York
lobbying registers; 9 of them for those two groups. The Survival and
Flourishing Fund's own page recommends $899,000 for the two in its 2025 round.

Every row is a public record as printed: dates beside dates, names beside names, sums beside names. No record read prints who wrote any text.

## The cards
- `cards/card_1_the_count.png`: the organisations in two or three States' records, the three named sources first; one cell per State with the kind of record
  (filled mark: a record that names the bill; open mark: a registration with no bill). Count: 7 organisations in a record naming the bill in all three States.
- `cards/card_2_the_people.png`: the 10 people on both the Illinois and New York registers for the same employer, with the SB 315 witness slips they signed.
- `cards/card_3_the_funders.png`: the point first (one fund's page recommends $899,000 for Encode and Secure AI Project in 2025;
  the page names its funder); the Survival and Flourishing Fund's rows only, as bars to one scale (Secure AI Project: the fund's 1 row; Encode: the fund's 2 rows),
  each with year, recipient, purpose, amount and the page's label (recommended); under Secure AI Project's row, the revenue its Form 990-EZ for 2024 prints
  (tables/lake_irs_990ez_secure_ai_project.tsv: the IRS bulk e-file data, a database copy of the return); the fund's sentence that names "the Funder (Jaan Tallinn)"
  (crops/w4_sff2025_funder_line.png) above the fund's two rows of 2025 (crops/w2_sff2025_encode.png, crops/w3_sff2025_secureai.png: the row's six cells in the
  page's order (Source, Organization, Track Rec., Total Funding Rec., Receiving Charity, Purpose), one to a line: the page's style sheets are not saved); one line
  for the third group, whose parent's printed funders are of another kind (its two largest by sum and the count of the rest). No other funder of Encode or Secure AI
  Project stands on the card; all their rows are in tables/funders.tsv.
- `cards/card_4_in_their_own_words.png`: both groups' sentences on corporate funding, word for word, each introduced as its own page's words; Secure AI Project's
  "About" sentence; its team page's two phrases with the marked crop of that page (crops/w1_white_bio.png). The team page is the group's own account; no
  official page was read for the Senate post.
- `cards/card_5_a_name_beside_a_name.png`: two pages that print the same name, as marked crops with their labels and dates: the fund's 2025 sentence
  (crops/w4_sff2025_funder_line.png) and Anthropic's news page of May 28, 2021 (crops/w5b_anthropic_series_a_two_sentences.png: two sentences as the page prints them, the first clause marked; tables/name_beside_name.tsv). Nothing joins
  them but their place on the card. Card 4 could not hold this block within 1.25 (it would have been about 4,360 pixels tall), so it has a card of its own.
- `views/`: each card at 390 and 430 pixels wide.

## The tables
- `tables/presence.tsv` (one row per organisation, State and record line), `presence_rule.tsv` (the rule), `presence_counts.tsv` (the count).
- `tables/ca_source_by_analysis.tsv`: each analysis of SB 53 and each named group: source or sponsor printed, yes or no.
- `tables/people.tsv`, `people_base_rate.tsv`; `tables/funders.tsv`, `funders_totals.tsv`, `funders_base_rate.tsv`; `tables/own_words.tsv`; `tables/name_beside_name.tsv`; `tables/lake_irs_990ez_secure_ai_project.tsv` (build/q_returns.sql); `tables/timeline.tsv`.
- `tables/lake_*.tsv`: the register and tax-return rows as read from a database copy of the official registers (Cal-Access, the Illinois lobbyist register,
  the New York registrations, IRS Form 990 grant schedules); `tables/in_ca_lists_sb53.tsv`: the analyses' support and opposition lists, each found again in its file.
- `claims.tsv`: every sentence a card or a text may use and what it rests on. `pages/`: the governments' own files (INDEX.tsv). `record/third_party_pages.tsv`:
  the organisations' and funds' pages, one row each with the sentence used.
