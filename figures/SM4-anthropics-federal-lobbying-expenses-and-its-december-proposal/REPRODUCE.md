# Reproducing the calculation and picture

Start in the directory containing this file. Check the distributed files before generating any new ones. These commands use local files only.

```sh
sha256sum -c SHA256SUMS.txt
python3 -IB filings/rebuild.py --check
python3 -IB check_record.py
python3 -IB check_card.py
```

The first command checks every file distributed here except the checksum list itself. [MANIFEST.sha256](MANIFEST.sha256) is the tab-separated inventory of the underlying files with sizes. [MANIFEST.tsv](MANIFEST.tsv) includes that inventory too.

The filing check reads each print form, compares it with its PDF, regenerates the quarterly amounts and defense activity, and checks each amount crop. The record check compares the source register, the three rows in [record.tsv](record.tsv) and the [claims](claims.tsv) with the evidence. The card check traces every element, checks the bars against the amounts and compares the four image regions to their originals.

## Rebuild the tables and graphic

Use new names for the output folders and file. The commands leave the originals in place.

```sh
python3 -IB filings/rebuild.py --output new-filings
python3 -IB check_record.py --output new-tables
python3 -IB build/render.py --out new-card
python3 -IB check_card.py --render new-card --output new-elements.tsv
cmp new-elements.tsv elements.tsv
cmp new-tables/claims.tsv claims.tsv
cmp new-tables/record.tsv record.tsv
cmp new-tables/sources.tsv sources.tsv
```

The renderer uses the saved inputs. [The data file](build/data.json) holds the periods, amounts, text and file hashes. [The renderer](build/render.py) sets the scales, type, colors, margins, marks and placement. It checks the data and source images before drawing. An intentional change to a source requires reviewing the corresponding entries in the data file and the data digest in the renderer.

[layout.tsv](layout.tsv) lists the bounding rectangle of each element in pixels measured from the upper left of the finished picture. For an image, the last four fields give the rectangle in the source. [elements.tsv](elements.tsv) identifies the claims that support each element. Both files use literal tabs between columns and keep quotation marks in the text. The figure uses Inter and Newsreader. Their font files and licenses are in [build/fonts](build/fonts/).

## Software and editions

The reference render uses Python 3.14.4, Pillow 12.1.1, FreeType 2.14.2 with WOFF2 support, libraqm 0.10.4 and zlib 1.3.1. The filing check uses Poppler 26.01.0. Different font or rasterizer versions may change image bytes.

The [filing instructions](filings/README.md) explain the browser prints. The [article instructions](article/README.md) show how to regenerate both marked excerpts from the saved HTML fragments. They also explain how to compare those fragments against the original pages and print if you have the matching editions. The complete third-party articles and print are outside this folder. The saved [unmarked print crop](article/proposal-print-p4.png) preserves the paragraph’s original line breaks.
