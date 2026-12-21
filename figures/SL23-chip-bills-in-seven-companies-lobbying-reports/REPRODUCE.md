# Rebuild the tables and pictures from the saved records

The tables and pictures rebuild offline from the saved government records, source excerpts and transcribed lists in this entry. Checking those transcriptions against the archived member pages requires the three original HTML files. Other cited outside records have links, dates and locators. No step fetches anything, and no step needs an account, a key or a database. The rebuild compares its results with the files in the entry byte for byte and stops at the first difference with a message naming the file.

## What you need

- **Tables.** Use Python 3.14 for the reference environment. The table code uses only the standard library.
- **Pictures.** The same Python plus [Pillow](https://pypi.org/project/pillow/). Both typefaces and their licenses are included in [figure/fonts](figure/fonts) and [comparison_figure/fonts](comparison_figure/fonts). The pictures are compared byte for byte. A different Pillow or FreeType release can shift pixels, so a picture mismatch on another setup can reflect the drawing library rather than the data. For the reference check we used Python 3.14.4, Pillow 12.1.1, FreeType 2.14.2, RAQM 0.10.4 and zlib 1.3.1. The tables use only the standard library.
- About 1 GB of free space is ample. The saved records are listed with their sizes in [MANIFEST.tsv](MANIFEST.tsv).

Run every command from the top folder of the entry, the folder that holds this file. The `-I` flag selects Python’s isolated mode. `-B` avoids writing bytecode caches. The program adds the entry’s build folder to its import path.

## Commands

```
python3 -IB build/reproduce.py
```

This is the main check. It runs these steps in order.

1. Reads [MANIFEST.tsv](MANIFEST.tsv) and [SHA256SUMS.txt](SHA256SUMS.txt), confirms they list the same files with the same hashes, and confirms that the folder holds exactly those files plus the two lists themselves.
2. Checks every saved government record listed in [record/sources.tsv](record/sources.tsv) against its size, SHA-256 hash, address, HTTP status and retrieval time. A file under `pages/` that the list does not name, or a listed file that is missing, stops the run.
3. Reads the eight official bill records under `pages/congress/` and confirms each chamber, number, Congress, title and introduction date. It confirms that the three House links in [record/essay_links.tsv](record/essay_links.tsv) point to H.R. 3447, H.R. 6875 and H.R. 8170, and that H.R. 8170 and H.R. 8183 are different bills that both use MATCH in a title.
4. Reads all 752 saved LD-2 prints and their search results, selects the latest edition of each registration and quarter, and recomputes the report, match, reference and comparison tables.
5. Recomputes the member-list comparison from [record/iti_tiles.tsv](record/iti_tiles.tsv), the company notes, the request comparison, the search routes and version history, the self-filer and denominator tables, and the registration context.
6. Validates [record/additional.tsv](record/additional.tsv), the 41 supplementary rows keyed L01–L22, J01–J10, F01–F06 and X01–X03, alongside the company notes. It writes the 30 distinct sources behind them to [tables/additional_sources.tsv](tables/additional_sources.tsv) and one row for each of the 41 to [tables/additional_subjects.tsv](tables/additional_subjects.tsv), which gives each row's party, the company it concerns where there is one, and the proposals it names.
7. Confirms the core counts listed below and checks that every row of [claims.tsv](claims.tsv) points to a file in the entry and that every local link in the five guides resolves.

When everything matches, the run ends with the three lines below.

```
Matched <n> files in the entry and <t> recomputed tables.
Lists: 80 then 81 names, 79 common, one omitted and two added.
Reports: 712 selected, 23 naming at least one and 6 naming all three by bill number.
```

`<n>` and `<t>` depend on the final file list. Any other ending is an error message and a nonzero exit code.

### Also redraw both pictures

```
python3 -IB build/reproduce.py --pictures
```

This runs [figure/build.py](figure/build.py) and [comparison_figure/build.py](comparison_figure/build.py) and compares each `figure.png`, `record.tsv` and `elements.tsv` with the copy in the entry. The marked crops beside each figure are inputs, not outputs. Their sources and coordinates are in each folder's `record.tsv` and `.json` files. It adds the line `Matched both pictures, their source maps and their element tables.`

### Also check the three member lists against the original pages

The original ITI pages are Internet Archive captures and are not included in this entry. [record/iti_pages.tsv](record/iti_pages.tsv) gives each capture address and its SHA-256 hash. To check the transcription yourself, save the three unmodified captures as `2026-04-23.html`, `2026-05-05.html` and `2026-10-02.html` in one folder outside the entry and run the command below.

```
python3 -IB build/reproduce.py --original-lists /path/to/that/folder
```

Each page must match its recorded hash. The code then extracts every link title selected by `a[title]:has(.member-company__logo)` and requires the result to equal [record/iti_tiles.tsv](record/iti_tiles.tsv) exactly. It adds the line `Matched all three original membership pages.` A page saved through a browser will not match the hash. Use the capture address exactly as listed, including the `id_` marker.

### Write the rebuilt files somewhere else

```
python3 -IB build/reproduce.py --pictures --out /path/to/new/folder
```

This writes every recomputed table, and with `--pictures` every picture result, into a new folder outside the entry. It refuses to write inside the entry, refuses a folder holding unrelated files and never overwrites a different file.

## Which program makes which table

| Program | Results |
|---|---|
| [build/evidence.py](build/evidence.py) | Checks the saved records and makes [tables/bills.tsv](tables/bills.tsv) and [tables/match_titles.tsv](tables/match_titles.tsv). The bill table keeps the display title and the official title as introduced as separate columns. |
| [build/ld2_forms.py](build/ld2_forms.py) | Reads the 752 prints into [tables/forms.tsv](tables/forms.tsv), [tables/line16.tsv](tables/line16.tsv) and the form dispositions. |
| [build/compare.py](build/compare.py) | [tables/reports.tsv](tables/reports.tsv), [tables/matches.tsv](tables/matches.tsv), [tables/references.tsv](tables/references.tsv), [tables/time_series.tsv](tables/time_series.tsv), [tables/sensitivity.tsv](tables/sensitivity.tsv), [tables/omitted.tsv](tables/omitted.tsv), [tables/changes.tsv](tables/changes.tsv), [tables/labor_context.tsv](tables/labor_context.tsv), [tables/meta_trade.tsv](tables/meta_trade.tsv), [tables/first_mentions.tsv](tables/first_mentions.tsv) and the comparison table. |
| [build/roster.py](build/roster.py) | [tables/iti_names.tsv](tables/iti_names.tsv) and [tables/iti_changes.tsv](tables/iti_changes.tsv). |
| [build/positions.py](build/positions.py) | [tables/positions.tsv](tables/positions.tsv), [tables/statement_sources.tsv](tables/statement_sources.tsv), [tables/requests.tsv](tables/requests.tsv) and [tables/arm_examples.tsv](tables/arm_examples.tsv). |
| [build/additional.py](build/additional.py) | Validates [record/additional.tsv](record/additional.tsv) against [record/sources.tsv](record/sources.tsv) and the company notes and makes [tables/additional_sources.tsv](tables/additional_sources.tsv) and [tables/additional_subjects.tsv](tables/additional_subjects.tsv). |
| [build/routes.py](build/routes.py) | [tables/versions.tsv](tables/versions.tsv) and [tables/queries.tsv](tables/queries.tsv). |
| [build/detail.py](build/detail.py) | [tables/filers.tsv](tables/filers.tsv), [tables/other_denominators.tsv](tables/other_denominators.tsv) and [tables/identity_context.tsv](tables/identity_context.tsv). The last joins the 17 context forms, including nine registrations filed before 2025, listed in [record/earlier_registrations.tsv](record/earlier_registrations.tsv). |
| [build/reproduce.py](build/reproduce.py) | Runs all of the above, then checks counts, files and links. |

## Counts the rebuild requires

The rebuild stops unless each of these comes out exactly. Other values in the tables are recomputed and compared with the saved copies but not separately asserted.

| Count | Value | Table |
|---|---|---|
| Selected reports, seven clients | 712 | [tables/reports.tsv](tables/reports.tsv) |
| Reports naming at least one of the three proposals by bill number | 23 | [tables/matches.tsv](tables/matches.tsv) |
| Reports naming all three | 6 | [tables/time_series.tsv](tables/time_series.tsv), company Total, period all |
| House numbers only, at least one and all three | 17, 4 | same row, `house_any3` and `house_all3` |
| Without the two workforce-context Microsoft references | 21 | same row, `without_labor_any3` |
| Anthropic reports, at least one and all three | 41, 8, 5 | company Anthropic, period all |
| Google reports, at least one and all three | 134, 12, 0 | company Google, period all |
| Amazon, Microsoft | 176, 1, 1 and 140, 2, 0 | period all |
| Meta, OpenAI, Scale AI | 155, 35 and 31 reports with no match | period all |
| Anthropic and Google, 2026 | 8 of 27 and 6 of 57 | period 2026 |
| Populated Line 16 boxes in the 712 reports | 2,111 | [tables/reports.tsv](tables/reports.tsv), column `line16` |
| Blank Line 16 boxes in those reports, counted separately | 20 | [tables/line16.tsv](tables/line16.tsv), rows marked `blank sheet` for the reports above |
| Issue boxes with a matching number | 29 | [tables/references.tsv](tables/references.tsv), distinct report and box |
| Latest posting of a matching report | October 20, 2026 | [tables/matches.tsv](tables/matches.tsv), column `posted` |
| Printed House prefix the same, not in the search result, or different | 439, 312, 1 | [tables/filers.tsv](tables/filers.tsv), column `prefix_check` |
| Self filings, at least one and all three | 49, 10, 3 | [tables/other_denominators.tsv](tables/other_denominators.tsv), scope `self_marked` |
| Without terminations and no-activity reports | 680, 23, 6 | same table, scope `without_termination_or_inactive` |
| Member names, May 5 to October 2 | 80 to 81, 79 common, Anthropic missing, IonQ and Reflection AI added | [tables/iti_changes.tsv](tables/iti_changes.tsv) |
| Notes from the independent census | 75 | [record/filing_notes.tsv](record/filing_notes.tsv), one row per finding |
| Forms with a qualification under the separate form comparison | 173 of 752 | [tables/form_dispositions.tsv](tables/form_dispositions.tsv), one row per form. This test also flags differences in issue order and blank sheets. |

## If a step fails

- `File list differs` or `File changed` means a file was added, removed or altered after the manifest was made. A stray `__pycache__` folder is ignored, but any other new file is not.
- `Original differs` or `Missing or extra saved record` means a saved government record does not match [record/sources.tsv](record/sources.tsv).
- `Rebuilt data differ at` means the recomputed file differs from the one in the entry. The message names the file.
- `Report counts`, `Sensitivity`, `House prefix counts` or `Page comparison` means one of the required counts above came out differently.
- `Table names differ` means the tables folder holds a table the programs do not make, or lacks one they do.
- `Unresolved local link` means a guide links to a file that is not in the entry.

## How the entry was prepared

The tables and pictures were computed from the same saved records that the entry contains. Those records were collected from LDA.gov, Congress.gov, GovInfo and House and Senate sites between November 24 and December 21, 2026, with the retrieval time of each file in [record/sources.tsv](record/sources.tsv). Earlier saved prints were reused where their hashes matched. A filing edition posted after a file's retrieval time would not appear in it. Statements by companies, associations and the press are described in [record/statements.tsv](record/statements.tsv) and [record/additional.tsv](record/additional.tsv) with addresses, dates, exact locators and short extracts. The whole non-government pages are not redistributed, so those rows can be checked only against the cited pages themselves.
