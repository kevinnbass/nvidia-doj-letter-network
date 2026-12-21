# Reproduce the entry

Work from this directory. The table build uses only the Python standard library. Rendering uses the supplied fonts and [the dependencies listed with the figure](figure/FIGURE.md). No network request is needed.

```sh
sha256sum --check --quiet SHA256SUMS.txt
python3 -I -B build/reproduce.py --tables-only
python3 -I -B build/reproduce.py
python3 -I -B build/reproduce.py --out reproduced
```

The first Python command checks originals, tables and guide text. The full command also redraws the figure in memory and checks the four drawing outputs byte for byte. The last command creates a new directory for the recalculated products. Change the destination for subsequent runs. Existing evidence stays untouched.

## Follow one result

1. Pick a row of [the client table](tables/clients.tsv). Filter [the latest reports](tables/reports.tsv) by its client name. Count every row for the denominator and each row marked as matched for the numerator.
2. For any filing ID, [the original forms](tables/forms.tsv) link to Line 16. [The print transcription](tables/line16.tsv) gives the issue, words and location. [The route index](tables/routes.tsv) identifies both saved API pages and the zero-based result index within each page.
3. [The list of bill numbers](tables/bill_numbers.tsv) gives the chamber, introduction date and original government records. [The overlap table](tables/overlap.tsv) groups reports with identical sets of qualifying proposals.
4. Compare [the figure counts](tables/illustration.json) with the [drawing record](figure/record.tsv). Read the [source excerpt](figure/essay_marked.png) and the [original essay reference](record/third_party_pages.tsv) separately from the lobbying reports.

## Source and output files

- `pages/` holds government records. `record/` holds the inclusion decisions, source indexes, independent readings and figure labels. The downloaded government pages are saved as returned. Read HTML as text for the stable line positions cited in the tables.
- `tables/` contains recalculated results. TSV files use UTF-8 with tab separators and standard CSV quoting. Form page line numbers start at one. API result and activity indexes and text offsets start at zero.
- `build/` contains the offline readers and report builder. `figure/` contains the editable renderer, layout data, fonts, original crop and marked crop. The original publication is identified by its web address, save date and hashes. A full outside essay is required only for a fresh comparison to that publication.
- `MANIFEST.tsv` gives path, bytes, SHA-256 and type. `SHA256SUMS.txt` lists the same payload. The two indexes exclude themselves and each other.
