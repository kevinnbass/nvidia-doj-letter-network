# Federal lobbying reports by client

The table gives the number of reports for each selected client and compares those that list at least one of the chip proposals with those that list all three together. The same report can count in both columns. Either chamber's bill number counts. Both columns use the same scale. The orange bar shows the highest count in each column.

The headline fraction uses the client with the highest count for all three. Its denominator is the sum of the counts in that column. The line below it names the client that led for at least one.

The dagger marks the two reports for Microsoft that list H.R. 8170 as the MATCH Act among workforce issues. The table counts what the reports print. The filing context leaves the intended bill uncertain. The note shows the effect of setting these two entries aside. The number of reports for that client stays the same.

Dario Amodei's later essay supplies the proposal names and his request to Congress. The large excerpt stops before his explanation of how the proposals would strengthen controls. The underlined source includes that explanation. The card’s “saved Dec. 5, 2026” dates the saved HTML page. Page 4 refers to the print PDF, whose metadata gives December 19, 2026 as its creation date. The source address, time saved, sentence and hashes appear in `../record/third_party_pages.tsv`.

## Reproducing the picture

Run the following from `comparison_figure/` with the included tables. Choose a new output directory or one containing identical results.

```sh
python3 -I -B build.py --out ../rebuilt_comparison
```

The default input paths and the file references in the output are relative to `comparison_figure/`. The command also works from another directory when given the path to the script.

- `../tables/comparison.tsv` supplies one row per client with `period=all`. The drawing uses `company`, `reports`, `any3` and `all3`. The program also checks the counts of `chip`, `overwatch` and `match` and their possible overlap.
- `../tables/labor_context.tsv` supplies `filing_uuid`, `issue`, `filed`, `number_as_printed` and `timing`.
- `../tables/reports.tsv` supplies the included reports. The program recounts both columns from the House and Senate numbers in each report. It counts each registration and quarter only once. The program links the labor descriptions by `filing_uuid`, checks the company, posting time and print address and compares the totals and proposal flags with the comparison table. The workforce entries must match the reports marked `workforce`.
- `scope.json` supplies order, period, labels, client list, asset hashes and the corresponding bill numbers from `../record/search.tsv`. The original crop, metadata and marked crop are `essay.png`, `essay.json` and `essay_marked.png`. The font files and their licenses are under `fonts/`.

The command prints hashes for `figure.png`, `record.tsv` and `elements.tsv`. The first table connects each number or label to the source. The second gives the location of each printed element, measured in pixels from the top left. Both tables use UTF-8, tabs and CSV quoting. The original underline coordinates refer to the unscaled crop.

The rendering environment uses Python 3.14.4 and Pillow 12.1.1 with WOFF2 support, FreeType 2.14.2 and libraqm 0.10.4. Font rendering and PNG compression can affect byte identity. The displayed counts, source references and bar lengths should agree across systems.
