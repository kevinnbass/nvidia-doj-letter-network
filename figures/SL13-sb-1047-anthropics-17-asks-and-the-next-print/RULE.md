# RULE.md: how each of the 17 asks is read against the next print (fixed 2026-12-19 before tools/make_tables.py compared the prints)

Unit: one ask. The letter of July 23, 2024 prints 15 items (6 detailed on p. 5, 9 minor on pp. 6-7); two items hold two asks each (D3: eliminate the Frontier Model Division / give its threshold power to the Government Operations Agency; M4: exclude military or intelligence operations / remove the catch-all harm): 17 asks.

Compared: the bill body of the print of July 3, 2024 (the last print before the letter) against the print of Aug. 19, 2024 (the next print), the Legislature's official XML from its bulk file, struck text (xm-deletion_mark) removed, curly marks straightened, spaces joined.

THE PLACE (is the next print different where the ask points?): for each ask, the words at the place it names (column aimed_words of asks_at_the_next_print.tsv) are counted in the bill body of both prints. The place DIFFERS when the count changes; it is THE SAME IN SUBSTANCE when the count is the same. A second column says whether each July 3 paragraph at the place still stands word for word in the Aug. 19 print (D6 and M9: no, words changed elsewhere in the sentence; see LIMITS.md).

THE CLASS (how the place differs), three readings kept side by side: record Q1's reader (its RULE: taken out / changed as asked / in part as asked / another way / not changed) and the two readers of entry SL3 (kept, changed otherwise, changed in part as asked, changed as asked, taken out). Where they differ the STRICTER reading is drawn, in three classes:
- MADE AS ASKED: every reader says taken out or changed as asked at Aug. 19, 2024, or the co-supervisor's ruling places it there (D3a, D4, M2, M3).
- CHANGED IN PART OR ANOTHER WAY: the place differs and any reader says in part, otherwise, or another way (D1, D2, D3b, M1, M4a, M5, M6, M7, M8). D2 and M5 (one reader "as asked", another "in part") count as in part. M4a: no print excludes military or intelligence operations; other exclusions were added ("another way").
- NOT CHANGED: the place reads the same in substance (D5, D6, M4b, M9).
The build stops unless the classes are 4, 9 and 4 and every ask whose place differs is outside NOT CHANGED.

MARKERS: "Frontier Model Division", "price schedule", "perjury", and the control "within 72 hours" are counted in each whole print (the Legislative Counsel's Digest and the bill, struck text removed) and, apart, in the bill body alone; "covered model" must count above 0 in every print; the planted "Frontier Model Divisionx" must count 0.

AMENDED Dec. 19, 2026, round 2 (the co-supervisor's ruling on check Q1, task FIX Q2 ruling 1; the text above is kept as fixed): M4a is drawn NOT CHANGED, the stricter of the readers' verdicts (no print excludes military or intelligence operations; its place differs only because other exclusions were added). The classes are 4 / 8 / 5; the build stops unless they are, and unless every ask whose place differs is outside NOT CHANGED except M4a.
