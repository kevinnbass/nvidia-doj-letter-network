# Anthropic’s federal lobbying reports for January through September 2026

The three LD-2 reports list Anthropic as both the registrant and its own client. Each checks Method A on line 14. Line 13 reports the organization’s lobbying expenses for the entire quarter, across all issue areas.

| Official print form | Signed | Line 13, page 1 | DEF in the saved PDF |
|---|---|---:|---:|
| [Q1](https://lda.gov/filings/public/filing/90cc74f3-1bd5-40c1-bba0-8d6e00fbb200/print/) | April 20, 2026 | $1,560,000.00 | [p. 4](ld2_q1.pdf#page=4) |
| [Q2](https://lda.gov/filings/public/filing/812e5787-90df-48ef-a801-500468d63047/print/) | July 20, 2026 | $1,970,000.00 | [p. 4](ld2_q2.pdf#page=4) |
| [Q3](https://lda.gov/filings/public/filing/d0b9f104-2212-4fcc-8304-5c978c366768/print/) | October 20, 2026 | $2,110,000.00 | [p. 6](ld2_q3.pdf#page=6) |
| **Sum of the reported amounts** | | **$5,640,000.00** | |

The calculation uses one amount per quarter. It adds no outside firm’s income. Each form lists several issue codes on line 15. The DEF section lists specific issues on line 16, offices and agencies on line 17, and lobbyists on line 18. The forms give no dollar breakdown by issue, bill or office. A list of issues and a list of offices in the same section do not identify which office discussed which issue or what position Anthropic took.

## Files and method

- `sources.tsv` identifies the official print URLs, filing UUIDs, retrieval times and SHA-256 hashes of the unmodified `ld2_q*.html` responses. The server can append a different deferred script reference on another visit.
- `ld2_q*.pdf` are browser prints of those HTML files, made with Google Chrome 159.0.8154.112 on Linux, US Letter, without browser headers or footers. Pagination can vary by browser.
- `filings.tsv` holds one row per filing, plus hashes and crop coordinates. `total.json` sums the three decimal amounts. `def_activity.json` keeps the DEF issue list, offices and lobbyists in printed order. Text extraction normalizes whitespace and removes invisible spacing characters.
- `line13_q*.png` are unmarked crops of the amount fields. Each uses page 1 of the corresponding browser print. The crop starts at x = 8,200 and y = 9,230 pixels from the upper left at 1,440 dpi and measures 1,200 × 220 pixels. The four values in `amount_box_px` are the left, top, right and bottom ink bounds within that crop. The right and bottom bounds are exclusive.

## Reproduce

Use Python 3, Pillow and Poppler’s `pdftotext` and `pdftoppm`. The saved crops were generated with Poppler 26.01.0 and Pillow 12.1.1. Other rasterizer builds can change PNG bytes. Run the following from this folder.

```sh
python3 -I rebuild.py --check
python3 -I rebuild.py --output new-output
```

The first command parses each original form, compares the amounts and DEF issues and offices with the corresponding print, checks the expense field coordinates, renders the crops and compares all six derived files byte for byte. The second writes those files to a new directory. Both work offline.

To make fresh comparison prints, run `python3 -I print_forms.py --output new-prints` with Google Chrome installed or specify the executable with `--browser`. Browser print times change PDF hashes. The archived prints keep the crop calculation reproducible.
