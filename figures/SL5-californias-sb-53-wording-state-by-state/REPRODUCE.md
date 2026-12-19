# REPRODUCE

Needs Python 3 with Pillow, numpy and lxml, and poppler-utils (pdftotext, pdftoppm).

1. The official files are in pages/ (INDEX.tsv gives each address, read time, sha256). Fetch them again from the addresses and compare the sha256.
2. The count: `python3 -I -B build/count_states.py --out <folder>` writes units_<bill>.tsv, overlap_<bill>_against_sb53.tsv, COUNTS_THIS_ENTRY.tsv, SECOND_MEASURE_THIS_ENTRY.tsv and CONTROLS.txt. It loads build/overlap.py (the published entry's script) without running its own main, and reads each print as DENOMINATOR_RULE.md says.
2a. Round 2: the same run reads Massachusetts S.3228 (pages/bills/MA-S3228-senate-text-2026-07-24.pdf, 337 pages) over its SECTION 164 only, printed lines 3208 to 3664 (four-digit line numbers), counts SECTION 164's enacting sentence and its CHAPTER 93M as the frontier part, and also writes overlap_MA_S3228_against_MA_S2630.tsv (S.3228's part against S. 2630's part, the same measure).
2b. The sensitivity run: `python3 -I -B build/count_states.py --out <folder2> --swaps analogous` (each State's name and office swapped as New York's are; LIMITS.md 2).
3. The tables: `python3 -I -B tools/make_tables.py <folder> <folder2>` writes counts.tsv, sentences_side_by_side.tsv and tables/.
4. The claims: `python3 -I -B tools/make_claims.py --sources <folder of the saved company copies>` finds every passage again on its page and writes claims.tsv.
5. The crops: `python3 -I -B tools/make_crops.py` (each print page rendered by pdftoppm at 300 dpi; whole printed rows; a printed row too long to read at 390 px wide is cut once in two, the parts in the order printed).
6. The cards: `python3 -I -B build/build_cards.py --out <folder>`; then `python3 -I -B check_card.py`.

FOR AN AGENT: start from sentences_side_by_side.tsv; each row is one sentence or numbered item of a bill with its closest SB 53 sentence and the share of its words in shared runs of six or more words. Filter part = "frontier part (counted)" and count the classes per bill; the totals must equal counts.tsv. To test a reading of the rule, change the sensitivity swaps in build/count_states.py (SWAPS_BY_BILL, used with --swaps analogous) and rerun steps 2, 2b and 3; LIMITS.md points 2, 3 and 5 give the counts under the other readings.
