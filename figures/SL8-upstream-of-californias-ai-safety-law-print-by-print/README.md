# Upstream of California's AI safety law, print by print (SL8)

How to recount the headline numbers:
- 7 of 18 and 15 of 18: in tables/framework_point_by_point.tsv count the rows (18 points of Anthropic's framework); 15 have drawn_verdict IN THE LAW (8) or IN THE LAW IN PART (7); of those, 7 have drawn_first_print P05 (the print dated July 8, 2025). The drawn columns take, for each point, the weaker verdict and the later first print of the two readers (reader_a_*, reader_b_*).
- 4 of the 7: of the 7 rows with drawn_first_print P05, 4 have report_20250617_holds yes AND report_20250617_holds_reader_b yes (II.A, III.A.1, III.A.2, III.B); reader A alone 5 (adds II.C.2). counts.tsv fw_first_P05_in_report_both, fw_first_P05_in_report_reader_a.
- The revenue line: searches.tsv S6-P01 to S6-P10 count "annual gross revenues" in each print: 0 in the print of July 8, 2025 (control "safety and security protocol": 7), 1 in the print of July 17, 2025; claims Q-B3, Q-B3s, Q-N2, Q-N4.
- 122 of 207: in tables/first_print.tsv count the rows (207 sentences and numbered items of the law as chaptered); 122 have first_print_the_same_words P08 (the print dated Sept. 5, 2025); 41 have P02, P03 or P04 (before June 17, 2025).
- Every count of the cards and texts is in counts.tsv, with how it is computed; tools/make_tables.py writes it from the tables.

What the figure shows (five lines):
1. Anthropic posted a two-page "Proposed Frontier Model Transparency Framework" with 18 numbered points; its page prints "Published Jul 7, 2025".
2. California's SB 53 was amended in the Assembly on July 8, 2025; that print is the first to hold 7 of the 18 points (by the stricter of two readers).
3. The law as chaptered (approved Sept. 29, 2025) holds 15 of the 18 whole or in part; 3 not.
4. The Assembly Privacy and Consumer Protection Committee's analysis of the July 8 print, for its hearing of July 16, 2025, says the author agreed to amendments that add a revenue line, "a threshold recently referenced by Anthropic in its description of their transparency framework"; the line first stands in the print of July 17, 2025 (the July 8 print does not hold it). The same analysis says: "This bill seeks to implement the recommendations of the Working Group Report."
5. The Legislature's analyses name the bill's source (or sponsors) as Economic Security California Action, Encode and Secure AI Project; none names Anthropic as source or sponsor; two Assembly analyses of September print Anthropic's letter in support, and one of them lists "Anthropic Pbc" in its registered support.

This entry records what stands in which document on which date and what the Legislature's analyses say. It makes no finding about who wrote or proposed any text.

## The pictures (upload order)
1. card_1_the_line_of_time_the_framework_points_by_print.png: the line of time, January to September 2025; each square is one framework point, set at the print where it first stands; the grey bars are the law's sentences and numbered items by the print where they first stand in the same words.
2. card_2_the_legislatures_own_words.png: three passages of the analyses, cut from the Legislature's .docx files rendered unchanged to PDF.
3. card_3_the_frameworks_point_and_the_bills_sentence.png: two framework points (IV.A, IV.C), each above the print in which both readers find it first (July 17, 2025); the foot says the July 8 print already holds a bar on false or misleading statements about catastrophic risk.

## The tables
- tables/prints.tsv: the ten prints (label P01-P10, date, kind, units, words, sha256).
- tables/first_print.tsv: each of the law's 207 units with the first print holding it in the same words (its_date_same_words, its_kind_same_words), the first holding it mostly (its_date_mostly, its_kind_mostly; the count run names these columns its_date and its_kind twice, the entry's copy renames the header only), its share in each print, its best share in SB 1047 as enrolled, the report and the framework.
- tables/first_print_counts.tsv: those firsts counted by print and by date cut.
- tables/shares_by_print.tsv, tables/second_measure.tsv, tables/count_controls.txt: each print against the framework, the report, SB 1047 and a control bill (S. 5856); five-word sequences; the controls.
- tables/framework_point_by_point.tsv: the 18 points, both readers side by side (verdict, first print), the drawn verdict and print, the marker check, whether the report holds the point. Reader A's and reader B's whole tables: tables/reader_a_framework_point_by_point.tsv, tables/reader_b_framework_point_by_point.tsv.
- tables/framework_count.tsv: the count of the drawn columns.
- tables/beyond_the_framework_reader_b.tsv: what the law holds that the framework does not ask for, reader B's list.
- tables/framework_units_against_the_law.tsv: the framework's 20 units against the law by the wording rule (all 0).
- tables/analyses.tsv, analyses_summary.tsv, authors_and_history.tsv, beyond_the_framework.tsv (and .md), analyses_checks_of_the_record.txt: the record's tables of the 14 analyses, the authors and history, what the law holds that the framework does not ask for.
- tables/units_sb53_of_the_posted_entry.tsv: the law's units as the posted entry SL4 cut them (the count checks it reads the same 207).
- claims.tsv: every quotation, found again by script in its document. counts.tsv. dates.tsv. searches.tsv: the searches of the analyses (S1-S5) and of the prints (S6, the revenue line), with controls. layout.tsv: every text, square, bar and crop drawn.
- record/company_documents.tsv: Anthropic's three documents (address, date as printed, sha256; the copies are not in this entry). crops/: every crop as cut, with a JSON.
- OVERLAP_RULE.md (the wording rule, unchanged; OVERLAP_RULE.sha256), RULE_POINT_BY_POINT.md (the point rule both readers applied).
- pages/: the government documents whole (pages/INDEX.tsv). build/: the scripts. tools/: the scripts that make the tables and crops.
