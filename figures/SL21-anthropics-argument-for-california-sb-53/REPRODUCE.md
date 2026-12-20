# Reproduce the card and the evidence

Use the directory containing this file as the working directory. The supplied analysis, fonts and both PDF renderings let the ordinary build run offline. Python 3, Pillow, FreeType with WOFF2 support, RAQM, Poppler and GNU coreutils are required. The [figure instructions](build/README.md) and [rendering instructions](evidence/README.md) list the reference versions.

## Run the checks

Use new output directories. Each of the following commands must exit successfully.

```sh
sha256sum --status -c SHA256SUMS.txt
python3 -IB evidence/reproduce.py
python3 -IB build/render.py --out rebuilt
python3 -IB build/check.py --render rebuilt
python3 -IB build/check.py --render rebuilt --tables newtables
cmp newtables/sources.tsv sources.tsv
cmp newtables/record.tsv record.tsv
cmp newtables/claims.tsv claims.tsv
cmp newtables/elements.tsv elements.tsv
```

The crop program re-reads the original DOCX. It checks the support section against the standard rendering, compares each line with its counterpart in the extended rendering and rebuilds the crops, marks, text and coordinates. The renderer produces the PNG and layout. The checker compares every output byte with the supplied figure and tables. Successful comparison prints the following two lines.

```text
Both quotations, the full paragraph, five highlighted spans and all 21 layout elements match.
Evidence tables 4
```

Run the [additional Writer export](evidence/README.md) to regenerate both PDFs from the DOCX. This step needs LibreOffice Writer and Python UNO. The two PDFs can contain creation times and document identifiers. Compare the resulting text, coordinates and pixels. Differences in font files, glyph shaping, antialiasing, page layout or PNG compression can change the reproduced output. Use the reference environment for exact comparisons.

## Inputs

The original [analysis](evidence/SB53_analysis_393377_2025-09-11.docx) came from the [California Legislature’s 2025–26 bulk archive](https://downloads.leginfo.legislature.ca.gov/pubinfo_2025.zip). The [saved database row](record/BILL_ANALYSIS_TBL.dat) is the row for analysis 393377 in the archive's BILL_ANALYSIS_TBL.dat. The file retains the original delimiters and newline. Field 2 gives the bill identifier. Fields 6, 8 and 9 give the category, analysis date and amendment date. Field 11 names the DOCX member. The archive at the public address may change. Compare hashes in [sources.tsv](sources.tsv) before using a fresh download. The [source index](evidence/provenance.tsv) retains the original collection's relative name for the same DOCX.

The [evidence table](record.tsv) uses zero-based indices for all WordprocessingML `w:p` elements in `word/document.xml`. Read all `w:t` runs in order in each paragraph. Remove only outer whitespace. List numbers added by Writer appear in [the complete support section](evidence/support.txt). The source divisions explain why paragraph 53 is one paragraph even when it spans two pages.

## Editing and reading the tables

The [renderer](build/render.py) holds the fonts, colors, line breaks and positions. The [crop program](evidence/reproduce.py) records the source rectangles and the word positions for highlighting. The [checker](build/check.py) reconstructs the four evidence tables and links the display to the analysis. The [claims](claims.tsv) give the source for the [visible elements](elements.tsv). Rules and bars are decorative.

Read the UTF-8 TSV files with literal tabs and no CSV quote processing. For example, use `csv.DictReader(file, delimiter="\t", quoting=csv.QUOTE_NONE)`. This keeps every quotation mark literal, including marks at the start of a line. [layout.tsv](layout.tsv) lists the 21 display elements. Coordinates are measured from the top left.

The [first inventory](MANIFEST.sha256) covers the payload. The [path-first inventory](MANIFEST.tsv) also includes that first inventory. The [checksum list](SHA256SUMS.txt) covers everything except itself.
