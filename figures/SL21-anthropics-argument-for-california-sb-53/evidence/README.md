# Anthropic’s statement on California SB 53

The California Legislature's Assembly floor analysis of SB 53 dated September 11, 2025 prints the statement under “Arguments in Support” and introduces it with “Anthropic, writes in support:”. The analysis covers the bill as amended September 5, 2025. The language about existing practices and competition is Anthropic's account of the proposal. The document does not independently establish compliance or economic effects.

## Check the source

- Open `SB53_analysis_393377_2025-09-11.docx` for the complete original. The accompanying `provenance.tsv` reproduces its saved source index row, including the public bulk archive member, size and SHA-256. The Legislature's analysis identifier is 393377.
- In `standard.pdf`, page 4 shows the attribution, five numbered requirements and the first eight lines of the paragraph. Page 5 starts with the remaining eight lines and includes Anthropic's closing statement followed by “Arguments in Opposition”. Both PDFs here are local renderings of the DOCX.
- `attribution.png` is a separate crop of the heading and speaker on standard page 4. `support.txt` contains the entire support section. It uses the DOCX text with paragraph spacing normalized and the rendered list numbers restored. Compare the adjoining material in the complete analysis.
- Count all WordprocessingML `w:p` elements in `word/document.xml` in document order starting at zero, including those inside content controls. The heading is 43, the attribution 44, the five items 48–52, the pictured paragraph 53 and the next section heading 55.
- `coordinates.json` records the source paragraphs, both page layouts, words and bounding boxes, exact highlighted sentences and pixel rectangles. PDF coordinates are in points from the upper left. Pixel coordinates of the highlights are relative to the crop.

## How the image was made

LibreOffice Writer opened the original read-only and exported the standard 8½ × 11 inch rendering. For `extended.pdf` Writer increased only the page height in memory to 12 inches. It never saved a modified DOCX. The same 198 words occupy the same 16 lines, with the same horizontal positions. The extra height lets the paragraph fit on one page.

`paragraph53.png` is one continuous rectangle from page 4 of `extended.pdf`. Poppler rasterized the rectangle from (104, 377) to (541, 605) points at 504 dpi, producing 3059 × 1596 pixels. `paragraph53_marked.png` multiplies a translucent warm highlight over the first and final sentences. It preserves the intervening text, including the discussion of smaller companies. Neither image contains a retyped line or a join between pages.

## Rebuild offline

Run these commands from this directory. The first checks the archived files. The second recomputes the text, geometry and images from the saved DOCX and PDFs and checks the resulting bytes.

```sh
sha256sum -c SHA256SUMS
/usr/bin/python3 -I reproduce.py
```

To save a new set of outputs in an unused directory, run the following.

```sh
/usr/bin/python3 -I reproduce.py --output ../rebuilt-crops
```

To start from the DOCX, use an unused scratch path for the two PDF exports and Writer's isolated profile. The second command checks the regenerated crops against the originals. The renderings may have different PDF creation timestamps and identifiers.

```sh
/usr/bin/python3 -I export_pages.py ../new-writer-run
/usr/bin/python3 -I reproduce.py --pages ../new-writer-run
```

The image checks use Python 3, Pillow and Poppler's `pdftotext` and `pdftoppm`. Re-exporting the PDFs also needs LibreOffice Writer, Python UNO and compatible fonts. The reference environment used Python 3.14.4, Pillow 12.1.1, Poppler 26.01.0, LibreOffice 26.2.7.3, Liberation Serif 2.1.5 in place of Times New Roman, and Noto Serif. Different versions of the fonts, rasterizer or PNG encoder may change layout or bytes. Use the saved PDFs to check the exact reference layout.
