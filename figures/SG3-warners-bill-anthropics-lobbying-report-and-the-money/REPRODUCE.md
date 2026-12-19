# REPRODUCE

From this folder, with Python 3 and Pillow (the fonts are in `build/fonts/`):

    python3 -I build/build_cards.py SG3 --entry

It draws `cards/card_SG3.png`, its views in `views/` and `tables/elements.tsv` from `tables/bill.tsv`, `tables/filing.tsv`, `tables/money.tsv` and the crops in `crops/`. It refuses a card taller than 1.25 times its width, a text under 64 pixels, a mark not inside its sentence.

To check everything (the rebuild into an empty folder, the money added up again from `inputs/repo/`, every quotation found again in `originals/`, planted faults):

    python3 -I build/ladder.py --scratch <an empty folder outside this one>

`build/textfind.py <saved file> "<quotation>"` finds a quotation again in a saved page or PDF (a "..." marks words left out; pdftotext reads a PDF's text layer). `build/crops.py` cut the crops: the bill's from `originals/BILLS-119s5061is.pdf`, page 15 (pdftoppm); the report's from `originals/lda_d0b9f104_print.html` (Playwright with Chromium, scripts removed, no network).
