# Reproduce

Needs Python 3 with Pillow (fonts are in build/fonts); for the PDF crops, poppler (pdftotext, pdftoppm).

1. `python3 -I -B build/counts.py` recomputes tables/counts.tsv from tables/series.tsv.
2. `python3 -I -B build/build_card.py` draws cards/card_SF8_1_of_2.png and cards/card_SF8_2_of_2.png, their 430 and 390 pixel views, and
   tables/elements_SF8_*.tsv. It refuses to draw if a value of series.tsv is not its printed figure, if counts.tsv disagrees with series.tsv,
   if a quotation is not in record/quotes.tsv, if a card would be more than 1.25 times as tall as wide, or if any text is under 64 px.
3. `python3 -I -B build/ladder.py <an empty scratch folder> [--texts <folder of post texts>]` runs the ladder (CHECKS.md).
4. The PDF crops: download the three PDFs at the addresses in record/originals.tsv, check their sha256, then run
   `python3 -I -B build/crop_pdfs.py <2024H2 pdf> <2025H1 pdf> <2025H2 pdf> crops`.

For an agent: every number on the cards is a row of tables/series.tsv or tables/counts.tsv, and every printed string is a row of
tables/elements_SF8_*.tsv with its source. When Anthropic publishes the next half-year, add a row to series.tsv (figures exactly as printed),
add its crops, and rerun steps 1 to 3.
