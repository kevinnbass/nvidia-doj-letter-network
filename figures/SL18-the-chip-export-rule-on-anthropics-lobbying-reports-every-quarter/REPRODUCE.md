# Reproduce the figures

Run the commands below from this directory on a working copy. The offline build uses Python, Pillow with FreeType and variable-font support, the bundled fonts and the saved inputs. The source checker requires Poppler’s pdftotext. The reference render used Python 3.14.4 and Pillow 12.1.1. Different font engines can change PNG bytes.

```sh
sha256sum -c --quiet SHA256SUMS.txt
python3 -I -B build/make_tables.py .
python3 -I -B build/card.py .
python3 -I -B check_card.py
sha256sum -c --quiet SHA256SUMS.txt
```

The two builders write the three tables, counts, four pictures, layout and both card records. The claim ledger and the source tables are supplied evidence inputs. To recheck the company quotations and compare every disclosure field to the saved JSON, pass the folder of originals as the single argument to check_card.py. The expected relative paths and SHA-256 digests appear in claims.tsv and record/filing_sources.tsv. Without these originals, the public check says which quotations were outside its scope.

## From the reports to the marks

1. The five Senate API page addresses and hashes are in [record/filing_sources.tsv](record/filing_sources.tsv). Each [issue row](pages/lda_filings_rows.tsv) retains the filing UUID, registrant, client, quarter, type, posting date, issue code and description, public filing link and provenance. Backslashes, tabs and line breaks are escaped. Income and expense fields are excluded. Filings with several issue codes retain each issue line.
2. For the rule, find BIS-2025-0001 in the issue rows. Count distinct filings and then distinct quarters. Check April–June 2025 against May 13. Compare starts and ends separately in the [quarter table](tables/the_rule_by_quarter_with_the_words_each_report_prints.tsv).
3. For all measures, join data/input/measures_by_report.tsv to data/input/bill_groups.tsv on individual members. The latter table joins name variants, companion bills and the two labels from the single Defense Production Act item on line 98. The output has one row per group. Its issue-line references count the header as line 1. For the separate literal-number comparison run `python3 -I -B record/second_route_recount.py . OUTPUT_DIRECTORY` and compare work/recount_routeB_numbered.tsv under that directory with the supplied record. See LIMITS.md, item 10.
4. The [position excerpts](data/input/positions_as_read.tsv) give the statement, date, address, saved hash and scope for each of 11 matches. Public positions are matched to groups after counting the filings. The sponsor release is an original in pages/senate. Find the November list at line 523, its date at line 493 and the February list at line 508 of the earlier release. Check the number, title, sponsor and committee action in pages/govinfo/BILLSTATUS-119s3741.xml.
5. The [chart marks](record/card_marks.tsv) list the group, first quarter, chart row, shape, center point, position claim and disclosure lines. The timeline spans Q1 2023 through Q3 2026. The positions card shows the seven quarters from Q1 2025, the first quarter with a matched group.
6. The saved government pages and digests are in pages/INDEX.tsv. The HTML release was printed offline in headless Chrome with external hosts blocked and the page size set to 5.5 by 30 inches with quarter-inch margins. The print is supplied. To recut the marked extracts from the PDFs, run `python3 -I -B build/make_crops.py . SCRATCH_DIRECTORY` with an existing writable scratch directory, NumPy and Poppler’s pdftoppm installed. Each JSON file records the page, rectangle in pixels at 300 dpi, text and highlights. The three bill extracts are supplemental. The figures use the two release extracts and the licensing sentence.
