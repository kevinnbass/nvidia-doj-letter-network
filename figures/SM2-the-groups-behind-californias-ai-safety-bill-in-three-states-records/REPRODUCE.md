# REPRODUCE

1. `python3 -B -I build/derive.py . <folder of the third-party pages>`: builds every table in tables/ and record/numbers.json from pages/ and tables/lake_*.tsv.
   The third-party pages (record/third_party_pages.tsv: address, saved time, sha256) are fetched again by plain GET into one folder.
2. `python3 -B -I build/cards.py .`: draws cards/ and views/ (fonts in build/fonts, with their licences).
3. `python3 -B -I build/claims.py .` and `python3 -B -I build/docs.py .`: claims.tsv, README.md, LIMITS.md, REPRODUCE.md.
4. `python3 -B -I build/ladder.py . <folder of the third-party pages>`: the ladder (every level with a control that must fail).
5. The lake rows were read with build/q_*.sql and the queries written in tables/lake_*.tsv headers' build notes: the Illinois lobbyist register
   (Socrata 9xbi-x7x8), New York registrations (se5j-cmbb), Cal-Access CVR_LOBBY_DISCLOSURE_CD (Form 635), the IRS Form 990 grant schedules, and
   Secure AI Project's Form 990-EZ for 2024 in the IRS bulk e-file data (build/q_returns.sql).
For an agent: run the four steps in order from the entry folder; every figure on a card comes from record/numbers.json or a table, so a changed input
changes the card.
