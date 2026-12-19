# SF8: Anthropic's own count of the accounts it banned, half-year by half-year, and the bans it overturned on appeal (two cards)

The cards make one point from Anthropic's own Transparency Hub reports: Anthropic banned 11.4 million accounts in January - June 2026, by its
own count, against 1.45 million the half-year before (about 7.9 times); and in the first half of 2026 it overturned 42k bans on appeal, against 1.7k
the half-year before (about 25 times). Anthropic's own reason for the bans stands on card 2 beside them: Lydia Hallie's post of Dec. 16, 2026
("we're doing more to stop abuse on Claude, like account farms that resell access", "large-scale distillation, and cyberattacks"), and,
as its own line, her "Some legit accounts got caught in these". Every figure is drawn as Anthropic printed it, beside a crop of the report that prints it.
Post the two cards together: cards/card_SF8_1_of_2.png (banned accounts) and cards/card_SF8_2_of_2.png (appeals and overturns, then what comes next).

## The four reports (record/originals.tsv)
| half-year | Banned Accounts | Appeals | Appeal Overturns | report | last updated |
|---|---|---|---|---|---|
| July - December 2024 | 1.1M | 36k | 1.5k | Platform Security (PDF) | Feb 27, 2025 |
| January - June 2025 | 690k | 35k | 1.0k | System Trust and Reporting (PDF) | August 7, 2025 |
| July - December 2025 | 1.45 million | 52k | 1.7k | System Trust and Reporting (PDF) | January 29, 2026 |
| January - June 2026 | 11.4 million | 398k | 42k | System Trust and Reporting (web page) | July 23, 2026 |

The web page prints only the latest half-year; its links "July - December 2025 Reporting", "January - June 2025 Reporting" and
"July - December 2024 Reporting" point to the three PDFs at the addresses in record/originals.tsv.

## Every element and where it comes from
- Every drawn element is listed with its table, row and column in tables/elements_SF8_1_of_2.tsv and tables/elements_SF8_2_of_2.tsv (column `source`).
- tables/series.tsv: one row a half-year, the three figures exactly as printed (`*_as_printed`), their values (`banned`, `appeals`, `overturns`:
  1.1M = 1,100,000; 690k = 690,000; 1.45 million = 1,450,000; 11.4 million = 11,400,000; and so on), the period and the "Last updated" line as
  printed, the address and the sha256 of the saved report.
- tables/counts.tsv: every derived number with its formula (build/counts.py), and how the cards and texts say it ("about").
- Card 1: headline (series.tsv, 2026H1 and 2025H2, `banned_as_printed`); sub (counts.tsv, `banned 2026H1 / banned 2025H2`); four bars
  `bar_banned_<half>`, each drawn to scale (height = 1050 px x banned / 11,400,000), with the figure as printed above and the period as printed
  below; four crops `crop_banned_<half>` (crops/*_banned.png) with the report's "Last updated" line.
- Card 2: headline (series.tsv, `overturns`); sub (counts.tsv, `overturns 2026H1 / overturns 2025H2`); four bars `bar_overturns_<half>`
  (length = 1300 px x overturns / 42,000), each with the overturns as printed and "of <appeals as printed> appeals"; four crops
  `crop_overturns_<half>`; Anthropic's page of Dec. 18, 2026 (record/quotes.tsv `q_d14`, crop crops/d18_all_users.png); Lydia Hallie's post of
  Dec. 16, 2026 on the recent account bans, two rows: first Anthropic's reason (`lh_reason`, record/quotes.tsv `q_lh_reason`), then, set apart,
  "Some legit accounts got caught in these" (`lh_legit`, `q_lh1`); her whole post is a row of record/posts.tsv. The rest of her reason,
  "We're also banning more accounts that use Claude from a country we don't support, or that were created to get around a ban.", is `q_lh_reason2`.
- Crops: the three PDF crops are cut by build/crop_pdfs.py from the saved PDFs (their .json give the page and the clip in PDF points); the
  web page's crops (crops/h1_2026_*.png) and crops/d18_all_users.png were cut from the saved pages in a browser with scripts removed and network
  refused (their .json). The highlight is added; every letter is the original's.

## What the reports say the figures are
Each report sets two sentences beside the figures (record/quotes.tsv, `q_<report>_enforce` and `q_<report>_appeal`). From the July - December 2025
report on, the first reads "violated our policies, including our Usage Policy, Consumer Terms of Service or Commercial Terms of Service (as
applicable), or Supported Region Policy"; before, "violated our Usage Policy". No report gives reasons, shares, a breakdown or a count of
people. The Help Center lists three kinds of reason without numbers (`q_help_reasons`). See LIMITS.md.
