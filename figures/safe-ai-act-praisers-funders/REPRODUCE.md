# Reproduce: who praised the SAFE AI Act draft, and what the funders' own lists show

Run every command from this folder's root (in the repository: `figures/safe-ai-act-praisers-funders/`).

## 1. What is needed

| what | version | note |
|---|---|---|
| Python | 3.14.4 | |
| playwright (Python) | 1.62.0 | `pip install -r build/requirements.txt` |
| pillow | 12.3.0 | same |
| Google Chrome | 158.0.8127.88 | the installed browser, driven by Playwright (`--chrome <path>`, default `/usr/bin/google-chrome`) |
| Inter 4.1 | `build/fonts/` | written into the page, so the build reads no font of the system |
| system | Ubuntu 26.04.1 LTS, Linux 7.0.0-44-generic | where the picture was rebuilt to the byte |

If Chrome stops at once with "chrome_crashpad_handler: --database is required", set `HOME` to a writable folder.

## 2. What is held here

- `figure.png`, `figure.html` (the page it was rendered from), `layout.tsv` (every text: size, place, lines), `geometry.tsv` (every amount bar: its sum, its width, the scale's width).
- `record/inputs/`: `groups.tsv` (the six groups in the release's order, the drawn words, whether a funder was found); `release_quotes.tsv` (each drawn quotation, its whole sentence, its speaker as the release introduces them, the line of the saved release); `funder_rows.tsv` (the 28 rows drawn: list, verb, recipient as printed, amount, date, purpose, the public address, where the row stands in the saved copy, what was read back there, the sha256 of the text read); `zero_hit_searches.tsv` (each name without a funder, searched in each list read, with a control); `strings.tsv` (the drawn words, numbers left as names).
- `record/record.json` and `record/elements.tsv`: the counts and the drawn strings, made by `build/make_record.py`.
- `quotes.tsv`, `sources.tsv`, `claims.tsv`, `LIMITS.md`, `CHECKS.md`, `MANIFEST.tsv` (every file, bytes and sha256), `MANIFEST.sha256`.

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
python3 -I -B build/check.py --fig OUT/figure
python3 -I -B build/check_claims.py --record OUT/record/record.json
sha256sum -c MANIFEST.sha256
```
