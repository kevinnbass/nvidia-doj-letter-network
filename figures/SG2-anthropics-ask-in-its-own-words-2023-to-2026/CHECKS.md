# CHECKS

- Each quoted sentence was found again by script in its saved original: the 2023 sentence in the testimony PDF held here (its text layer; no OCR); the 2025 and Dec. 18, 2026 sentences in the saved pages of anthropic.com, whose sha256 and read times are in `record/`. A changed word planted in a quotation must make the check fail (`build/ladder.py`, level 4).
- The crops were cut from those same saved originals: each crop's `.json` gives the sha256 of the page or PDF it was cut from, and the ladder compares it with the step's.
- The span on the card is computed from the two dates by the build's table script and again by the ladder's own code.
- The card is no taller than 1.25 times its width; the ladder checks the card and its two views.
- No card element and no prose file of this entry carries a word that ranks the sentences; the ladder refuses one (such a word planted back into the card must make it fail; the list is in `build/ladder.py`, SUPER).
- The ladder (`build/ladder.py`) passed three times running on the final bytes; its output is in LADDER_RUNS.txt.
- Not done: a reading by a person of the card at phone size beyond the builder's look at the 390 and 430 pixel views.
