# CHECKS
- `python3 -I -B check_card.py`: every bar and square on the cards against the tables, the act row against 76 / 22 / 11 / 54 of 163,
  every crop's source file and every claim's page against its sha256. Planted faults (`--plant bar|crop|act|claim|hb3506`) each fail; HB 3506's bar is checked against the second count's row (4 of 73).
- tables/CONTROLS.txt: SB 53 against itself (all 100%); SB 53 shuffled (none at 90%, median 0); SB 3312 shuffled (none at 90%); SB 3312
  with Section 30's words reversed (no Section 30 unit at 90%); the act row equal to the posted count.
- The count run twice from scratch: the tables byte-identical.
- The second count (another program, from the rule alone): tables/second_count_comparison.tsv; LIMITS 4.
- claims.tsv: every passage found again by script on its saved page; searches.tsv: every search with a control that finds a hit and a planted term that finds none.
- The round's ladder (tests/ladder.py, outside the entry) runs all of these with a failing control at each level.
