# Reproduce

Needs Python 3 with Pillow (variable-font support). From this folder:

    python3 -I build/build_card.py

reads `tables/quotes.tsv`, `tables/areas.tsv`, `tables/counts.tsv`, `crops/` and `build/fonts/`, and writes `cards/card_SF6.png`, `views/card_SF6_430.png`,
`views/card_SF6_390.png` and `tables/elements.tsv`, byte for byte as held here.

To check every sentence against your own saved copy of the page (https://www.anthropic.com/news/expanding-safeguards-ai-research; the copy read here has the sha256 in
`record/originals.tsv`):

    python3 -I build/textfind.py <saved page> "<sentence from tables/quotes.tsv>"

The crops were cut from that saved copy with `build/crops.py` (scripts removed, network refused; each crop's `.json` records the words marked and the clip).

The ladder (static checks, rebuild, numbers, quotations, planted faults):

    python3 -I build/ladder.py --scratch <an empty folder outside this one> [--pages <a folder holding the saved page>]
