# Checks (build/ladder.py)

- Level 0: MANIFEST.sha256 lists every file and each hash matches; no machine path, working-folder name or e-mail address in any text file;
  no file over 6 MB; both cards 3000 wide and at most 1.25 times as tall.
- Level 1: a copy of the entry rebuilds both cards and counts.tsv byte for byte.
- Level 2: every value of series.tsv equals its printed figure (1.1M = 1,100,000 ...); every derived number is recomputed from series.tsv and
  equals tables/counts.tsv; every bar's length is its value to scale (within one pixel) and every figure printed above or beside a bar is the
  printed figure of its row; the headlines print 11.4 million and 1.45 million (card 1), 42,000 and 1,700 (card 2), and card 2's headline names
  its own half-year ("In the first half of 2026"), so it stands without card 1.
- Level 3: every quotation on the cards (between curly quotes) is a stretch of a row of record/quotes.tsv, and an altered quotation is not;
  both of Lydia Hallie's lines on card 2 (her reason, and "Some legit accounts got caught in these") are stretches of her post's text in
  record/posts.tsv; no quotation has a stop inside its closing mark unless the quoted sentence ends there in the full original (a planted
  "Some legit accounts got caught in these." is flagged, "... to ban their account." is not). With `--texts <folder>` the stop check also
  reads the post texts.
- Level 4, planted faults, each of which must fail: a changed figure in series.tsv (the build refuses); a changed derived number in counts.tsv
  (the build refuses); a changed word in a quotation (the build refuses); a machine path in README (level 0 fails); a card too tall (level 0
  fails); a stray file (level 0 fails); a bar not to scale (the scale check fails); a panel that makes a card too tall (the build refuses); a changed
  word in Hallie's post (the Hallie check fails); a changed word in her reason row (the build refuses); a stop planted inside a closing mark
  on card 2 (the stop check fails).
- Outside the entry: every figure and every sentence of record/quotes.tsv was found again by script in its saved original (the PDF's text or
  the page's text) when the tables were made. The ladder needs three passes running on the final bytes.
