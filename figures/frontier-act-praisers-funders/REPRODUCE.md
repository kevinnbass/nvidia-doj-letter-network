# Reproduce: the map of who funds the groups that praised the FRONTIER Act

For an agent rebuilding and checking this figure. Run every command from this folder's root (in the repository: `figures/frontier-act-praisers-funders/`).

## 1. What is needed

| what | version | note |
|---|---|---|
| Python | 3.14.4 | |
| playwright (Python) | 1.62.0 | `pip install -r build/requirements.txt` |
| pillow | 12.3.0 | same |
| Google Chrome | 158.0.8127.88 | the installed browser, driven by Playwright (`--chrome <path>`, default `/usr/bin/google-chrome`); the picture was made this way |
| Inter 4.1 | `build/fonts/` | the three fonts are held here and written into the page, so the build reads no font of the system |
| system | Ubuntu 26.04.1 LTS, Linux 7.0.0-44-generic | where the picture was rebuilt to the byte |

If Chrome stops at once with "chrome_crashpad_handler: --database is required", set `HOME` to a writable folder.

## 2. What is held here

- `figure.png` (3000 by 3000), `figure.html` (the page it was rendered from), `elements.tsv` (every drawn string, its kind and its source), `layout.tsv` (every text's size and place), `geometry.tsv` (every drawn line's sum, width, end points and the boxes it joins, read back from the page).
- `record/inputs/`: the tables every mark is drawn from. `the_ten.tsv` (the ten quotations of the release, in its order, with each group's own words, legal form and officers as printed); `funder_rows.tsv` (92 rows: every funder row read, each with its public address, the day saved, the sha256 of the text read, the line it stands on and the words found; `in_network` says which rows the map draws); `network.tsv` (one row per funder and group: the sum of the rows read, the years, the row ids, the record's verb); `ties.tsv` (each group's tie to Anthropic's 2021 Series A investors, what it is and what it is not); `own_words.tsv` (the groups' own words on the bill); `strings.tsv` (the drawn strings, numbers left as names that `build/make_record.py` fills in).
- `record/record.json`: the counts the strings are filled from.
- `quotes.tsv`: every drawn quotation and quoted fact, the passage it stands in, who the page says said it, the source and line, the sha256 of the text read.
- `sources.tsv`: every saved page a table names (`SRC:<id>`), its address, the day saved, the sha256 as saved and of the text read.
- `claims.tsv`: every drawn statement with a number, and the facts it states.
- `LIMITS.md`, `CHECKS.md`, `MANIFEST.tsv` (every file, its bytes and sha256), `MANIFEST.sha256`.

## 3. Rebuild and compare

```
python3 -m venv .venv && . .venv/bin/activate
pip install -r build/requirements.txt
python3 -I -B build/reproduce.py --out /some/new/folder
```
Last line: `reproduce: PASS (6 of 6 outputs byte-identical; picture <sha256>)`. Step by step:
```
python3 -I -B build/make_record.py --out OUT/record
python3 -I -B build/build.py --rec OUT/record --out OUT/figure --render
python3 -I -B build/check.py --geo OUT/figure/geometry.tsv --elements OUT/record/elements.tsv
python3 -I -B build/check_claims.py --claims claims.tsv --texts .
```

## 4. How each mark is made

- Title: `strings.tsv` row `title`; its numbers are the count of groups among the ten with a Coefficient Giving row (4), the count of groups (9), the sum of those rows ($29,368,558, drawn as $29.4 million), the first award year (2015) and the count with a Coefficient Giving, Tallinn ledger or Survival and Flourishing Fund row (5).
- Lines: one per row of `network.tsv` between a drawn funder and a group of the ten (or Americans for Responsible Innovation), width 3 + 15 x sqrt(sum / 12,312,054) px of the 1500 px page (the largest sum, Coefficient Giving to the Institute for Law & AI, is 18 px). The tag at each line's end is its sum.
- Tiles: the ten quotations in the release's order (AVERI's two in one tile); "No funder found" where the group has no row in `funder_rows.tsv`.
- Ties under the tiles: Fathom among AVERI's funders (AVERI's own list, row R041; solid, thin, gray); Anton Leicht's two roles (dotted).
