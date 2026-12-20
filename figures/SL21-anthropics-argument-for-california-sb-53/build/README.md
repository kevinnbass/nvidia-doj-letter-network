# Rebuild the SB 53 figure

Run this from the directory containing `build/` and `evidence/`. The output directory must be new or empty. The renderer refuses a directory that already contains files or folders.

```sh
python3 -I build/render.py --out rebuilt
cmp card_anthropic_sb53.png rebuilt/card_anthropic_sb53.png
cmp layout.tsv rebuilt/layout.tsv
```

The renderer uses Python and Pillow with FreeType, WOFF2 and RAQM support. The variable Inter and Newsreader fonts and their licenses are in `fonts/`. Different text rasterizers and PNG compressors can produce different bytes. For the reference environment see below.

The date and the Assembly floor designation come from the Legislature's index entry for analysis 393377, reproduced in `evidence/provenance.tsv`. The date refers to the analysis. The document also identifies the bill version as amended September 5, 2025.

The source is the paragraph beginning “These requirements” under “Arguments in Support.” In the original DOCX it is the paragraph at zero-based index 53 among all `w:p` elements in `word/document.xml`. The illustration leads with Anthropic's closing sentence about competition, followed by the opening sentence about existing practices. The larger quotations match those two complete sentences. Line breaks, emphasis and quotation marks were added for display.

The full paragraph below the two quotations retains the original order. It spans pages 4 and 5 in the standard PDF rendering. The illustration uses a single crop from page 4 of the second rendering, extended by one inch vertically at unchanged width. The page reference on the figure identifies that rendering. See `evidence/coordinates.json` for the marked words and both sets of line coordinates. The renderer scales the supplied marked crop proportionally with Lanczos resampling.

`render.py` contains the palette, font settings, line breaks and coordinates. It checks the source and the complete sentences before drawing. `layout.tsv` has literal tab separators with quotation marks treated as text. Coordinates are in pixels from the top left, with right and bottom edges excluded. The size column gives type size for text or width for a graphic. The crop rectangle excludes the surrounding mat.

Reference environment — Python 3.14.4, Pillow 12.1.1, FreeType 2.14.2, RAQM 0.10.4, zlib 1.3.1.
