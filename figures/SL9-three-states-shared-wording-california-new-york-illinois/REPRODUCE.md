# REPRODUCE

Needs Python 3 with Pillow and numpy, poppler-utils (pdftotext, pdftoppm), lxml.
1. The prints are in pages/ (INDEX.tsv: address, read time, status, bytes, sha256 of each). Check them: `sha256sum -c SHA256SUMS.txt`.
2. The count: `python3 -I -B tools/make_tables.py --scratch <empty folder>`. It runs build/count.py (cuts California's SB 53 XML, New York's S8828 and S6953-B and Illinois' Public Act into units; the SL4 entry's cutter), checks the cut equals tables/units_*.tsv, then build/measure.py (this entry's measure, written from OVERLAP_RULE.md) and writes tables/ and counts.tsv.
3. The claims: `python3 -I -B tools/make_claims.py --scratch <folder>` finds every passage again in its print and writes claims.tsv, dates.tsv and tables/numbers_side_by_side.tsv.
4. The crops: `python3 -I -B tools/make_crops.py --scratch <folder>` cuts each crop from the print rendered by pdftoppm at 300 dpi (crops/, a JSON beside each).
5. The cards: `python3 -I -B build/build_cards.py --out <folder>`.
6. `python3 -I -B check_card.py` checks the drawn numbers against counts.tsv.

FOR AN AGENT: start at tables/illinois_three_way.tsv and count its column three_way_at_THE_SAME_WORDS_90 to get 56 / 20 / 15 / 72. To see why one unit is classed so, take its best_california_uid and best_new_york_uid, read both units in tables/units_sb53.tsv and tables/units_ny2026_s8828.tsv, and apply OVERLAP_RULE.md sections 3 and 4 by hand. For a floor sentence, open the transcript in pages/transcripts/ at the printed page in tables/floor_words.tsv. Say "repeats the wording of" and "stands in the same words"; the dates order the laws and the words do not; nothing here says who wrote any text.
