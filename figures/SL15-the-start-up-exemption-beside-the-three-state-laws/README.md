# SL15: the start-up exemption beside the three State laws

What the pair shows, in six lines:
1. Anthropic's news page of Oct. 21, 2025, a statement of its chief executive, Dario Amodei: California's SB 53 "is written to exempt any company with an annual gross revenue below $500M—therefore only applying to the very largest AI companies." The next sentence: "Anthropic supported this exemption to protect startups and in fact proposed an early version of it." (claims S1, S2)
2. California's law (2025), like New York's (2026) and Illinois' (2026), draws a compute line (more than 10^26 operations, later fine-tuning included) and a revenue line (more than $500 million a year, with affiliates). A developer over the compute line is a "frontier developer" whatever its revenue.
3. The law puts 11 duty sentences on every frontier developer, whatever its revenue; 9 bind only developers over the revenue line. New York's: 7 and 11. Illinois': 10 and 19. Each law's civil penalty for these duties names only a large frontier developer.
4. Two of the "every" sentences in each law bind only a developer that chooses the federal-compliance route, and one of California's is a burden of proof in an employee's lawsuit: duties of conduct alone, 8, 5 and 8 (tables/stricter_count_duties_of_conduct.tsv).
5. California's committee analysis for the hearing of July 16, 2025 calls the first revenue line, $100,000,000, "a threshold recently referenced by Anthropic in its description of their transparency framework"; the line was $500,000,000 from the print of Sept. 2, 2025.
6. Print by print (tables/duties_under_the_revenue_line_print_by_print.tsv): duty sentences on a developer under the revenue line, July 17, 2025: 0; Sept. 2, 2025: 0; Sept. 5, 2025: 11; the law: 11. Anthropic's page "Anthropic is endorsing SB 53" is dated Sept. 8, 2025. The Legislature's files give each amendment's date and no author of an amendment: a date shows order, not authorship.

THE COUNT AND HOW TO RECOUNT IT: two readers, apart, sorted every sentence of the three laws that puts a duty on a developer (data/input/reader_1_duties_by_class.tsv, data/input/reader_2_duties_by_class.tsv). `python3 -I -B build/tools/match_count.py data/input/reader_1_duties_by_class.tsv data/input/reader_2_duties_by_class.tsv tables` matches their rows sentence by sentence and counts, law by law, the sentences BOTH class as binding every covered developer and those both class as binding only developers over the revenue line (tables/both_readers_counts.tsv). `build/tools/recount.py` counts again by another method (word sets); tables/recount_route_2.tsv agrees unit by unit.

THE PRINTS BY DATE AND HOW TO RECOUNT THEM: `python3 -I -B build/tools/duties_by_print.py . tables/duties_under_the_revenue_line_print_by_print.tsv tables/duty_sentences_print_by_print.tsv` reads each print's XML (deletion marks dropped), takes every sentence that puts a duty on a developer (a sentence with its list counted once; a "shall be deemed", "shall apply", "shall be provided" puts no duty), names its subject's defined class and that class's definition in that print, and sorts it under the revenue line (a class defined without it) or over it only. Every sentence it counts is listed in tables/duty_sentences_print_by_print.tsv. The stricter count: `python3 -I -B build/tools/stricter_count.py .`.

## Pictures (upload order)
- card_1_anthropic_says_the_law_exempts_any_company_under_500_million.png (1 / 3): Anthropic's statement of Oct. 21, 2025 as a marked crop (S1 and S2 whole); one row per law: the duty sentences binding every frontier developer (accent) and only the large (pale).
- card_2_californias_revenue_line_print_by_print.png (2 / 3): the committee's sentences of July 2025 as a marked crop; the framework's I.B, typeset whole; one row per print: the revenue line and the duty sentences on a developer under it; the dated line of Sept. 8, 2025; the 2026 report's heading.
- card_2_what_a_developer_under_the_revenue_line_must_still_do.png (3 / 3, round 1's file name kept): the duties under the revenue line in plain words with their sections; crops of New York 1422(3)(a) ("a frontier developer") and Illinois 10(d) ("a large frontier developer").

## Tables
- tables/both_readers_counts.tsv: law, measure, count, unit (route 1).
- tables/recount_route_2.tsv: law, both_every_covered_developer, both_only_over_the_revenue_line, pairs (route 2).
- tables/matched_rows.tsv: law, match_step, match_score, x1_row, x1_section, x1_class, x2_row, x2_section, x2_class, both_agree, sentence_as_x2_holds_it.
- tables/classed_differently.tsv: the matched sentence the readers class differently, with both classes.
- tables/one_table_only.tsv: law, reader, row, section, class, sentence (rows in one reader's table only).
- tables/duties_under_the_revenue_line_print_by_print.tsv: print, date, defined classes with their thresholds quoted, revenue line as printed, duty sentences under the revenue line, over it only.
- tables/duty_sentences_print_by_print.tsv: every duty sentence of those four prints with its subject and class.
- tables/stricter_count_duties_of_conduct.tsv: law, both_readers_every, left_out, duties_of_conduct, sections_left_out.
- tables/revenue_line_print_by_print.tsv: each California print with counts of "annual gross revenues", "($100,000,000)", "($500,000,000)", a control and a planted string.
- tables/small_company_words_search.tsv: search of the three laws for start-up and small-company words, with control and planted string.
- claims.tsv: every sentence used, the document, section or page, the saved copy, address, sha256, found_again, planted_control_found.
- counts.tsv; layout.tsv (every text on the cards with its size in px at 3000 wide; every crop with its x-height at 390); crops/ (each crop and its JSON); record/company_documents.tsv; pages/INDEX.tsv.
