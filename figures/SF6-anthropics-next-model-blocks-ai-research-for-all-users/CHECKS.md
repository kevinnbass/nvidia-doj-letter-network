# Checks

Run `python3 -I build/ladder.py --scratch <folder outside the entry> --pages <folder with the saved page>`; it must end "ladder: PASS".
The ladder's checks, in order: level 0 (static: files, MANIFEST.sha256, no machine path or internal word, file sizes, prose words, no superlative
on the card, the card's shape), level 1 (rebuild byte for byte in an empty folder), level 2 (the five areas, the count and the other counts
recomputed), level 3 (every sentence against its record row and, with --pages, against the saved page with a one-word control that must not be
found; every quotation of README.md and LIMITS.md; each crop's page and marked words; the two X posts), level 4 (twelve planted faults, each
failing its own check).
The card was also checked with a shape checker (3000 by 3744, ratio 1.25) and read at 430 and 390 pixels wide (`views/`).
