# CHECKS
- `python3 -I -B check_card.py` : the counts and strips on the cards against the tables; each crop's document and printed lines against pages/; the "developer" counts against a fresh count of the chaptered XML; claims.tsv; the round-2 cells and labels of cards 1 and 2. `--self-test` plants four faults and must catch each; `--outside <folder>` also checks the rows from Anthropic's documents against their saved copies (kept outside the entry).
- `python3 -I -B build/make_tables.py .` then `python3 -I -B build/card.py .` remake tables, counts, layout and the three cards byte for byte.
- Route A (record T2's census) and route B (this entry's scan) agree bill by bill on the printed positions (the round's ladder compares them).
- `sha256sum -c SHA256SUMS.txt`.
