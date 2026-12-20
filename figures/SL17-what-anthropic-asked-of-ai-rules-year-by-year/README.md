# Anthropic’s selected AI policy positions, 2023–2026

The series covers 81 positions in 22 documents. It includes **57 requests for additions or endorsements** and **24 requests for cuts or objections**. Of those 24, **14** appear in the July 23, 2024 letter on California’s SB 1047. Each of the 14 is a sentence requesting a cut.

| Year | Requested additions | Endorsements | Requested cuts | Objections | Total |
|---|---:|---:|---:|---:|---:|
| 2023 | 16 | 1 | 0 | 0 | 17 |
| 2024 | 6 | 0 | 15 | 0 | 21 |
| 2025 | 16 | 4 | 3 | 2 | 25 |
| 2026 | 7 | 7 | 0 | 4 | 18 |
| Total | 45 | 12 | 18 | 6 | 81 |

## What a square represents

For 2023 and 2024 two readers reviewed five documents independently. The unit is a sentence whose direction both readers agreed on. Their 38 agreed sentences include six 2023 positions concerning government alone, including funding. The two readers’ rows, their doubts and the government-only classification used here are in `data/input/reader_1_asks.tsv` and `data/input/reader_2_asks.tsv`.

For 2025 and 2026 another pair of readers classified entries in a ledger of selected positions. The 43 entries in the series include four positions reported by California legislative analysts. A position repeated in different documents can count more than once. The number of positions in a year depends in part on which documents the readers examined and how many proposals each contained.

## The July letter uses two units

| Unit | Cut | Addition | Disputed | All |
|---|---:|---:|---:|---:|
| Proposed changes in the second reader’s list | 15 | 1 | 1 | 17 |
| Distinct sentences describing those changes | 14 | 1 | 1 | 16 |

One sentence on page 6 asks for two changes to the definition of critical harms. Both readers treated both changes as cuts. The annual comparison counts that sentence once. Another sentence proposes publishing a redacted plan in place of filing it. The readers disagreed about its direction, so it contributes zero. The row-by-row comparison is in `tables/letter_changes_and_sentences.tsv`. The letter’s proposed sharing of liability depends on the plan falling short of best practices or relevant standards in a way that **materially contributed to the catastrophe**. See page 4 and claim C30.

## Following a figure back to its sources

- **Card 1** uses `tables/annual_positions.tsv` in display order within each year. Each square links to a counted ID in `layout.tsv`. The totals come from `tables/by_class.tsv` and `tables/by_year.tsv`. See `tables/revenue_all_columns.tsv` for the five prospectus columns, including both nine-month figures. Only 2026 is a partial year in the displayed revenue series.
- **Card 2** uses `tables/after_2024_asked_to_cut_or_opposed.tsv` and `tables/adds_of_2026_by_group.tsv`. One 2026 endorsement concerns chip export controls. The contribution announced on the same page is listed separately in `tables/rows_counted_apart.tsv`.
- **Card 3** uses the letter comparison above and `tables/by_document_2023_2024.tsv`. The Aug. 21 letter concerns narrow implementation if the bill became law. The Oct. 31 essay supplies four additions.
- **Source trail**. Look up the counted ID in `tables/asks_2023_2024_both_readers.tsv` or `tables/asks_2025_2026_from_the_ledger.tsv`. Use the document key in `data/input/documents.tsv` for dates, addresses and SHA-256 hashes. The four legislative analyses are in `pages/`. The short PDF images are in `crops/` with their extraction records. Full company documents remain outside this entry.

Read [LIMITS.md](LIMITS.md) for exclusions and alternative readings, [REPRODUCE.md](REPRODUCE.md) to rebuild the figures and [CHECKS.md](CHECKS.md) to repeat the checks.
