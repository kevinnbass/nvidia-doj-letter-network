# Checking the evidence

Run these commands from the entry directory. The outside folder follows the relative paths in `data/input/documents.tsv`.

```sh
sha256sum -c SHA256SUMS.txt
python3 -I -B check_card.py
python3 -I -B check_card.py --outside "$OUTSIDE"
python3 -I -B check_card.py --outside "$OUTSIDE" --self-test
python3 -I -B build/crops.py --outside "$OUTSIDE"
```

The first Python command uses the included legislative analyses and counts. Its output identifies unchecked source rows. The outside check compares file hashes, searches 116 reader excerpts and the quoted words in 43 counted ledger rows, checks 49 positive claims and rejects 12 planted claims. It also changes each of the 159 row excerpts and requires all altered versions to miss. The full 2023–24 reader set includes excluded sentences. The 159 source checks and 81 annual positions therefore measure different things.

The self-test changes a quotation, a count, a source hash and a row classification. It also treats R801 as an endorsement and substitutes the cut-sentence count for the cut-change count. Each alteration must fail. The crop check independently re-renders four short PDF passages and compares the images and extraction records byte for byte. It needs Poppler and the saved source PDFs.

`record/quotations_found_again.tsv` lists the row searches. `claims.tsv` labels genuine claims with C and controls with P. The checks normalize whitespace and punctuation, remove repeated PDF furniture and allow line-break hyphenation. Finding a quotation establishes the words in the saved copy. The policy classifications remain the readers’ judgments.
