# Checks (build/ladder.py)

- Level 0: MANIFEST.sha256 lists every file and each hash matches; no machine path, working-folder name or e-mail address in any text file;
  no file over 6 MB; both cards 3000 wide and at most 1.25 times as tall.
- Level 1: a copy of the entry rebuilds both cards and counts.tsv byte for byte.
- Level 2: every count is recomputed from tables/cases.tsv and equals tables/counts.tsv; every count element on the cards prints one of those values;
  the headline's "six" equals `cases counted in the headline` and its "Three of them" equals `headline: no tie to a rival`; the two tie counts
  (4 tied to a rival AI company, 3 not) equal cases.tsv, the tiles drawn and the numbers printed; the row facts: Steinberger's row prints
  "Employed by OpenAI, TechCrunch reported" with TechCrunch's sentence (OC-7) as its tie source, and Windsurf's row prints Kaplan's sentence (WS-5) as TechCrunch reported.
- Level 3: every quotation on the cards (between curly quotes) is a stretch of a row of record/quotes.tsv, and an altered quotation is not.
- Level 4, planted faults, each of which must fail: a changed word in a quotation (the build refuses); a changed count (the build refuses);
  Steinberger's tie removed (the row-fact check fails); a tile count changed (the build refuses and the tie-count check fails); a machine
  path in README (level 0 fails); a card too tall (level 0 fails); a stray file (level 0 fails); a row long enough to make a card too tall (the build refuses).
- Outside the entry: every quotation in record/quotes.tsv was found again by script in its saved original (the HTML page's text, or the post's
  saved JSON) when the table was made. The ladder needs three passes running on the final bytes.
