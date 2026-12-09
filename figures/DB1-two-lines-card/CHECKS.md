# Checks: the two lines card

No person has checked any of this. Each block below was printed by the script named, run in this folder. What each script tests is the first lines of its own text; this file says no more than that.

## build/check.py

```
words: 20 items, 0 faults
drawn: 9 items, 0 faults
record: 16 items, 0 faults
limits: 36 items, 0 faults
sources: 9 items, 0 faults
planted faults: 10 of 10 rejected
check: PASS
```

## build/check_claims.py

```
claims: 10 rows, 0 faults
planted faults: 4 of 4 rejected
check_claims: PASS
```

## build/reproduce.py

```
make_record: record.tsv 49 rows; elements.tsv 28 texts; quotes.tsv 20 quotations
build: wrote figure.html (28 texts)
reproduce: 4 of 4 files made again byte for byte
reproduce: PASS
```

## build/build.py --render (the layout tests in the browser, then the picture)

```
build: wrote figure.html (28 texts); browser 158.0.8127.88; layout: 32 texts measured, smallest read at 560 px 8.51 px, headline 3 lines, feet 4 lines, 0 faults; picture 3000x3000
build: PASS
```

## build/reproduce.py --render, three runs (the picture made again in the browser, compared byte for byte)

Run 1:

```
make_record: record.tsv 49 rows; elements.tsv 28 texts; quotes.tsv 20 quotations
build: wrote figure.html (28 texts); browser 158.0.8127.88; layout: 32 texts measured, smallest read at 560 px 8.51 px, headline 3 lines, feet 4 lines, 0 faults; picture 3000x3000
reproduce: 5 of 5 files made again byte for byte
reproduce: PASS
```

Run 2:

```
make_record: record.tsv 49 rows; elements.tsv 28 texts; quotes.tsv 20 quotations
build: wrote figure.html (28 texts); browser 158.0.8127.88; layout: 32 texts measured, smallest read at 560 px 8.51 px, headline 3 lines, feet 4 lines, 0 faults; picture 3000x3000
reproduce: 5 of 5 files made again byte for byte
reproduce: PASS
```

Run 3:

```
make_record: record.tsv 49 rows; elements.tsv 28 texts; quotes.tsv 20 quotations
build: wrote figure.html (28 texts); browser 158.0.8127.88; layout: 32 texts measured, smallest read at 560 px 8.51 px, headline 3 lines, feet 4 lines, 0 faults; picture 3000x3000
reproduce: 5 of 5 files made again byte for byte
reproduce: PASS
```

## Not tested by any script in this folder

- That each quotation stands in its source: the folder holds the sources' addresses and the sha256 of the copies read, not the copies. `record/words.tsv` was made by reading those copies by script, outside this folder.
- How each exponent looks in its PDF (`record/definitions.tsv`, `LIMITS.md` section 7) was read from the PDFs outside this folder.
- The picture's ink (no glyph on another line or on a rule) was measured outside this folder.
