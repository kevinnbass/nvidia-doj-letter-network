# Reproduce

Needs Python 3 with Pillow (fonts are in build/fonts).

1. `python3 -I build/counts.py` recomputes tables/counts.tsv from tables/cases.tsv.
2. `python3 -I build/build_card.py` draws cards/card_SF7_1_of_2.png and cards/card_SF7_2_of_2.png, their 430 and 390 pixel views, and
   tables/elements_*.tsv. It refuses to draw if a quotation is not in record/quotes.tsv, if a count disagrees with cases.tsv, if a card would
   be more than 1.25 times as tall as wide, or if any text is under 64 px.
3. `python3 -I build/ladder.py <an empty scratch folder>` runs the ladder (CHECKS.md).
4. The e-mail crops: save the images of the two posts named in crops/email_*.json, check their sha256, then run
   `python3 -I build/crop_screens.py <steipete image> <patomolina image> crops`.

For an agent: every number on the cards is a row of tables/counts.tsv, and every printed string is a row of tables/elements_*.tsv with its source.
To change a case, edit tables/cases.tsv and rerun steps 1 to 3.
