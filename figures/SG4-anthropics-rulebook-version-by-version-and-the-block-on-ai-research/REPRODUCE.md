# Reproduce

1. Fetch each company page listed in `record/third_party_pages.tsv` from its address (Anthropic's legal archive keeps each version at its own address; the 2023 captures are Internet Archive captures) and check its sha256. Keep them in one folder laid out as the `saved_as` column says (for archive pages, `text.txt` is the page's visible text and `spans.txt` the text spans of its script data).
2. `python3 -B -I build/derive.py . <that folder>` writes tables/ and record/numbers.json.
3. `python3 -B -I build/cards.py .` draws cards/ and views/. A crop placed in crops/<name>.png (names in crops/CROPS_WANTED.tsv) is set into its slot.
4. `python3 -B -I build/manifest.py .` then `python3 -B -I build/ladder.py . <that folder>`: every level must PASS, each with its control failing as it should.
Fonts: build/fonts (Newsreader and Inter, with their licences).
