# California's AI safety law of 2025 (SB 53) read against the 17 changes Anthropic's letter of July 23, 2024 asked of SB 1047

Recount the card's 9, 4 and 4 from ask_by_ask.tsv: take the rows whose column `group` is `ask` (17 rows) and count the column `drawn_class`: `as asked` 9, `in part` 4, `not as asked or no counterpart` 4. In a shell: `awk -F'\t' 'NR>1 && $2=="ask"{n[$15]++} END{for(k in n) print n[k], k}' ask_by_ask.tsv`. The three rows whose `group` is `framework point (p. 4)` are the letter's three-point framework, counted apart: 2 in part, 1 not as asked.

The kind of each ask (column `ask_kind`, added in round 2): `take out or loosen` where the letter's own verb, quoted in `ask_verb`, is Eliminate, Removing, remove or Lowering; `put in or change` for Introduce, assign, Modifying ... to clarify, Requiring, Setting, Replacing, Increasing, Narrow, Greatly narrow. The 8 asks of kind take out or loosen are all drawn as asked; they are 8 of the 9 as asked (counts.tsv). In a shell: `awk -F'\t' 'NR>1 && $2=="ask" && $15=="as asked"{n[$16]++} END{for(k in n) print n[k], k}' ask_by_ask.tsv`.

These verdicts are TWO READERS' READINGS by a fixed rule (RULE.md), written down before the reading; they are not a machine's count. The two readers worked apart and did not see each other's tables. Both verdicts and both readers' reasons stand side by side in every row; the column `stricter_verdict` takes, where the two differ, the verdict later in this list: AS ASKED, AS ASKED IN PART, NOT AS ASKED, NO SUCH POINT; `drawn_class` joins the last two.

## What the figure shows (five lines)
1. Anthropic's letter of July 23, 2024 ("SUPPORT IF AMENDED", signed by its State and Local Policy Lead; a copy hosted by DocumentCloud, a third party) asked for 17 changes to SB 1047. The letter prints 15 bullets (6 detailed, 9 minor; the minor list opens "such as"); two bullets each hold two asks, counted apart: 17 (record A7's cut).
2. SB 1047 was vetoed on Sept. 29, 2024 (official history). SB 53 was approved on Sept. 29, 2025 and chaptered as Chapter 138, Statutes of 2025 (official history). Anthropic's page "Anthropic is endorsing SB 53" prints "Published Sep 8, 2025".
3. On the stricter reading of each row, SB 53 is as the letter asked on 9 of the 17, as asked in part on 4, and not as asked or with no counterpart on 4. 8 of the 9 are asks to drop or loosen something; the law is as asked on them because it leaves them out.
4. Of the letter's three-point framework (p. 4), SB 53 holds two points in part; it holds no liability clause, the third point, which the letter calls "the core of the proposal".
5. SB 53 also holds duties the letter never asked for (beyond_the_letter.tsv).

## The pictures (upload order)
- card_1_the_count_17_asks_of_2024_in_californias_2025_law.png: the count; the 17 asks as marks in the letter's order, each labelled by what the letter asked and coloured by its drawn class; the line under the count gives the kind of the 9; the framework apart.
- card_2_the_letters_words_and_the_laws_words.png: two asks (17 and 14 on card 1) in the letter's printed lines and SB 53's sentences; under the 15-day sentence, one typeset line on paragraph (2) of 22757.13(c), the 24-hour rule (its whole sentence: claims.tsv G17).
- card_3_what_the_law_does_not_hold.png: the letter's third framework point and the sentence that calls it the core; the search "liab" in the three prints.

## The tables
- ask_by_ask.tsv: ask_id, group, card_label, the ask's sentence whole (straight marks), letter_page, what it wanted, sb53_section, SB 53's sentences whole (each found again by tools/make_tables.py in the official XML), the search with its control, reader_1_verdict, reader_1_reason, reader_2_verdict, reader_2_reason, stricter_verdict, drawn_class, ask_kind, ask_verb.
- counts.tsv: each reader's count, the stricter count, the drawn classes, rows the readers read alike, rows marked "a reader could differ", the asks by kind, and the 9 as asked by kind.
- searches.tsv: every term, its hits in SB 53's act, in SB 1047 as amended July 3, 2024 and as enrolled, and in SB 53's whole file with the Legislative Counsel's Digest; two planted controls that must find nothing.
- beyond_the_letter.tsv: duties SB 53 holds that the letter did not ask for, each with its sentence whole.
- claims.tsv: every quoted sentence (L: the July letter; A: the August 2024 letter; G: SB 53; E: Anthropic's page of Sept. 8, 2025; H: the official histories; K: the Legislature's analyses of SB 53 in 2025, cited in the notes) with its document, date as printed, page or section and the sha256 of the saved copy.
- dates.tsv: the dates the texts and cards use, each with its source.
- record/company_documents.tsv: the company documents cited (address, date as printed, sha256); they are not in this entry.
- crops/: every crop drawn on cards 2 and 3 (PNG) with a JSON saying how it was cut. layout.tsv: where each element stands on each card.
- pages/: the government documents whole (INDEX.tsv): SB 53's official XML and its plain rendering, the two SB 1047 prints, the two history rows, three of the Legislature's analyses of SB 53 (2025, .docx as published in the bulk file).
- RULE.md, LIMITS.md, CHECKS.md, REPRODUCE.md, check_card.py, build/, MANIFEST.tsv, SHA256SUMS.txt.

Credit for the history rows: AI Legislation Project, R-360 safeguards comparison.
