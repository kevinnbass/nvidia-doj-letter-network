# Rebuilding the tables and cards

Work in a fresh copy of this entry with Python 3, Pillow with variable-font support and the two bundled typefaces. The reference build used Python 3.14.4 and Pillow 12.1.1. The tables and figures can be built offline from the included files. Rendering differences in Pillow, FreeType or the PNG encoder can affect image hashes.

```sh
sha256sum -c SHA256SUMS.txt
python3 -I -B build/make_tables.py .
python3 -I -B check_card.py
python3 -I -B build/card.py .
sha256sum -c SHA256SUMS.txt
```

The table builder reads `data/input/` and the prospectus row C22 in `claims.tsv`. Its first lines give the rule. For 2023–24 it groups the second reader’s identical sentences within each document, normalizes spacing, punctuation and case, and matches the first reader by equality or containment of a passage at least 25 characters long. A direction survives only if every matching row agrees. For 2025–26 it filters the ledger’s agreed classes, with the contribution outside the tally. See `tables/ledger_disposition.tsv` for every ledger row and `tables/annual_positions.tsv` for every mark on card 1. `counts.tsv` names the table for each computed value.

The drawing script reads the tables, card labels, reader rows, quotations and source crops. `layout.tsv` records the coordinates, text, crop names and mark IDs. The 2024 column groups its cuts first to distinguish the 14 outlined marks. The embedded files in `build/fonts/` have accompanying licenses.

## Checking against the originals

Use the saved copies listed in `data/input/documents.tsv`. Set `OUTSIDE` to their containing directory, with the indicated relative paths preserved. The prospectus input is the text extract. Its table also records the original SEC HTML hash. The entry contains four government documents, the short source crops and their instructions. It omits full company files. Poppler supplies `pdftotext` and `pdftoppm`.

```sh
python3 -I -B check_card.py --outside "$OUTSIDE"
python3 -I -B check_card.py --outside "$OUTSIDE" --self-test
python3 -I -B build/crops.py --outside "$OUTSIDE"
```

The last command checks the existing crop files. In a working copy, add `--write` to regenerate them. The script matches each phrase on its specified PDF page, takes the word bounds from the PDF text layer, renders that rectangle at 600 dpi and adds an underline in a white margin below the original printing. Each JSON receipt includes the document hash, page, rectangle and SHA-256 of the unmarked RGB pixels. Regenerate the cards after regenerating the crops. To refresh the quotation receipts in a working copy, use `check_card.py --outside "$OUTSIDE" --write` and recheck the manifest. Never interpret a different copy of a source as a successful match.
