# REPRODUCE

From this folder, with Python 3 and Pillow (the fonts are in `build/fonts/`):

    python3 -I build/build_cards.py SG2 --entry

It draws `cards/card_SG2.png`, its views in `views/` and `tables/elements.tsv` from `tables/steps.tsv`, `tables/counts.tsv` and the crops in `crops/`. It refuses a card taller than 1.25 times its width, a text under 64 pixels, a mark not inside its sentence.

To check everything (the rebuild into an empty folder, every figure recomputed, every quotation found again, planted faults):

    python3 -I build/ladder.py --scratch <an empty folder outside this one> [--pages <a folder holding the saved pages>]

`build/textfind.py <saved file> "<quotation>"` finds a quotation again in a saved page or PDF (a "..." marks words left out). `build/crops.py` (Playwright with Chromium for a web page, pdftoppm for a PDF) cut the crops: the testimony crop from `originals/amodei_testimony_2023-07-25.pdf`, page 5; the two web crops from the pages saved at the addresses in `record/`, whose sha256 each crop's `.json` gives. The web pages are not held here: fetch one, compare its sha256 with the record table's, or read the sentence there.
