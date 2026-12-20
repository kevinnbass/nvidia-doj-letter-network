# Rebuild the card

Start in an empty directory with the contents of this entry. Keep its subdirectories intact. The standard build is offline and writes a separate directory named `rebuilt`.

## Software

The reference system used Linux, Python 3.14.4, Pillow 12.1.1 with FreeType 2.14.2, libraqm 0.10.4 and zlib 1.3.1. FreeType must support variable WOFF2 fonts. The additional crop check uses Poppler 26.01.0 with `pdftoppm` and `pdftotext`. The file checks use GNU coreutils. Dates on the card use English month abbreviations.

## Commands

Run the following lines in order from the entry's top directory with those programs available.

```sh
sha256sum --status -c SHA256SUMS.txt
python3 -IB build/build.py --out rebuilt
python3 -IB build/check.py --rebuilt rebuilt --self-test
python3 -IB build/capture.py --bill-pdf crops/bill.print.pdf --out rebuilt/recut
cmp crops/bill.png rebuilt/recut/bill.png
cmp crops/bill.json rebuilt/recut/bill.json
```

The first and last two commands are silent on success. The other lines print the following, in order.

```text
Rebuilt record.tsv, elements.tsv, layout.tsv and card_californias_proposed_wait.png
25 records, 19 elements, 23 claims, 31 layout rows
Rebuilt tables and image match byte for byte
18 altered examples rejected for the expected reasons
bill f9f1507af3a2fa63a5893f4fa7ba1c6701b19b1298d7732e4ea549e858e2b06b [2499, 10712, 5289, 214]
```

The reference build requires matching bytes for the three output tables and the PNG. Other text or image libraries can change glyph widths, line breaks, antialiasing and compression. The source table and element text must still match byte for byte. The checker reports any layout or PNG difference as a failure. To reproduce the original bytes after such a difference, use the reference libraries.

If a run stops, use the same commands again. The output directory is separate from the supplied card and tables.

## Inputs and output

- [Source register](sources.tsv) identifies the introduced print, its archive, the essay and the essay rendering. The digest on the bill row applies to the XML. The archive digest applies to the dated ZIP. The digest on the essay row applies to the saved HTML.
- [Government files](pages/SOURCE.tsv) lists the XML, the bill, author, version, history and analysis rows, their archive members, sizes and digests. The XML is the original bill text. The other files document the version and provenance. The analysis extract is a newline representing an empty selection.
- [Essay passages](record/third_party_pages.tsv) contains the retained selections. These are inputs. An entire copy of the essay and its printout are unnecessary for rebuilding the figure.
- [Source extraction](build/record.py) checks the government file hashes and essay metadata, reads the XML, normalizes whitespace, joins the excerpts and writes [the evidence table](record.tsv). It takes the blank and the proposed range from the corresponding passages. It reads the statutory `$1,000,000,000` threshold and displays it as `$1 billion`.
- [Editable wording](build/labels.tsv) and [drawing code](build/build.py) produce [the square card](card_californias_proposed_wait.png), [its text and emphasis](elements.tsv) and [line coordinates in pixels](layout.tsv). Separate phrases in the emphasis column use a vertical bar. The thin rules and equal-height terracotta lines separate content. They encode no quantity.
- [Inter](build/fonts/inter.woff2) and [Newsreader](build/fonts/newsreader.woff2) come with their [Inter](build/fonts/inter-license.txt) and [Newsreader](build/fonts/newsreader-license.txt) licenses.
- [The checker](build/check.py) tests [the claim links](claims.tsv) and the rebuilt output. [Checks](AUDIT.md) and [limits](LIMITS.md) describe the comparisons and qualifications. The [overview](README.md) summarizes the findings.
- [MANIFEST.sha256](MANIFEST.sha256) lists content hashes, byte sizes and file names. [MANIFEST.tsv](MANIFEST.tsv) lists the same files plus that inventory with the path first. [SHA256SUMS.txt](SHA256SUMS.txt) covers the payload and both manifests, omitting itself.

All TSVs are plain UTF-8 text with tab separators and a header. Quotation marks are literal. The government DAT files retain their source formatting. A dash in the claim table indicates a statement documented in the record alone.

## Check the passages

[The bill strip](crops/bill.png) and [the essay strip](crops/essay.png) each contain a continuous line from a print rendering. On the card each line wraps at a space and carries a translucent highlight. [Bill coordinates](crops/bill.json) and [essay coordinates](crops/essay.json) record the print hash, page, resolution, crop rectangle, split and highlighted span. The four rectangle values are left, top, width and height in pixels at the stated resolution.

[The supplied bill print](crops/bill.print.pdf) is a direct browser rendering of the saved XML using headless Chrome 159 with print headers and footers turned off. The print is a convenience copy. Use [the XML](pages/PRINT__2026-12-07__Introduced__version_99.xml) for the text and search for “after its model weights were last changed”. The last three commands use [the cropping program](build/capture.py) to repeat the bill extraction. The optional essay input to that program requires the specific offline print identified as P in the source register. The saved essay strip is included so the standard build can run without it.

To compare with the live sources, [open the legislative archive](https://downloads.leginfo.legislature.ca.gov/pubinfo_2027.zip) and look for the member named in the government file list, or [open the bill page](https://leginfo.legislature.ca.gov/faces/billTextClient.xhtml?bill_id=202720280SB27) and select the December 7, 2026 introduced version. For the essay, [open Amodei’s text](https://darioamodei.com/post/we-must-pace-the-frontier-part-2) and search for “perhaps 60 to 90 days initially”. Live files can change. Only matching hashes identify the same file versions.
