# CHECKS

- The bill's duty was found again by script, word for word, in the printed bill (PDF text layer; no OCR) and in its XML text, both from govinfo.gov and held in `originals/`. The report's line was found again in its print page and its API page from lda.gov. A changed word planted in the duty must make the check fail (`build/ladder.py`, level 4).
- The report is checked to be Anthropic's own, for the third quarter of 2026, posted Oct. 20, 2026, from its API page.
- The three lines of money are added up again by the ladder's own code from the Congress study's published tables in `inputs/repo/` (gifts dated Jan. 1, 2025 or later), whose sha256 equal `inputs/repo/SOURCES.tsv`; they equal `tables/money.tsv`, the keeper's recount in `inputs/keeper/` and the card. Warner's rank among all members and the largest recipient are recomputed the same way. A changed dollar figure planted in the table, on the card or in README.md must make a check fail.
- The count of bill numbers in the report and its quarter's spending are recomputed from its API page; the bills too late for a filed report from `tables/six_bills.tsv`.
- The client counts in `tables/counts.tsv` are carried from the census of lobbying reports kept with the study; this entry does not hold that census and its ladder does not recount them.
- The card is no taller than 1.25 times its width; the ladder checks the card and its two views.
- The ladder passed three times running on the final bytes; its output is in LADDER_RUNS.txt.
- Not done: a reading by a person of the card at phone size beyond the builder's look at the 390 and 430 pixel views.
