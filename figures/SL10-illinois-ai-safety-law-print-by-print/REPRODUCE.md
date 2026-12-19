# REPRODUCE: from the public pages to the pictures

1. Get the pages listed in pages/INDEX.tsv (address, read time, sha256); check `sha256sum` against the index. The California prints are
   members of the Legislature's bulk file pubinfo_2025.zip. The two plain renderings of California's XML are made by this entry
   (tools/sb53_plain_html.py; build/plain_print.py; headless Chrome printing to PDF with the network blocked).
2. Count: `python3 -I -B build/count_prints.py --out tables_new --scratch scratch_new` (pdftotext -layout; the rule OVERLAP_RULE.md; the
   script build/overlap.py unchanged). Compare tables_new/ with tables/ (byte-identical).
3. Second count and numbers: `python3 -I -B tools/compare_second_count.py <the second count's folder>` (tables/second_count_*.tsv), then
   `python3 -I -B tools/make_counts.py` (counts.tsv, dates.tsv from the tables and the dates as printed; HB 3506's row from the second
   count's columns, the rule as written).
4. Claims and searches: `python3 -I -B tools/make_claims.py` (claims.tsv, searches.tsv; a miss stops). The company rows (Anthropic's page
   title, C01; two parts of a sentence of its "Risk Report: August 2026", page 170, C02 and C03, with a planted control) are checked only
   when the saved copies are given with --company; they are not in the entry.
5. Crops: `python3 -I -B tools/make_crops.py --scratch <folder>` (crops/; pdftoppm at 300 dpi; pdftotext -bbox-layout).
6. Cards: `python3 -I -B build/build_cards.py --out <folder>` (fonts in build/fonts with their licences).
7. `python3 -I -B check_card.py`.

FOR AN AGENT: start at tables/prints_against_sb53.tsv (one row a print) and tables/units_every_print_against_sb53.tsv (one row a sentence
or numbered item, with its best SB 53 twin and share). To ask "which sentences of SB 3312 stand in SB 53's words", filter print=SB3312 and
class="the same words". To ask which California print a sentence follows, read tables/units_against_two_california_prints.tsv. Every
date, filer and quoted sentence is a row of claims.tsv with the saved page and its sha256; the rule is OVERLAP_RULE.md, unchanged.
Say "repeats the wording of" or "stands in the same words as", never who wrote it: no page here says.
