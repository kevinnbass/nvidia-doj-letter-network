# Illinois' AI safety law, print by print, against California's SB 53

To recount "101 of 134": `python3 -I -B build/count_prints.py --out <folder> --scratch <folder>`, then read the row SB3312 of
`<folder>/prints_against_sb53.tsv` (units 134, the_same_words 101). Needs Python 3, poppler-utils (pdftotext). The rule is
OVERLAP_RULE.md (sha256 32aea87ee4eab9af9e510bed1620943353f6ad025a908f502ad5477b3ee6c723), the script build/overlap.py is the posted
entry SL4's, unchanged (sha256 bec09210ed91e780f4301b75ce9b94834874878419e73e3b36f6a9c95260d4d1).

Counted in every print: the whole new Act it would enact (sections that amend other Illinois laws left out); SB 3312's 134 include
its computing-consortium section (its duties part alone: 84 of 105). What the figure shows, in five lines:
1. California's Governor approved SB 53 on Sept. 29, 2025 (pages/california/CA-SB53-history.dat).
2. HB 4705, filed in the Illinois House Jan. 29, 2026 by Rep. Daniel Didech: 49 of its 149 sentences and numbered items stand in SB 53's words.
3. SB 3312, introduced in the Illinois Senate Feb. 3, 2026 by Sen. Mary Edly-Allen: 101 of 134; it called for a public cloud computing cluster "to be known as ILCompute" where SB 53 calls for one "to be known as "CalCompute."" (SB 3312 did not become law).
4. An amendment gave another Senate bill, SB 315 (filed Jan. 24, 2025), a new text; the share fell at its first two Senate floor amendments: No. 1 (May 11, 2026) 80 of 133; No. 2 (May 19) 76 of 166 (Nos. 3 and 4 not held, not counted); the law (Public Act 104-0538, approved July 6, 2026) 76 of 163.
5. HB 4705 and SB 3312 stand in the words of SB 53 as amended Sept. 5, 2025 (49 and 101), far less in those of its print of July 17, 2025 (15 and 33).
"The same words": 90% or more of a unit's words lie in runs of six or more words, in the same order, in one sentence of SB 53 as approved.

## The pictures (upload order)
- card_1_illinois_print_by_print_the_share_in_californias_words.png: the line of time, one row a print, its date and filer as the
  General Assembly's pages print them, a bar of its share in the same words, "n of N".
- card_2_calcompute_and_ilcompute.png: SB 53 Government Code section 11546.8(a) (set from the official XML) above SB 3312 Section
  30(a) (cut from the print, page 15, lines 6 to 9); the shared words shaded, the names not; the count of Section 30's 28 units.
- card_3_which_california_text.png: HB 4705 and SB 3312 against SB 53's prints of July 17 and Sept. 5, 2025; one sentence of the
  Sept. 5 print that is not in the July 17 print, beside its twin in SB 3312 (page 6, lines 3 to 5).

## The tables
- tables/prints_against_sb53.tsv: print, what, saved_as, units, the_same_words, mostly_the_same_words, partly, under_20_pct, same_words_pct_of_units, median_share_pct (card 1).
- tables/units_every_print_against_sb53.tsv: print, uid, section, n_words, unit, best_sb53_uid, sb53_section, share_pct, class (every unit of every counted print; class: the same words, mostly the same words, partly, its own = under 20% in SB 53's words; the unchanged script names that last class otherwise, and this entry's tables print "its own").
- tables/units_sb53.tsv: uid, section, n_words, text (SB 53's units).
- tables/against_two_california_prints.tsv: illinois_print, california_print, saved_as, california_units, illinois_units, the_same_words, share_ge_50 (card 3).
- tables/units_against_two_california_prints.tsv: each unit's share against the July 17 and Sept. 5 prints and the law, and whether it stands in the same words only from Sept. 5.
- tables/ilcompute_section_against_calcompute.tsv: SB 3312 Section 30, unit by unit, its best SB 53 twin and class (card 2).
- tables/second_count_comparison.tsv and second_count_differing_units.tsv: this count beside the second count, print by print, class by class, unit by unit. Card 1's HB 3506 row (4 of 73, the rule as written) is taken from the second count's columns of second_count_comparison.tsv; the script's 4 of 72 is LIMITS 4.
- tables/CONTROLS.txt: the count's controls.
- counts.tsv (every number of the cards and texts, by script), claims.tsv (every date, name and sentence, found again by script on its page),
  dates.tsv, searches.tsv (every search with its control), layout.tsv (every text, bar and crop drawn), crops/ (each crop and a JSON).
- pages/ with INDEX.tsv: the official prints, status pages, California's XML prints, the two floor transcripts, whole.
