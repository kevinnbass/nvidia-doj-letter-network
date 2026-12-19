# CHECKS

The round's ladder (`tests/ladder.py --record`, outside the entry) runs these levels in order; each has a control that must fail.
- L0 static: every file of MANIFEST.tsv present with its bytes and sha256; every table parses; every page in pages/ has an INDEX row. Control: a manifest with one byte changed.
- L1 New York's and Illinois' rows equal the published entry SL4's counts (62 of 126, 76 of 163), class by class. Control: a planted 63.
- L2 every row recounted: build/count_all.py run afresh into scratch; every overlap table equals tables/ byte for byte; ranked.tsv's numbers recomputed from them. Control: a changed class in a copy.
- L3 the second counts: tools/compare_second_count.py exits 0 (every differing unit listed with its rule sentence, none stale). Control: one listed difference removed.
- L4 the list page's two sentences found again by script in the saved copy (sha256 aa0346ff...). Control: a changed word.
- L5 every status found again in its saved page (check_card.py). Control: a planted status.
- L6 the crops: one rectangle each, cut on blank rows, x-height at least 5 px and line pitch at least 11 px at 390 wide. Control: a crop whose cut row holds ink.
- L7 shape: drafts/tools/figure_shape_check.py on the card. Control: a stretched copy.
- L8 the card (layout.tsv): no barred word, no person's name, no money, no "copied"; every number in counts.tsv or ranked.tsv; the planted faults of check_card.py each fail. Control: a planted word.
- L9 no machine path, e-mail address or private string anywhere in the entry; no compiled file; no company or advocacy-group page whole. Control: a planted path.
- L10 `sha256sum -c SHA256SUMS.txt` (which lists MANIFEST.tsv). Control: a changed byte in a copy.
check_card.py, without `--sources`, says "not checked here" for the list page's sentences.
