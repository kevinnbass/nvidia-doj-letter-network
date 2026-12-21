# Reading the figure

The large fraction compares current quarterly lobbying reports mentioning one or more of four proposals by number with all current reports screened for the eight selected clients. A House or Senate number for the same proposal counts once in that proposal's row. Every bar uses the same scale. The bottom row counts each matching report once across all four proposals, including reports that cite several.

The two columns show reports for Anthropic and for seven selected groups combined. Each count is a number of reports. The client field determines the column. The comparison measures what appears in the filing. It cannot establish a client's position on a proposal or the date of a lobbying contact.

Dario Amodei's November 2026 essay separately describes what he asked Congress to pass as part of the National Defense Authorization Act. The underlined sentence names MATCH, AI OVERWATCH and Chip Security. Remote Access Security belongs to the filing comparison. The figure makes no claim about a vote.

# Rebuilding

Run this command from the directory containing the figure, tables, record and pages folders.

```sh
python3 -I -B figure/build.py --out rebuilt_figure
```

The reference build uses Python 3.14.4 and Pillow 12.1.1 with FreeType 2.14.2, libraqm 0.10.4 and WOFF2 support. The Newsreader and Inter fonts and their licenses are in `figure/fonts/`. No download is needed for a rebuild. Use an empty output folder or a folder containing identical results.

The companion `verify.py` reads `tables/illustration.json`, the report, activity, reference, bill and total tables, and the client, label and essay records. It checks the listed reports against the saved LDA responses and recomputes the matches from the activity descriptions. It treats the four pairs of House and Senate bill numbers as search terms.

The build prints SHA-256 hashes and file names. Compare these four outputs with the files here.

* `record.tsv` links the labels and counts to the source tables and the essay. Report lists use filing UUIDs.
* `elements.tsv` identifies the record behind each text line, bar and marked crop. Both tables use UTF-8 tab-separated fields with CSV quoting. Coordinates are in pixels from the top left.
* `essay_marked.png` adds underlines to the unmarked crop in `essay.png`. The crop comes from page 4 of the saved print copy. The page number, crop rectangle, resolution, text, source address, retrieval time and hashes are in `essay.json`. Poppler pdftocairo 26.01.0 rasterized the crop.
* `figure.png` is the full image. The record must reproduce byte for byte. Different font or compression libraries can change text bounds and image bytes. In that case compare the element labels, values, source references, bar lengths and source passage, and inspect the new text layout.
