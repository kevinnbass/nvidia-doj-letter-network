# Reproduce

1. Fetch each company page listed in `record/third_party_pages.tsv` from its address and check its sha256. Keep them in one folder laid out as the `saved_as` column says (Anthropic's legal archive pages: `text.txt` is the page's visible text).
2. `python3 -B -I build/derive.py . <that folder>` writes tables/ and record/ (it stops if any quotation is not found in its saved page).
3. `python3 -B -I build/cards.py .` draws cards/ and views/ from record/, tables/ and crops/.
4. `python3 -B -I build/docs.py .` writes README.md, LIMITS.md, REPRODUCE.md, claims.tsv and crops/CROPS_WANTED.tsv.
5. `python3 -B -I build/manifest.py .` then `python3 -B -I build/ladder.py . <that folder>`: every level must PASS, each with its control failing as it should.
Fonts: build/fonts (Newsreader and Inter, with their licences).
