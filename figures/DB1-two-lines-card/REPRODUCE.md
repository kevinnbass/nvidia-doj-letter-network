# Reproduce: the two lines card

Every step runs from this folder. Python 3.12 or later; steps 1 to 4 use the standard library only; step 5 needs Playwright for
Python (`build/requirements.txt`) and a Chrome browser. Nothing is fetched from the network; nothing is removed.

## What is in this folder
- `figure.png`: the card, 3000 by 3000 pixels. `figure.html`: the page it is rendered from (the fonts written into it).
- `record/words.tsv`: the four parties' words, and the framework's and the bill's sentences, as each source prints them and as this
  folder writes them, with the changes named. `record/definitions.tsv`: the two lines the card compares, with section, page and how
  each exponent was read. `record/posts.tsv`: the three posts' addresses and time stamps.
- `record.tsv`: every value the card uses, one row each, with its source. `elements.tsv`: every text drawn on the card.
- `quotes.tsv`: every quotation of this folder, whole, with whose words it is, its source and where this folder prints it.
- `sources.tsv`: every source, with its public address, its day, when it was saved and the sha256 of the saved copy.
- `claims.tsv`: the sentences of the card that are not quotations (the headline's two halves, the large mark, the foot and the
  labels' days), each with the rows it rests on and what its test checks.
- `LIMITS.md`: what cuts against the card. `CHECKS.md`: what each script printed.
- `build/`: the scripts (below), `build/card.tsv` (each text of the card as a frame of record ids) and `build/fonts/`.
- `MANIFEST.tsv`, `MANIFEST.sha256`: every other file with its sha256.

## Steps
1. `python3 -I -B build/make_record.py --folder <a new folder holding record/, build/, sources.tsv, claims.tsv, LIMITS.md>`
   makes `record.tsv`, `elements.tsv` and `quotes.tsv`.
2. `python3 -I -B build/check.py` tests the tables against each other (`CHECKS.md` says what it tests).
3. `python3 -I -B build/check_claims.py` tests `claims.tsv`.
4. `python3 -I -B build/build.py --outdir <a new folder>` writes `figure.html`.
5. `python3 -I -B build/build.py --outdir <a new folder> --render [--chrome <path>]` tests the layout in the browser and renders
   `figure.png`. `python3 -I -B build/reproduce.py --out <a new folder name> [--render]` runs steps 1, 4 and 5 into a new folder
   beside this one and compares every file they make with this folder's, byte for byte.

## The picture
figure.png sha256 `d80301390147619adc6e8b443b6aecd5fe18122c2e86f4b6a905737fee506373`, made with Chrome 158.0.8127.88 and the fonts of `build/fonts/`. `build/reproduce.py --render`, run
three times on the machine that made it, gave the same bytes (`CHECKS.md`). Another browser build may draw other bytes.

## Where the card's strings come from
Every quotation drawn is a row of `quotes.tsv`; `build/check.py` tests that each drawn quotation equals its row byte for byte, and
that each row is its source's printed words with the changes named in it: quotation marks and apostrophes made straight; an
exponent the source's text prints flat ("1025", "10-26") written "10^25" and drawn as a superscript (how each was read:
`record/definitions.tsv` and `LIMITS.md`, section 7); the footnote mark after "$500 million" left off; a cut, marked "...".
